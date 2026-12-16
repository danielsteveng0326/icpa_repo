"""Licencias de los componentes de terceros incluidos en vendor/ y de las fuentes tipográficas.

Lee los metadatos de cada paquete (`*.dist-info/METADATA`) y arma `licencias/TERCEROS.md`.
Estos componentes no forman parte de la cesión de derechos al Instituto: cada uno conserva su licencia
(requisitos v2, regla 8).
"""
from __future__ import annotations

from email.parser import Parser
from pathlib import Path

from django.conf import settings

FUENTES = [
    ("Bitter", "SIL Open Font License 1.1", "acervo/static/acervo/fonts/OFL-Bitter.txt"),
    ("Atkinson Hyperlegible", "SIL Open Font License 1.1", "acervo/static/acervo/fonts/OFL-Atkinson.txt"),
]


def _licencia(meta) -> str:
    for clave in ("License-Expression", "License"):
        valor = (meta.get(clave) or "").strip()
        if valor and len(valor) < 60:
            return valor
    clasificadores = [c.split("::")[-1].strip() for c in meta.get_all("Classifier") or [] if c.startswith("License ::")]
    return ", ".join(clasificadores) or "Ver el archivo de licencia del paquete"


def terceros(raiz: Path | None = None) -> list[dict]:
    vendor = Path(raiz or settings.BASE_DIR) / "vendor"
    salida = []
    for info in sorted(vendor.glob("*.dist-info")):
        meta = Parser().parsestr((info / "METADATA").read_text(encoding="utf-8", errors="replace"))
        archivos = sorted(p.relative_to(vendor.parent).as_posix() for p in info.rglob("*")
                          if p.is_file() and p.name.upper().startswith(("LICEN", "COPYING", "NOTICE")))
        sin_archivo = ""
        if not archivos:
            # Algunas ruedas (pyserial) no traen el archivo de licencia: el aviso va en la cabecera de cada módulo.
            superior = info / "top_level.txt"
            carpetas = superior.read_text(encoding="utf-8").split() if superior.exists() else []
            sin_archivo = "Aviso de copyright y licencia en la cabecera de los archivos de " + ", ".join(
                f"`vendor/{c}/`" for c in carpetas) if carpetas else ""
        salida.append({"nombre": meta.get("Name", info.name.split("-")[0]), "version": meta.get("Version", ""),
                       "licencia": _licencia(meta), "archivos": archivos, "url": meta.get("Home-page") or "",
                       "sin_archivo": sin_archivo})
    return salida


def terceros_md(raiz: Path | None = None) -> str:
    filas = [f"| {t['nombre']} | {t['version']} | {t['licencia']} | "
             f"{', '.join(f'`{a}`' for a in t['archivos']) or t['sin_archivo'] or '—'} |"
             for t in terceros(raiz)]
    fuentes = [f"| {n} | {lic} | `{a}` |" for n, lic, a in FUENTES]
    return "\n".join([
        "# Componentes de terceros",
        "",
        f"{settings.NOMBRE_PRODUCTO} incluye estos componentes, cada uno con su propia licencia. Todas son licencias permisivas "
        "(BSD, MIT, Apache 2.0, ZPL 2.1 y SIL OFL): permiten el uso institucional y la redistribución, también si el "
        "Instituto decide publicar el sistema con AGPL-3.0. No forman parte de la cesión de derechos del autor al "
        "Instituto. Los textos completos van dentro de cada paquete en `vendor/`.",
        "",
        "Este archivo se genera con `python manage.py generar_evidencias` y no se edita a mano.",
        "",
        "## Paquetes de Python (`vendor/`)",
        "",
        "| Paquete | Versión | Licencia | Texto de la licencia |",
        "|---|---|---|---|",
        *filas,
        "",
        "## Fuentes tipográficas",
        "",
        "| Fuente | Licencia | Texto |",
        "|---|---|---|",
        *fuentes,
        "",
    ])


def escribir_terceros(raiz: Path | None = None) -> Path:
    ruta = Path(raiz or settings.BASE_DIR) / "licencias" / "TERCEROS.md"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(terceros_md(raiz), encoding="utf-8")
    return ruta
