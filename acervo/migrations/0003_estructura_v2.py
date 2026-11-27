"""Versión 2, estructura de datos del equipo (requisitos v2, 4.1 a 4.6).

* Ubicación (decisión 8.2): el estante es el tramo y el cuerpo cada módulo. La
  geometría y el mapa de LED pasan del estante al cuerpo. Cada estante existente
  recibe su cuerpo 1 con la misma geometría y el mismo LED, y sus cajas pasan a
  ese cuerpo: ninguna caja cambia de lugar ni de LED con esta migración.
* El código de referencia actual se copia a «código anterior» antes de que la
  importación v2 asigne el nuevo (decisión 8.1).
* El brillo de la tira se limita al 20 % (salvaguarda de conservación, 4.3).
"""

import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


CAMPOS_CUERPO = ("entrepanos", "cajas_por_entrepano", "entrepano_1_arriba", "led_canal", "led_inicio",
                 "leds_por_caja", "leds_entre_entrepanos", "orden_led", "serpentina")


def copiar_a_cuerpos(apps, schema_editor):
    Estante = apps.get_model("acervo", "Estante")
    Cuerpo = apps.get_model("acervo", "Cuerpo")
    Caja = apps.get_model("acervo", "Caja")
    UnidadDescripcion = apps.get_model("acervo", "UnidadDescripcion")
    Configuracion = apps.get_model("acervo", "Configuracion")
    for e in Estante.objects.all():
        cuerpo = Cuerpo.objects.create(estante=e, numero=1, orden_mapa=e.orden_mapa,
                                       **{c: getattr(e, c) for c in CAMPOS_CUERPO})
        Caja.objects.filter(estante=e).update(cuerpo=cuerpo)
    for u in UnidadDescripcion.objects.exclude(codigo_referencia="").only("pk", "codigo_referencia"):
        UnidadDescripcion.objects.filter(pk=u.pk, codigo_anterior="").update(codigo_anterior=u.codigo_referencia)
    Configuracion.objects.filter(led_brillo__gt=51).update(led_brillo=51)


class Migration(migrations.Migration):

    dependencies = [
        ('acervo', '0002_animacion_en_pantalla'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='caja',
            options={'ordering': ['cuerpo', 'entrepano', 'posicion']},
        ),
        migrations.AddField(
            model_name='caja',
            name='subseccion',
            field=models.ForeignKey(blank=True, help_text='La numeración de cajas se repite entre subsecciones (Misceláneo, Judicial, Tesorería).', limit_choices_to={'nivel': 'subseccion'}, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='cajas_de_subseccion', to='acervo.unidaddescripcion'),
        ),
        migrations.AddField(
            model_name='caja',
            name='ubicacion_matriz',
            field=models.JSONField(blank=True, default=dict, help_text='Ubicación original de la matriz (texto y valores leídos), para verificarla en sitio.', verbose_name='ubicación según la matriz'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='actualizado_por',
            field=models.CharField(blank=True, max_length=150, verbose_name='última edición por'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='codigo_anterior',
            field=models.CharField(blank=True, help_text='Código o ubicación tal como venía en la matriz, o el código previo a un cambio de caja o legajo.', max_length=255, verbose_name='código anterior'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='consecutivo',
            field=models.PositiveIntegerField(blank=True, help_text='Se asigna una vez (por folio inicial y fila de la matriz) y no se recalcula (decisión 8.1).', null=True, verbose_name='consecutivo en el legajo'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='datos_sensibles',
            field=models.BooleanField(default=False, help_text='La pone el archivista. El catálogo público la describe sin nombres de personas y la consulta completa es en sala (P29).', verbose_name='contiene datos sensibles'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='descrito_en',
            field=models.DateField(blank=True, null=True, verbose_name='descrito el'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='descrito_por',
            field=models.CharField(blank=True, help_text='Lo llena el sistema con el usuario que creó la descripción (pregunta 8.5).', max_length=150, verbose_name='descrito por'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='fecha_deducida',
            field=models.BooleanField(default=False, help_text='Se muestra entre corchetes, por ejemplo [1916], y requiere nota del archivero (P17).', verbose_name='fecha deducida por el archivista'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='fecha_final_copiada',
            field=models.BooleanField(default=False, help_text='La unidad no traía fecha final y se puso la misma fecha inicial (P19).', verbose_name='fecha final copiada de la inicial'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='fecha_final_iso',
            field=models.CharField(blank=True, max_length=10, verbose_name='fecha final (AAAA-MM-DD)'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='fecha_inicial_iso',
            field=models.CharField(blank=True, help_text='Fecha completa o parcial con la parte conocida: AAAA, AAAA-MM o AAAA-MM-DD (P16).', max_length=10, verbose_name='fecha inicial (AAAA-MM-DD)'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='folio_final',
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='folio_final_cara',
            field=models.CharField(blank=True, choices=[('R', 'Recto'), ('V', 'Vuelto')], default='', max_length=1),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='folio_inicial',
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='folio_inicial_cara',
            field=models.CharField(blank=True, choices=[('R', 'Recto'), ('V', 'Vuelto')], default='', max_length=1),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='motivo_sensible',
            field=models.CharField(blank=True, max_length=255, verbose_name='motivo de los datos sensibles'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='provisional',
            field=models.BooleanField(default=False, help_text='Sección o subsección provisional hasta la historia institucional (P02, P06).'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='sigla',
            field=models.CharField(blank=True, help_text='Sigla que entra en el código de referencia: el fondo (ALCALDIA) y la subsección (MIS, JUD, TES).', max_length=20),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='texto_publico',
            field=models.TextField(blank=True, editable=False, help_text='Texto de búsqueda para la consulta pública: sin nombres ni contenido si hay datos sensibles.'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='valores_originales',
            field=models.JSONField(blank=True, default=dict, editable=False, help_text='Valor de cada dato antes de normalizarlo (nada se corrige en silencio).'),
        ),
        migrations.AlterField(
            model_name='caja',
            name='entrepano',
            field=models.PositiveSmallIntegerField(help_text='Repisa del cuerpo, de arriba hacia abajo.'),
        ),
        migrations.AlterField(
            model_name='caja',
            name='led_inicio_manual',
            field=models.PositiveIntegerField(blank=True, help_text='Excepción: solo si la caja no sigue el patrón del cuerpo.', null=True),
        ),
        migrations.AlterField(
            model_name='caja',
            name='posicion',
            field=models.PositiveSmallIntegerField(help_text='Posición de izquierda a derecha en el entrepaño. Sirve para la vista de sala; no va en la signatura.'),
        ),
        migrations.AlterField(
            model_name='configuracion',
            name='led_brillo',
            field=models.PositiveSmallIntegerField(default=51, help_text='Máximo 51 de 255 (20 %): salvaguarda de conservación de los documentos.', validators=[django.core.validators.MaxValueValidator(51)], verbose_name='brillo'),
        ),
        migrations.AlterField(
            model_name='estante',
            name='cara',
            field=models.CharField(blank=True, default='', help_text='Solo para estantes de doble cara. En el depósito actual no se usa.', max_length=2),
        ),
        migrations.AlterField(
            model_name='unidaddescripcion',
            name='codigo_ccd',
            field=models.CharField(blank=True, help_text='Opcional. El equipo decidió no codificar secciones ni series (P06 a P08).', max_length=30, verbose_name='código en el cuadro de clasificación'),
        ),
        migrations.AlterField(
            model_name='unidaddescripcion',
            name='lugares',
            field=models.TextField(blank=True, help_text='Una ruta por línea, de lo general a lo particular, separada por «/». Ej.: El Carmen de Viboral/ La Chapa/ Santo Domingo (P27).', verbose_name='lugares'),
        ),
        migrations.AlterField(
            model_name='unidaddescripcion',
            name='nivel',
            field=models.CharField(choices=[('fondo', 'Fondo'), ('seccion', 'Sección'), ('subseccion', 'Subsección'), ('serie', 'Serie'), ('subserie', 'Subserie'), ('expediente', 'Unidad documental compuesta'), ('unidad', 'Unidad documental simple')], max_length=12, verbose_name='nivel de descripción (3.1.4)'),
        ),
        migrations.AlterField(
            model_name='unidaddescripcion',
            name='nombres',
            field=models.TextField(blank=True, help_text='Una persona por línea: Apellidos, Nombres (Cargo/rol). El rol se escribe tal como aparece (P26).', verbose_name='personas'),
        ),
        migrations.AlterField(
            model_name='unidaddescripcion',
            name='notas',
            field=models.TextField(blank=True, help_text='Incluye las condiciones físicas observadas (P24).', verbose_name='notas y observaciones (3.6.1)'),
        ),
        migrations.AlterField(
            model_name='unidaddescripcion',
            name='temas',
            field=models.TextField(blank=True, help_text='El tema y el tipo documental van juntos; pueden ir en líneas separadas (P28).', verbose_name='temas y tipos documentales'),
        ),
        migrations.CreateModel(
            name='Cuerpo',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('numero', models.PositiveSmallIntegerField(help_text='Número del cuerpo, de izquierda a derecha.')),
                ('entrepanos', models.PositiveSmallIntegerField(default=5, validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(20)])),
                ('cajas_por_entrepano', models.PositiveSmallIntegerField(default=4, validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(30)])),
                ('entrepano_1_arriba', models.BooleanField(default=True, help_text='El entrepaño 1 es el superior.')),
                ('led_canal', models.PositiveSmallIntegerField(default=0, help_text='Salida del controlador (0 si hay una sola tira).')),
                ('led_inicio', models.PositiveIntegerField(default=0, help_text='Índice del primer LED de este cuerpo en la tira.')),
                ('leds_por_caja', models.PositiveSmallIntegerField(default=13, validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(60)])),
                ('leds_entre_entrepanos', models.PositiveSmallIntegerField(default=2, help_text='LED sin uso entre un entrepaño y el siguiente.')),
                ('orden_led', models.CharField(choices=[('izq_der', 'Izquierda → derecha'), ('der_izq', 'Derecha → izquierda')], default='izq_der', max_length=8)),
                ('serpentina', models.BooleanField(default=False, help_text='La tira va y vuelve (zigzag) entre entrepaños.')),
                ('orden_mapa', models.PositiveSmallIntegerField(default=0)),
                ('estante', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='cuerpos', to='acervo.estante')),
            ],
            options={
                'ordering': ['estante__deposito__codigo', 'estante__orden_mapa', 'estante__numero', 'orden_mapa', 'numero'],
                'unique_together': {('estante', 'numero')},
            },
        ),
        migrations.AlterUniqueTogether(
            name='caja',
            unique_together=set(),
        ),
        migrations.AddField(
            model_name='caja',
            name='cuerpo',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='cajas', to='acervo.cuerpo'),
        ),
        migrations.RunPython(copiar_a_cuerpos, migrations.RunPython.noop),
        migrations.AlterUniqueTogether(
            name='caja',
            unique_together={('cuerpo', 'entrepano', 'posicion'), ('subseccion', 'numero')},
        ),
        migrations.RemoveField(
            model_name='caja',
            name='estante',
        ),
        migrations.RemoveField(
            model_name='estante',
            name='cajas_por_entrepano',
        ),
        migrations.RemoveField(
            model_name='estante',
            name='entrepano_1_arriba',
        ),
        migrations.RemoveField(
            model_name='estante',
            name='entrepanos',
        ),
        migrations.RemoveField(
            model_name='estante',
            name='led_canal',
        ),
        migrations.RemoveField(
            model_name='estante',
            name='led_inicio',
        ),
        migrations.RemoveField(
            model_name='estante',
            name='leds_entre_entrepanos',
        ),
        migrations.RemoveField(
            model_name='estante',
            name='leds_por_caja',
        ),
        migrations.RemoveField(
            model_name='estante',
            name='orden_led',
        ),
        migrations.RemoveField(
            model_name='estante',
            name='serpentina',
        ),
        migrations.AlterField(
            model_name='caja',
            name='cuerpo',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='cajas', to='acervo.cuerpo'),
        ),
        migrations.CreateModel(
            name='PuntoAcceso',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tipo', models.CharField(choices=[('persona', 'Persona'), ('lugar', 'Lugar'), ('tema', 'Tema')], max_length=10)),
                ('texto', models.CharField(max_length=500, verbose_name='línea tal como quedó en la unidad')),
                ('nombre', models.CharField(help_text='Nombre de la persona, ruta del lugar o tema.', max_length=500)),
                ('rol', models.CharField(blank=True, help_text='Rol o cargo tal como lo escribió el descriptor.', max_length=160)),
                ('clave', models.CharField(db_index=True, help_text='Nombre normalizado (sin tildes ni mayúsculas).', max_length=500)),
                ('orden', models.PositiveSmallIntegerField(default=0)),
                ('unidad', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='puntos', to='acervo.unidaddescripcion')),
            ],
            options={
                'verbose_name': 'punto de acceso',
                'verbose_name_plural': 'puntos de acceso',
                'ordering': ['tipo', 'clave', 'unidad_id'],
                'indexes': [models.Index(fields=['tipo', 'clave'], name='acervo_punt_tipo_1211b2_idx')],
            },
        ),
    ]
