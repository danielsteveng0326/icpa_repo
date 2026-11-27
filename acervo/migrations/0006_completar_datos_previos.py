"""Completa los campos de la versión 2 en las descripciones que ya existían (revisión del Bloque C).

Las migraciones 0003 y 0005 agregaron columnas, pero las unidades previas quedaban:

* sin `texto_publico`: la consulta pública y el catálogo estático no las encontraban;
* sin fecha AAAA-MM-DD (`fecha_inicial_iso`, `fecha_final_iso`): al editarlas en el
  formulario se perdían la fecha y los años, porque el formulario ya solo usa esos campos;
* sin puntos de acceso (índices de personas, lugares y temas).

Aquí se calculan a partir de los datos que ya tenían. No se borra ni se cambia ningún
valor existente: solo se llenan los campos vacíos.
"""

from django.db import migrations

CAMPOS_OCULTOS_SI_SENSIBLE = ("nombres", "alcance_contenido", "notas", "nota_archivero")


def _texto(u, publico: bool) -> str:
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


def completar(apps, schema_editor):
    from acervo.services.reglas_datos import puntos_de_acceso

    UnidadDescripcion = apps.get_model("acervo", "UnidadDescripcion")
    PuntoAcceso = apps.get_model("acervo", "PuntoAcceso")
    con_puntos = set(PuntoAcceso.objects.values_list("unidad_id", flat=True).distinct())
    for u in UnidadDescripcion.objects.all().iterator():
        cambios = {}
        if not u.fecha_inicial_iso:
            iso = u.fecha_inicial.isoformat() if u.fecha_inicial else (str(u.anio_inicial) if u.anio_inicial else "")
            if iso:
                cambios["fecha_inicial_iso"] = u.fecha_inicial_iso = iso
        if not u.fecha_final_iso:
            iso = u.fecha_final.isoformat() if u.fecha_final else (str(u.anio_final) if u.anio_final else "")
            if iso:
                cambios["fecha_final_iso"] = u.fecha_final_iso = iso
        if not u.texto_publico:
            cambios["texto_publico"] = _texto(u, publico=True)
        if cambios:
            UnidadDescripcion.objects.filter(pk=u.pk).update(**cambios)
        if u.pk not in con_puntos and (u.nombres or u.lugares or u.temas):
            nuevos = [PuntoAcceso(unidad_id=u.pk, orden=i, **p) for i, p in enumerate(puntos_de_acceso(u))]
            if nuevos:
                PuntoAcceso.objects.bulk_create(nuevos)


class Migration(migrations.Migration):

    dependencies = [
        ("acervo", "0005_busqueda_listas_rotulos"),
    ]

    operations = [
        migrations.RunPython(completar, migrations.RunPython.noop),
    ]
