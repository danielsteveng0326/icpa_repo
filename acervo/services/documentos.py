"""Documentos HTML autocontenidos para evidencias y entrega (sin recursos externos).

Se abren sin red en cualquier navegador y se imprimen a PDF desde el diálogo de
impresión. Los usan la prueba de restauración, las evidencias PRO-SEG-01, el acta
de entrega y el anexo del PGD.
"""
from __future__ import annotations

from pathlib import Path

from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone


def contexto_base(titulo: str, **extra) -> dict:
    from ..models import Configuracion

    cfg = Configuracion.actual()
    return {
        "titulo": titulo, "institucion": cfg.nombre_institucion, "producto": settings.NOMBRE_PRODUCTO,
        "version": settings.VERSION, "generado": timezone.localtime().strftime("%Y-%m-%d %H:%M"), **extra,
    }


def html(plantilla: str, titulo: str, **contexto) -> str:
    return render_to_string(plantilla, contexto_base(titulo, **contexto))


def markdown_a_html(texto: str) -> str:
    import markdown

    return markdown.markdown(texto, extensions=["tables", "toc", "fenced_code", "sane_lists", "attr_list"])


def documento_markdown(ruta_md: Path, titulo: str | None = None, **contexto) -> str:
    """Un documento de docs/ como HTML autocontenido."""
    texto = Path(ruta_md).read_text(encoding="utf-8")
    titulo = titulo or texto.splitlines()[0].lstrip("# ").strip()
    return html("acervo/evidencias/base.html", titulo, contenido=markdown_a_html(texto), **contexto)


def carpeta_evidencias(*partes: str) -> Path:
    ruta = Path(settings.SGD_EXPORTES_DIR) / "evidencias"
    for p in partes:
        ruta = ruta / p
    ruta.mkdir(parents=True, exist_ok=True)
    return ruta
