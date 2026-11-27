"""Cuentas de «Descriptor» para cada miembro del equipo (pregunta 8.6, decisión de Daniel).

El grupo no lleva permisos de Django: el sistema decide qué puede hacer cada
perfil en acervo/permisos.py. Así la bitácora muestra quién hizo cada cambio.
"""
from django.db import migrations

GRUPO = "Descriptor"


def crear_grupo(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Group.objects.get_or_create(name=GRUPO)


class Migration(migrations.Migration):

    dependencies = [
        ("acervo", "0003_estructura_v2"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [
        migrations.RunPython(crear_grupo, migrations.RunPython.noop),
    ]
