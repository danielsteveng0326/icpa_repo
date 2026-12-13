"""Instrumentos archivísticos ordenados: una carpeta por instrumento y versiones anulables.

- Los documentos pasan de `instrumentos/INS.03_v1.docx` a `instrumentos/INS.03/INS.03_v1.docx`
  (dentro de instancia/media). Se copian a su carpeta, se actualiza la referencia y el archivo
  anterior se borra solo cuando la migración termina bien. Si un archivo no está, se deja
  la referencia como estaba.
- Una versión cargada por error se puede anular: queda en el historial con su motivo.
- El código del instrumento solo admite letras sin tilde, números, punto y guion (nombra la carpeta).
"""
import os
import shutil

import django.core.validators
from django.conf import settings
from django.db import migrations, models, transaction

import acervo.models


def destino_de(codigo: str, numero: str, nombre: str) -> str:
    extension = os.path.splitext(nombre)[1].lower()
    numero = "".join(c if c.isalnum() or c in ".-" else "-" for c in str(numero)).strip("-.") or "1"
    return f"instrumentos/{codigo}/{codigo}_v{numero}{extension}"


def organizar(apps, schema_editor):
    Version = apps.get_model("acervo", "VersionInstrumento")
    raiz = str(settings.MEDIA_ROOT)
    por_borrar = []
    for v in Version.objects.select_related("instrumento"):
        nombre = v.archivo.name or ""
        nuevo = destino_de(v.instrumento.codigo, v.numero, nombre)
        if not nombre or nombre == nuevo:
            continue
        origen = os.path.join(raiz, nombre)
        destino = os.path.join(raiz, nuevo)
        if not os.path.exists(origen):
            continue
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        if not os.path.exists(destino):
            shutil.copy2(origen, destino)
        Version.objects.filter(pk=v.pk).update(archivo=nuevo)
        por_borrar.append(origen)

    def borrar():
        for ruta in por_borrar:
            try:
                os.remove(ruta)
            except OSError:
                pass

    transaction.on_commit(borrar)


class Migration(migrations.Migration):

    dependencies = [
        ('acervo', '0008_roles_instrumentos_y_tca'),
    ]

    operations = [
        migrations.AddField(
            model_name='versioninstrumento',
            name='anulada',
            field=models.BooleanField(default=False, help_text='Versión cargada por error: queda en el historial con su motivo, pero no se usa.'),
        ),
        migrations.AddField(
            model_name='versioninstrumento',
            name='anulada_el',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='versioninstrumento',
            name='anulada_por',
            field=models.CharField(blank=True, max_length=150),
        ),
        migrations.AddField(
            model_name='versioninstrumento',
            name='motivo_anulacion',
            field=models.CharField(blank=True, max_length=255, verbose_name='motivo de la anulación'),
        ),
        migrations.AlterField(
            model_name='instrumento',
            name='codigo',
            field=models.CharField(help_text='Ej.: INS.06. No cambia después: nombra la carpeta de sus documentos.', max_length=30, unique=True, validators=[django.core.validators.RegexValidator('^[A-Z0-9][A-Z0-9._-]{0,29}$', 'Use letras sin tilde, números, punto o guion, sin espacios (p. ej. INS.06). El código nombra la carpeta del instrumento.')], verbose_name='código'),
        ),
        migrations.AlterField(
            model_name='versioninstrumento',
            name='archivo',
            field=models.FileField(max_length=255, upload_to=acervo.models.ruta_documento_instrumento, validators=[django.core.validators.FileExtensionValidator(['docx', 'pdf', 'xlsx', 'doc', 'xls', 'odt', 'ods'])]),
        ),
        migrations.RunPython(organizar, migrations.RunPython.noop),
    ]
