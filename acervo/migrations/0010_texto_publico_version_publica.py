"""Recalcula el texto de la consulta libre (`texto_publico`) que quedó viejo (requisitos 4.6).

Hasta la 2.0.3, cuando la TCA del equipo ponía una unidad en versión pública lo hacía sin
recalcular ese texto: la consulta libre seguía encontrando la unidad por los nombres de las
personas y por el contenido que la ficha oculta, y el catálogo HTML público llevaba ese texto.

Aquí se recalcula en las unidades en que difiere del que les corresponde. Es un índice
derivado de la propia descripción: no se cambia ningún dato descriptivo.
"""

from django.db import migrations

CAMPOS_OCULTOS_SI_SENSIBLE = ("nombres", "alcance_contenido", "notas", "nota_archivero")


def _texto(u, publico: bool) -> str:
    """El mismo cálculo de `UnidadDescripcion.construir_texto_busqueda` (y de la migración 0006)."""
    from acervo.services.normalizar import normalizar

    partes = [
        u.codigo_referencia, u.codigo_anterior, u.codigo_ccd, u.titulo, u.fecha_texto,
        u.fecha_inicial_iso, str(u.anio_inicial or ""), u.productor, u.alcance_contenido,
        u.lugares, u.nombres, u.temas, u.notas, u.legajo,
    ]
    if publico and u.datos_sensibles:
        ocultos = {getattr(u, c) for c in CAMPOS_OCULTOS_SI_SENSIBLE}
        partes = [p for p in partes if p not in ocultos]
    return normalizar(" ".join(p for p in partes if p))


def recalcular(apps, schema_editor):
    UnidadDescripcion = apps.get_model("acervo", "UnidadDescripcion")
    for u in UnidadDescripcion.objects.all().iterator():
        nuevo = _texto(u, publico=True)
        if nuevo != u.texto_publico:
            UnidadDescripcion.objects.filter(pk=u.pk).update(texto_publico=nuevo)


class Migration(migrations.Migration):

    dependencies = [
        ("acervo", "0009_instrumentos_por_carpeta"),
    ]

    operations = [
        migrations.RunPython(recalcular, migrations.RunPython.noop),
    ]
