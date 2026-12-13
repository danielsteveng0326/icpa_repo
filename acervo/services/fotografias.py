"""Fotografías de la pantalla de ingreso (decisión de Daniel del 2026-12-13: solo allí, no en el inicio).

El sistema muestra las imágenes (jpg, jpeg, png o webp) que haya en la carpeta
`instancia/fotografias/`. Si hay varias, rotan: cada visita muestra una. El crédito
de cada una está en `creditos.json`, en la misma carpeta; si no está ahí, sale del
nombre del archivo, sin el número final («Parque principal 2.jpg» se muestra como
«Parque principal»).

Para cambiar la fotografía basta con copiar otra imagen en la carpeta, o subirla desde
Administración → Institución y acceso. Retirar una fotografía la mueve a la subcarpeta
«retiradas»: no se borra. Subir y retirar quedan en la bitácora.

En una instalación nueva la carpeta se llena con `datos/fotografias/` una sola vez
(`sembrar`); las actualizaciones del sistema no la vuelven a llenar.
"""
from __future__ import annotations

import json
import random
import re
import shutil
from pathlib import Path

from django.conf import settings

from . import auditoria

EXTENSIONES = (".jpg", ".jpeg", ".png", ".webp")
MAX_BYTES = 15 * 1024 * 1024
RUTA_SEMILLA = Path(settings.BASE_DIR) / "datos" / "fotografias"
MARCA_SEMBRADA = ".sembrada"
CREDITOS = "creditos.json"
RETIRADAS = "retiradas"
FIRMAS = {
    ".jpg": (b"\xff\xd8\xff",), ".jpeg": (b"\xff\xd8\xff",), ".png": (b"\x89PNG\r\n\x1a\n",), ".webp": (b"RIFF",),
}


def carpeta() -> Path:
    from nucleo.rutas import INSTANCIA_DIR

    ruta = Path(INSTANCIA_DIR) / "fotografias"
    ruta.mkdir(parents=True, exist_ok=True)
    return ruta


def _imagenes(ruta: Path) -> list[Path]:
    if not ruta.exists():
        return []
    return sorted((f for f in ruta.iterdir() if f.is_file() and f.suffix.lower() in EXTENSIONES),
                  key=lambda f: f.name.lower())


def sembrar() -> int:
    """Copia las fotografías de `datos/fotografias/` en una carpeta que nunca se llenó. Devuelve cuántas."""
    destino = carpeta()
    if (destino / MARCA_SEMBRADA).exists():
        return 0
    copiadas = 0
    if not _imagenes(destino):
        for f in _imagenes(RUTA_SEMILLA):
            shutil.copy2(f, destino / f.name)
            copiadas += 1
        if (RUTA_SEMILLA / CREDITOS).exists() and not (destino / CREDITOS).exists():
            shutil.copy2(RUTA_SEMILLA / CREDITOS, destino / CREDITOS)
    (destino / MARCA_SEMBRADA).write_text("La carpeta ya se llenó con datos/fotografias/ en la instalación.\n",
                                          encoding="utf-8")
    return copiadas


def _creditos() -> dict:
    try:
        datos = json.loads((carpeta() / CREDITOS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: str(v) for k, v in datos.items() if not k.startswith("_")} if isinstance(datos, dict) else {}


def credito_de(nombre: str, creditos: dict | None = None) -> str:
    creditos = _creditos() if creditos is None else creditos
    if creditos.get(nombre):
        return creditos[nombre].strip()
    base = Path(nombre).stem.replace("_", " ")
    base = re.sub(r"\s*[-(]?\s*(?<!\d)\d{1,3}\)?$", "", base).strip(" -")  # «… 2», «… (2)»; no un año
    return base[:1].upper() + base[1:] if base else ""


def lista() -> list[dict]:
    creditos = _creditos()
    return [{"nombre": f.name, "credito": credito_de(f.name, creditos), "kb": max(1, f.stat().st_size // 1024)}
            for f in _imagenes(carpeta())]


def elegir() -> dict | None:
    """Una fotografía para mostrar (rotan al azar en cada visita), o None si la carpeta está vacía."""
    fotos = lista()
    return random.choice(fotos) if fotos else None


def ruta_segura(nombre: str) -> Path | None:
    """La imagen con ese nombre dentro de la carpeta; None si el nombre intenta salir de ella."""
    if not nombre or "/" in nombre or "\\" in nombre or nombre.startswith(".") or ".." in nombre:
        return None
    base = carpeta().resolve()
    ruta = (base / nombre).resolve()
    if ruta.parent != base or ruta.suffix.lower() not in EXTENSIONES or not ruta.is_file():
        return None
    return ruta


def _nombre_libre(destino: Path, nombre: str) -> Path:
    ruta = destino / nombre
    n = 2
    while ruta.exists():
        ruta = destino / f"{Path(nombre).stem} {n}{Path(nombre).suffix}"
        n += 1
    return ruta


def _limpiar_nombre(texto: str) -> str:
    texto = re.sub(r"[\\/:*?\"<>|\r\n\t]+", " ", texto or "")
    return re.sub(r"\s+", " ", texto).strip(" .")[:120]


def subir(archivo, credito: str = "", usuario="") -> str:
    """Guarda una imagen en la carpeta. El crédito, si se escribe, queda como nombre del archivo."""
    if archivo is None:
        raise ValueError("Elija una imagen (jpg, png o webp).")
    extension = Path(archivo.name).suffix.lower()
    if extension not in EXTENSIONES:
        raise ValueError("La fotografía debe ser jpg, png o webp.")
    if archivo.size > MAX_BYTES:
        raise ValueError("La fotografía pesa más de 15 MB. Redúzcala antes de subirla.")
    cabeza = archivo.read(16)
    archivo.seek(0)
    if not any(cabeza.startswith(f) for f in FIRMAS[extension]) or (extension == ".webp" and cabeza[8:12] != b"WEBP"):
        raise ValueError("El archivo no es una imagen válida.")
    nombre = _limpiar_nombre(credito) or _limpiar_nombre(Path(archivo.name).stem) or "Fotografía"
    ruta = _nombre_libre(carpeta(), nombre + (".jpg" if extension == ".jpeg" else extension))
    with ruta.open("wb") as destino:
        for bloque in archivo.chunks():
            destino.write(bloque)
    auditoria.registrar("fotografias", f"Agregó la fotografía «{ruta.name}»", usuario=usuario,
                        datos={"archivo": ruta.name, "credito": credito_de(ruta.name), "bytes": archivo.size})
    return ruta.name


def retirar(nombre: str, usuario="") -> Path:
    ruta = ruta_segura(nombre)
    if ruta is None:
        raise ValueError("Esa fotografía no está en la carpeta.")
    destino = carpeta() / RETIRADAS
    destino.mkdir(exist_ok=True)
    final = _nombre_libre(destino, ruta.name)
    shutil.move(str(ruta), str(final))
    auditoria.registrar("fotografias", f"Retiró la fotografía «{ruta.name}» (movida a «{RETIRADAS}»)",
                        usuario=usuario, datos={"archivo": ruta.name, "destino": f"{RETIRADAS}/{final.name}"})
    return final
