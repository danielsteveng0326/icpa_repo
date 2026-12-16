"""Respaldo, verificación y restauración (Cronograma act. 7.1 y 16.1).

Un respaldo es un .zip autocontenido:
    acervo.sqlite3     copia en caliente con la API de respaldo de SQLite
    media/...          logo, fondo, objetos digitales y documentos de los instrumentos (una carpeta por código)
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
    for tabla in ("acervo_unidaddescripcion", "acervo_caja", "acervo_eventoauditoria", "acervo_objetodigital",
                  "acervo_medicionambiental", "acervo_equivalenciaindice", "acervo_archivoversion"):
        try:
            salida[tabla] = con.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]  # noqa: S608
        except sqlite3.Error:
            salida[tabla] = None
    return salida


def crear_respaldo(config=None, usuario="", conservar: int | None = None) -> Path:
    destino = carpeta_destino(config)
    marca = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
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


RONDAS = {1: "Ronda 1 · durante la ejecución", 2: "Ronda 2 · al cierre"}
CAMPOS_MUESTRA = ("codigo_referencia", "titulo", "fecha_inicial_iso", "fecha_final_iso", "folios", "caja_id", "legajo",
                  "nombres", "lugares", "temas", "nivel_acceso", "datos_sensibles")
ALIAS_PRUEBA = "prueba_restauracion"


def _tablas(con: sqlite3.Connection) -> dict:
    nombres = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'acervo_%' ORDER BY name")]
    return {n: con.execute(f'SELECT COUNT(*) FROM "{n}"').fetchone()[0] for n in nombres}  # noqa: S608


def probar_restauracion(ruta: Path | None = None, usuario="", ronda: int | None = None, config=None) -> dict:
    """Prueba formal de restauración (RNF-04, RF-11; actividad 7.1) sin tocar los datos vivos.

    Crea (o toma) un respaldo, lo verifica, lo restaura en una carpeta temporal aparte y
    comprueba la base restaurada: integridad, claves foráneas, conteos del manifiesto, cadena
    de auditoría, archivos digitales y una muestra de unidades comparada con la base viva.
    Deja un informe en HTML y JSON y un evento en la bitácora.
    """
    import time

    from django.db import connections as conexiones

    from ..models import Configuracion, UnidadDescripcion
    from . import documentos

    config = config or Configuracion.actual()
    t0 = time.perf_counter()
    creado = ruta is None
    if creado:
        ruta = crear_respaldo(config, usuario=usuario, conservar=config.respaldos_a_conservar)
    ruta = Path(ruta)
    t_respaldo = time.perf_counter() - t0
    verificacion = verificar(ruta)
    manifiesto = verificacion.get("manifiesto", {})
    comprobaciones: list[dict] = []

    def comprobar(nombre: str, ok: bool, detalle: str = ""):
        comprobaciones.append({"nombre": nombre, "ok": bool(ok), "detalle": detalle})

    comprobar("Huellas SHA-256 del manifiesto e integridad del respaldo", verificacion["ok"],
              "; ".join(verificacion["errores"]) or f"{len(manifiesto.get('archivos', {}))} archivos")
    t1 = time.perf_counter()
    if verificacion["ok"]:
        with tempfile.TemporaryDirectory(dir=settings.INSTANCIA_DIR / "tmp") as tmp:
            with zipfile.ZipFile(ruta) as z:
                z.extractall(tmp)
            base = Path(tmp) / "acervo.sqlite3"
            con = sqlite3.connect(base)
            integridad = con.execute("PRAGMA integrity_check").fetchone()[0]
            claves = con.execute("PRAGMA foreign_key_check").fetchall()
            conteos_tablas = _tablas(con)
            conteos = _conteos(con)
            con.close()
            comprobar("Integridad de la base restaurada (PRAGMA integrity_check)", integridad == "ok", integridad)
            comprobar("Integridad referencial (PRAGMA foreign_key_check)", not claves, f"{len(claves)} problemas")
            distintos = {k: (v, conteos.get(k)) for k, v in manifiesto.get("conteos", {}).items() if conteos.get(k) != v}
            comprobar("Conteos iguales a los del manifiesto", not distintos,
                      ", ".join(f"{k.replace('acervo_', '')}: {v}" for k, v in conteos.items()) if not distintos
                      else f"distintos: {distintos}")
            archivos_media = [n for n in manifiesto.get("archivos", {}) if n.startswith("media/")]
            faltan = [n for n in archivos_media if not (Path(tmp) / n).exists()
                      or _sha256(Path(tmp) / n) != manifiesto["archivos"][n]]
            comprobar("Archivos digitales restaurados con su huella", not faltan,
                      f"{len(archivos_media)} archivos" + (f"; con problemas: {faltan[:5]}" if faltan else ""))

            # Conexión solo de este hilo, sin tocar la configuración global que usan los demás hilos del servidor.
            ajustes = {**conexiones["default"].settings_dict, "NAME": str(base)}
            conexiones[ALIAS_PRUEBA] = conexiones["default"].__class__(ajustes, alias=ALIAS_PRUEBA)
            try:
                cadena = auditoria.verificar_cadena(using=ALIAS_PRUEBA)
                comprobar("Cadena de auditoría de la copia restaurada", cadena["integra"],
                          f"{cadena['total']} eventos" + (f"; rota en {cadena['evento']}: {cadena['motivo']}"
                                                          if not cadena["integra"] else ""))
                restauradas = UnidadDescripcion.objects.using(ALIAS_PRUEBA)
                ids = list(restauradas.order_by("pk").values_list("pk", flat=True))
                paso = max(1, len(ids) // 20)
                muestra = ids[::paso][:20]
                fecha_respaldo = manifiesto.get("fecha", "")
                iguales, cambiadas, diferencias = 0, 0, []
                vivas = {u.pk: u for u in UnidadDescripcion.objects.filter(pk__in=muestra)}
                for u in restauradas.filter(pk__in=muestra):
                    viva = vivas.get(u.pk)
                    distintos_campos = [c for c in CAMPOS_MUESTRA if viva is None or getattr(u, c) != getattr(viva, c)]
                    if not distintos_campos:
                        iguales += 1
                    elif viva is not None and timezone_iso(viva.modificado) > fecha_respaldo:
                        cambiadas += 1  # se editó después del respaldo: diferencia esperada
                    else:
                        diferencias.append({"pk": u.pk, "campos": distintos_campos})
                comprobar("Muestra de unidades igual a la base viva", not diferencias,
                          f"{iguales} iguales" + (f", {cambiadas} editadas después del respaldo" if cambiadas else "")
                          + (f"; distintas: {diferencias}" if diferencias else ""))
            finally:
                # La conexión se cierra antes de borrar la carpeta temporal (Windows no borra archivos abiertos).
                try:
                    conexiones[ALIAS_PRUEBA].close()
                    del conexiones[ALIAS_PRUEBA]
                except Exception:  # noqa: BLE001
                    pass
    else:
        conteos_tablas = {}
    t_restaurar = time.perf_counter() - t1

    ok = all(c["ok"] for c in comprobaciones)
    informe = {
        "ok": ok, "ronda": ronda, "ronda_texto": RONDAS.get(ronda, "Prueba adicional"),
        "respaldo": ruta.name, "ruta": str(ruta), "sha256": _sha256(ruta), "tamano": ruta.stat().st_size,
        "respaldo_creado_para_la_prueba": creado, "fecha_respaldo": manifiesto.get("fecha", ""),
        "version_respaldo": manifiesto.get("version", ""), "fecha_prueba": datetime.now().isoformat(timespec="seconds"),
        "usuario": getattr(usuario, "username", usuario) or "", "comprobaciones": comprobaciones,
        "tablas": conteos_tablas, "segundos_respaldo": round(t_respaldo, 2), "segundos_restauracion": round(t_restaurar, 2),
    }
    carpeta = documentos.carpeta_evidencias("pruebas_restauracion")
    base_nombre = f"{datetime.now().strftime('%Y-%m-%d_%H%M%S')}_ronda-{ronda or 'x'}"
    (carpeta / f"{base_nombre}.json").write_text(json.dumps(informe, indent=2, ensure_ascii=False), encoding="utf-8")
    (carpeta / f"{base_nombre}.html").write_text(
        documentos.html("acervo/evidencias/restauracion.html", "Prueba de restauración del respaldo", i=informe),
        encoding="utf-8")
    informe["informe_html"] = str(carpeta / f"{base_nombre}.html")
    auditoria.registrar(
        "prueba_restauracion",
        f"Prueba de restauración ({informe['ronda_texto']}): {'correcta' if ok else 'CON ERRORES'} · {ruta.name}",
        usuario=usuario, datos={k: informe[k] for k in ("ok", "ronda", "respaldo", "sha256", "segundos_restauracion",
                                                        "informe_html")},
    )
    return informe


def timezone_iso(valor) -> str:
    from django.utils import timezone

    return timezone.localtime(valor).replace(tzinfo=None).isoformat(timespec="seconds")


def historial_pruebas(limite: int = 20) -> list[dict]:
    from ..models import EventoAuditoria

    return [{"fecha": e.fecha, "usuario": e.usuario, **e.datos}
            for e in EventoAuditoria.objects.filter(accion="prueba_restauracion").order_by("-id")[:limite]]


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
