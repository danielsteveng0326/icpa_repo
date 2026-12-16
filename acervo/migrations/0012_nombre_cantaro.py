from django.db import migrations, models


def actualizar_nombre(apps, schema_editor):
    from acervo.services.auditoria import registrar

    configuraciones = apps.get_model("acervo", "Configuracion").objects.using(schema_editor.connection.alias)
    for anterior in ("Acervo Histórico", "SGD Acervo"):
        if configuraciones.filter(nombre_sistema=anterior).update(nombre_sistema="Cántaro"):
            registrar("configuracion", "Cambio del nombre del software", usuario="migración 0012",
                      datos={"anterior": anterior, "nuevo": "Cántaro"})


class Migration(migrations.Migration):
    dependencies = [("acervo", "0011_consulta_y_conservacion")]

    operations = [
        migrations.AlterField(
            model_name="configuracion",
            name="nombre_sistema",
            field=models.CharField(default="Cántaro", max_length=80),
        ),
        migrations.RunPython(actualizar_nombre, migrations.RunPython.noop),
    ]
