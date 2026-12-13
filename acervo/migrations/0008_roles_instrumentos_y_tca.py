"""Roles, instrumentos archivísticos y TCA del equipo (2026-12-13).

* Crea el grupo «Administrador» (el archivista): administra el archivo y los usuarios,
  sin la configuración técnica, que queda para el desarrollador (superusuario).
* Instrumentos archivísticos con versiones (INS.03 BANTER, INS.05 TCA…), que no se borran.
* El BANTER queda en árbol (serie › subserie › unidad) con el acceso de la TCA.
* Cada unidad guarda su unidad documental (tipo) del BANTER y el origen de su marca de
  datos sensibles. Las marcas que ya existían quedan como puestas por el archivista.
No cambia ni borra ningún dato existente.
"""
import django.core.validators
import django.db.models.deletion
from django.db import migrations, models

GRUPO_ADMINISTRADOR = "Administrador"


def preparar(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Group.objects.get_or_create(name=GRUPO_ADMINISTRADOR)
    Unidad = apps.get_model("acervo", "UnidadDescripcion")
    Unidad.objects.filter(datos_sensibles=True, origen_sensible="").update(origen_sensible="archivista")


class Migration(migrations.Migration):

    dependencies = [
        ('acervo', '0007_estanteria_en_la_base'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.AddField(
            model_name='termino',
            name='acceso',
            field=models.CharField(blank=True, choices=[('publico', 'Pública'), ('clasificada', 'Clasificada (Ley 1712, art. 18)'), ('reservada', 'Reservada (Ley 1712, art. 19)')], default='', help_text='Clasificación de la Tabla de Control de Acceso del equipo (INS.05).', max_length=12, verbose_name='acceso según la TCA'),
        ),
        migrations.AddField(
            model_name='termino',
            name='padre',
            field=models.ForeignKey(blank=True, help_text='Serie › subserie › unidad documental, como en el BANTER del equipo (INS.03).', null=True, on_delete=django.db.models.deletion.PROTECT, related_name='hijos', to='acervo.termino'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='origen_sensible',
            field=models.CharField(blank=True, choices=[('', '—'), ('archivista', 'Marcada por el archivista'), ('tca', 'Subserie clasificada en la TCA'), ('excepcion', 'Excepción del archivista a la TCA')], default='', help_text='Quién puso o quitó la marca: el archivista o la TCA. Una excepción del archivista no la cambia la TCA.', max_length=12, verbose_name='origen de la marca'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='tipo_documental',
            field=models.CharField(blank=True, help_text='Tercera columna del BANTER del equipo (INS.03), p. ej. «BOLETAS DE CAPTURA». La propone el sistema.', max_length=120, verbose_name='unidad documental (tipo)'),
        ),
        migrations.AlterField(
            model_name='unidaddescripcion',
            name='datos_sensibles',
            field=models.BooleanField(default=False, help_text='La pone el archivista, o la TCA del equipo en las subseries clasificadas. El catálogo público la describe sin nombres de personas y la consulta completa es en sala (P29; INS.05).', verbose_name='contiene datos sensibles'),
        ),
        migrations.CreateModel(
            name='Instrumento',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('codigo', models.CharField(help_text='Ej.: INS.05', max_length=30, unique=True, verbose_name='código')),
                ('nombre', models.CharField(max_length=200)),
                ('tipo', models.CharField(choices=[('instructivo', 'Instructivo'), ('ccd', 'Cuadro de clasificación documental'), ('tca', 'Tabla de control de acceso'), ('banter', 'Banco terminológico'), ('inventario', 'Inventario documental (FUID)'), ('trd_tvd', 'Tabla de retención o de valoración documental'), ('plan', 'Plan (PINAR, PGD, SIC)'), ('politica', 'Política'), ('guia', 'Guía o manual'), ('formato', 'Formato'), ('acta', 'Acta'), ('otro', 'Otro')], default='instructivo', max_length=12)),
                ('objetivo', models.TextField(blank=True)),
                ('normativa', models.TextField(blank=True, help_text='Normas que lo sustentan, p. ej. Ley 1712 de 2014, art. 18 y 19; Acuerdo AGN 001 de 2024.', verbose_name='normas de referencia')),
                ('modulo', models.CharField(blank=True, choices=[('', 'Ninguno'), ('banter', 'BANTER'), ('tca', 'Tabla de control de acceso'), ('ccd', 'Cuadro de clasificación'), ('fuid', 'Inventario (FUID)'), ('rotulos', 'Rótulos de caja'), ('respaldos', 'Respaldos')], default='', help_text='Con BANTER o TCA, una versión nueva del documento puede actualizar el sistema.', max_length=12, verbose_name='módulo relacionado')),
                ('responsable', models.CharField(blank=True, max_length=150)),
                ('estado', models.CharField(choices=[('borrador', 'Borrador'), ('revision', 'En revisión'), ('vigente', 'Vigente'), ('derogado', 'Derogado')], default='borrador', max_length=10)),
                ('fecha_aprobacion', models.DateField(blank=True, null=True, verbose_name='fecha de aprobación')),
                ('proxima_revision', models.DateField(blank=True, null=True, verbose_name='próxima revisión')),
                ('publico', models.BooleanField(default=False, help_text='La consulta pública puede ver y descargar la versión vigente.', verbose_name='visible en la consulta pública')),
                ('activo', models.BooleanField(default=True, help_text='Los instrumentos no se borran: se archivan.')),
                ('creado', models.DateTimeField(auto_now_add=True)),
                ('modificado', models.DateTimeField(auto_now=True)),
                ('nodos', models.ManyToManyField(blank=True, help_text='Fondo, sección, subsección o serie a los que se aplica.', limit_choices_to={'nivel__in': ['fondo', 'seccion', 'subseccion', 'serie', 'subserie']}, related_name='instrumentos', to='acervo.unidaddescripcion', verbose_name='se aplica a')),
            ],
            options={
                'verbose_name': 'instrumento archivístico',
                'verbose_name_plural': 'instrumentos archivísticos',
                'ordering': ['codigo'],
            },
        ),
        migrations.AddField(
            model_name='termino',
            name='instrumento',
            field=models.ForeignKey(blank=True, help_text='Instructivo del que viene el término.', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='terminos', to='acervo.instrumento'),
        ),
        migrations.CreateModel(
            name='VersionInstrumento',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('numero', models.CharField(max_length=20, verbose_name='versión')),
                ('archivo', models.FileField(upload_to='instrumentos/', validators=[django.core.validators.FileExtensionValidator(['docx', 'pdf', 'xlsx', 'doc', 'xls', 'odt', 'ods'])])),
                ('nombre_original', models.CharField(blank=True, max_length=255)),
                ('sha256', models.CharField(blank=True, max_length=64)),
                ('fecha_documento', models.DateField(blank=True, null=True, verbose_name='fecha del documento')),
                ('cambios', models.TextField(blank=True, verbose_name='cambios frente a la versión anterior')),
                ('cargado_por', models.CharField(blank=True, max_length=150)),
                ('cargado_el', models.DateTimeField(auto_now_add=True)),
                ('vigente', models.BooleanField(default=True)),
                ('instrumento', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='versiones', to='acervo.instrumento')),
            ],
            options={
                'verbose_name': 'versión del instrumento',
                'ordering': ['instrumento', '-cargado_el'],
                'unique_together': {('instrumento', 'numero')},
            },
        ),
        migrations.RunPython(preparar, migrations.RunPython.noop),
    ]
