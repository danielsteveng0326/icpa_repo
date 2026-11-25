"""Bloque B: búsqueda avanzada por campo, listas editables y rótulos (requisitos v2, secciones 5 y 9).

* Columnas normalizadas por campo (B-02), calculadas para todas las unidades existentes.
* Los puntos de acceso de lugar guardan su clave con los tramos separados por «/» (P27).
* Listas controladas editables (RF-05): soporte, con los valores aprobados y los que pidió el
  equipo (VHS, microfilme; P21), y tipo de escritura (F-07).
* Dirección del sistema en la red local para el QR de los rótulos (RF-20).
Nada se borra: solo se agregan columnas y valores.
"""

from django.db import migrations, models


SOPORTES = ["Papel", "Pergamino", "Fotografía", "Plano", "Microfilme", "VHS", "Digital", "Otro"]
ESCRITURAS = ["Manuscrita", "Mecanografiada", "Impresa", "Mixta"]


def llenar(apps, schema_editor):
    from acervo.services.normalizar import normalizar
    from acervo.services.reglas_datos import clave_ruta, columnas_busqueda

    UnidadDescripcion = apps.get_model("acervo", "UnidadDescripcion")
    PuntoAcceso = apps.get_model("acervo", "PuntoAcceso")
    Termino = apps.get_model("acervo", "Termino")
    for u in UnidadDescripcion.objects.all().iterator():
        UnidadDescripcion.objects.filter(pk=u.pk).update(**columnas_busqueda(u))
    for pa in PuntoAcceso.objects.filter(tipo="lugar").iterator():
        PuntoAcceso.objects.filter(pk=pa.pk).update(clave=clave_ruta(pa.nombre.split("/"))[:500])
    for tipo, valores, fuente in (("soporte", SOPORTES, "Anexo A de la propuesta y respuesta P21"),
                                  ("escritura", ESCRITURAS, "Ficha F-07 de los requisitos v2")):
        for i, valor in enumerate(valores, start=1):
            Termino.objects.get_or_create(
                tipo=tipo, normalizado=normalizar(valor),
                defaults={"termino": valor, "orden": i, "fuente": fuente, "validado": True, "activo": True})


class Migration(migrations.Migration):

    dependencies = [
        ('acervo', '0004_grupo_descriptor'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='termino',
            options={'ordering': ['tipo', 'orden', 'termino'], 'verbose_name': 'término'},
        ),
        migrations.AddField(
            model_name='configuracion',
            name='direccion_red',
            field=models.CharField(blank=True, default='', help_text='Ej.: http://192.168.1.20:8000. La usan el QR de los rótulos y el enlace permanente de las fichas. Si cambia, hay que reimprimir los rótulos.', max_length=120, verbose_name='dirección del sistema en la red local'),
        ),
        migrations.AddField(
            model_name='termino',
            name='activo',
            field=models.BooleanField(default=True, help_text='Los valores de las listas no se borran: se desactivan.'),
        ),
        migrations.AddField(
            model_name='termino',
            name='orden',
            field=models.PositiveSmallIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='termino',
            name='validado',
            field=models.BooleanField(default=True, help_text='Lo que propone el sistema queda en borrador hasta que una persona lo valida.'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='n_alcance',
            field=models.TextField(blank=True, default='', editable=False),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='n_codigo',
            field=models.TextField(blank=True, default='', editable=False),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='n_lugares',
            field=models.TextField(blank=True, default='', editable=False),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='n_notas',
            field=models.TextField(blank=True, default='', editable=False),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='n_personas',
            field=models.TextField(blank=True, default='', editable=False),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='n_productor',
            field=models.TextField(blank=True, default='', editable=False),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='n_temas',
            field=models.TextField(blank=True, default='', editable=False),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='n_titulo',
            field=models.TextField(blank=True, default='', editable=False),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='tipo_escritura',
            field=models.CharField(blank=True, help_text='Manuscrita, mecanografiada, impresa... (lista editable en Listas controladas).', max_length=60, verbose_name='tipo de escritura'),
        ),
        migrations.AlterField(
            model_name='termino',
            name='tipo',
            field=models.CharField(choices=[('serie', 'Serie / subserie'), ('tipologia', 'Tipología documental'), ('productor', 'Productor / dependencia'), ('tema', 'Tema'), ('lugar', 'Lugar'), ('soporte', 'Soporte (lista controlada)'), ('escritura', 'Tipo de escritura (lista controlada)')], max_length=12),
        ),
        migrations.RunPython(llenar, migrations.RunPython.noop),
    ]
