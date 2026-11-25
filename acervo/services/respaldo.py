"""Respaldo, verificación y restauración (Cronograma act. 7.1 y 16.1).

Un respaldo es un .zip autocontenido:
    acervo.sqlite3     copia en caliente con la API de respaldo de SQLite
    media/...          logo, fondo y objetos digitales
    manifiesto.json    versión, fecha, conteos y SHA-256 de cada archivo
Se puede escribir directamente en el disco duro externo (ruta configurable).
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.db import connections

from . import auditoria


def _sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()


def _ruta_db() -> Path:
    from django.db import connection

    return Path(connection.settings_dict["NAME"])


def carpeta_destino(config=None) -> Path:
    if config is not None and config.ruta_respaldo:
        ruta = Path(config.ruta_respaldo)
    else:
        ruta = Path(settings.SGD_RESPALDOS_DIR)
    ruta.mkdir(parents=True, exist_ok=True)
    return ruta


def _conteos(con: sqlite3.Connection) -> dict:
    salida = {}
    for tabla in ("acervo_unidaddescripcion", "acervo_caja", "acervo_eventoauditoria", "acervo_objetodigital"):
        try:
            salida[tabla] = con.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]  # noqa: S608
        except sqlite3.Error:
            salida[tabla] = None
    return salida


def crear_respaldo(config=None, usuario="", conservar: int | None = None) -> Path:
    destino = carpeta_destino(config)
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    final = destino / f"respaldo_acervo_{marca}.zip"
    with tempfile.TemporaryDirectory(dir=settings.INSTANCIA_DIR / "tmp") as tmp:
        copia = Path(tmp) / "acervo.sqlite3"
        origen = sqlite3.connect(_ruta_db())
        dest = sqlite3.connect(copia)
        with dest:
            origen.backup(dest)
        integridad = dest.execute("PRAGMA integrity_check").fetchone()[0]
        conteos = _conteos(dest)
        dest.close()
        origen.close()
        if integridad != "ok":
            raise RuntimeError(f"La copia no pasó la verificación de integridad: {integridad}")

        archivos = {"acervo.sqlite3": _sha256(copia)}
        media = Path(settings.MEDIA_ROOT)
        lista_media = [p for p in media.rglob("*") if p.is_file()] if media.exists() else []
        for p in lista_media:
            archivos[f"media/{p.relative_to(media).as_posix()}"] = _sha256(p)
        manifiesto = {
            "producto": settings.NOMBRE_PRODUCTO,
            "version": settings.VERSION,
            "fecha": datetime.now().isoformat(timespec="seconds"),
            "integridad_sqlite": integridad,
            "conteos": conteos,
            "archivos": archivos,
        }
        parcial = final.with_suffix(".zip.parcial")
        with zipfile.ZipFile(parcial, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            z.write(copia, "acervo.sqlite3")
            for p in lista_media:
                z.write(p, f"media/{p.relative_to(media).as_posix()}")
            z.writestr("manifiesto.json", json.dumps(manifiesto, indent=2, ensure_ascii=False))
        parcial.replace(final)

    auditoria.registrar("respaldo", f"Respaldo creado: {final.name}", usuario=usuario,
                        datos={"ruta": str(final), "sha256": _sha256(final), "conteos": conteos})
    if conservar:
        rotar(destino, conservar)
    return final


def rotar(destino: Path, conservar: int):
    respaldos = sorted(destino.glob("respaldo_acervo_*.zip"))
    for viejo in respaldos[:-conservar]:
        viejo.unlink(missing_ok=True)


def listar(config=None) -> list[dict]:
    salida = []
    for p in sorted(carpeta_destino(config).glob("respaldo_acervo_*.zip"), reverse=True):
        st = p.stat()
        salida.append({"nombre": p.name, "ruta": p, "tamano": st.st_size,
                       "fecha": datetime.fromtimestamp(st.st_mtime)})
    return salida


def verificar(ruta: Path) -> dict:
    """Comprueba hashes del manifiesto e integridad de la base contenida."""
    resultado = {"ok": False, "errores": [], "manifiesto": {}}
    try:
        with zipfile.ZipFile(ruta) as z:
            manifiesto = json.loads(z.read("manifiesto.json"))
            resultado["manifiesto"] = manifiesto
            for nombre, esperado in manifiesto["archivos"].items():
                h = hashlib.sha256()
                with z.open(nombre) as f:
                    for bloque in iter(lambda: f.read(1024 * 1024), b""):
                        h.update(bloque)
                if h.hexdigest() != esperado:
                    resultado["errores"].append(f"Hash distinto en {nombre}")
            with tempfile.TemporaryDirectory(dir=settings.INSTANCIA_DIR / "tmp") as tmp:
                z.extract("acervo.sqlite3", tmp)
                con = sqlite3.connect(Path(tmp) / "acervo.sqlite3")
                integ = con.execute("PRAGMA integrity_check").fetchone()[0]
                con.close()
                if integ != "ok":
                    resultado["errores"].append(f"Integridad SQLite: {integ}")
    except (zipfile.BadZipFile, KeyError, ValueError, OSError, sqlite3.Error) as exc:
        resultado["errores"].append(f"{type(exc).__name__}: {exc}")
    resultado["ok"] = not resultado["errores"]
    return resultado


def restaurar(ruta: Path, usuario="") -> dict:
    """Restaura un respaldo verificado. Antes guarda una copia del estado actual."""
    v = verificar(ruta)
    if not v["ok"]:
        raise RuntimeError("El respaldo no pasó la verificación: " + "; ".join(v["errores"]))
    previo = crear_respaldo(None, usuario=usuario)
    connections.close_all()
    with tempfile.TemporaryDirectory(dir=settings.INSTANCIA_DIR / "tmp") as tmp:
        with zipfile.ZipFile(ruta) as z:
            z.extractall(tmp)
        src = sqlite3.connect(Path(tmp) / "acervo.sqlite3")
        dst = sqlite3.connect(_ruta_db())
        with dst:
            src.backup(dst)
        src.close()
        dst.close()
        media_tmp = Path(tmp) / "media"
        if media_tmp.exists():
            destino_media = Path(settings.MEDIA_ROOT)
            for p in media_tmp.rglob("*"):
                if p.is_file():
                    objetivo = destino_media / p.relative_to(media_tmp)
                    objetivo.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(p, objetivo)
    auditoria.registrar("restauracion", f"Restauración desde {Path(ruta).name}", usuario=usuario,
                        datos={"respaldo_previo": previo.name, "manifiesto": v["manifiesto"].get("fecha")})
    return {"ok": True, "respaldo_previo": previo.name}
