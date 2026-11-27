"""La estantería pasa a vivir en la base: la verificación en sitio se hace desde el sistema.

Antes, las correcciones de la verificación en sitio se escribían en datos/plano_deposito.json.
Ahora cada estante guarda cómo lo nombran los códigos viejos de la matriz y dónde está su
cuerpo 1, y cada caja guarda si su ubicación ya se verificó en sitio. También se agrega la
carpeta de la matriz del equipo. No se cambia ni se borra ningún dato existente:

* cada estante conserva su número y recibe ese mismo número como «número en la matriz»;
* las excepciones que hubiera en el plano JSON quedan como cajas verificadas;
* las cajas que estaban en un entrepaño de paso quedan «sin ubicar».
"""
import json
from pathlib import Path

from django.conf import settings
from django.db import migrations, models

TEMPORAL = 1000


def _plano() -> dict:
    ruta = Path(settings.BASE_DIR) / "datos" / "plano_deposito.json"
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def pasar_a_la_base(apps, schema_editor):
    Estante = apps.get_model("acervo", "Estante")
    Caja = apps.get_model("acervo", "Caja")
    plano = _plano()
    inicial = {}
    for dep in plano.get("depositos", []):
        for e in dep.get("estantes", []):
            inicial[(str(dep.get("codigo")), int(e.get("numero_matriz") or e["numero"]))] = int(
                e.get("cuerpo_inicial_matriz", 1))
    for est in Estante.objects.select_related("deposito"):
        est.numero_matriz = est.numero
        est.cuerpo_inicial_matriz = inicial.get((est.deposito.codigo, est.numero), 1)
        est.save(update_fields=["numero_matriz", "cuerpo_inicial_matriz"])
    for exc in plano.get("excepciones", []):
        for c in Caja.objects.filter(numero=int(exc.get("caja", -1)),
                                     subseccion__sigla__iexact=str(exc.get("subseccion", ""))):
            c.ubicacion_estado = "verificada"
            c.verificada_por = "plano_deposito.json (excepción anterior)"
            c.save(update_fields=["ubicacion_estado", "verificada_por"])
    Caja.objects.filter(entrepano__gte=TEMPORAL).update(ubicacion_estado="sin_ubicar")


class Migration(migrations.Migration):

    dependencies = [
        ('acervo', '0006_completar_datos_previos'),
    ]

    operations = [
        migrations.AddField(
            model_name='caja',
            name='ubicacion_estado',
            field=models.CharField(choices=[('matriz', 'Según la matriz, por verificar'), ('verificada', 'Verificada en sitio'), ('sin_ubicar', 'Sin ubicar')], default='matriz', help_text='Una caja verificada en sitio no se mueve al volver a importar la matriz.', max_length=12, verbose_name='estado de la ubicación'),
        ),
        migrations.AddField(
            model_name='caja',
            name='verificada_el',
            field=models.DateField(blank=True, null=True, verbose_name='verificada el'),
        ),
        migrations.AddField(
            model_name='caja',
            name='verificada_por',
            field=models.CharField(blank=True, max_length=150, verbose_name='verificada por'),
        ),
        migrations.AddField(
            model_name='configuracion',
            name='dibujar_sin_registro',
            field=models.BooleanField(default=True, help_text='Como en la foto del depósito: un lugar sin caja en el sistema se dibuja como caja sin número.', verbose_name='dibujar las posiciones sin caja registrada'),
        ),
        migrations.AddField(
            model_name='estante',
            name='cuerpo_inicial_matriz',
            field=models.PositiveSmallIntegerField(default=1, help_text='La matriz cuenta los entrepaños seguidos a partir de este cuerpo (1 a 5 = primer cuerpo, 6 a 10 = el siguiente).', verbose_name='cuerpo donde empieza la matriz'),
        ),
        migrations.AddField(
            model_name='estante',
            name='numero_matriz',
            field=models.PositiveSmallIntegerField(blank=True, help_text='Cómo lo nombra el texto «DEPÓSITO 3, ESTANTE 2…» de la matriz. Es el mismo estante.', null=True, verbose_name='número en los códigos viejos de la matriz'),
        ),
        migrations.AddField(
            model_name='estante',
            name='sentido',
            field=models.CharField(choices=[('izq_der', 'El cuerpo 1 está a la izquierda'), ('der_izq', 'El cuerpo 1 está a la derecha')], default='izq_der', help_text='Para dibujar la vista de sala como se ve en el depósito. No cambia las signaturas.', max_length=8, verbose_name='posición del cuerpo 1'),
        ),
        migrations.AddField(
            model_name='unidaddescripcion',
            name='carpeta',
            field=models.CharField(blank=True, help_text='Carpeta dentro de la caja, tal como la registra la matriz del equipo (columna CARPETA).', max_length=40, verbose_name='carpeta'),
        ),
        migrations.AlterField(
            model_name='estante',
            name='numero',
            field=models.PositiveSmallIntegerField(help_text='Número del estante en la signatura (ES).'),
        ),
        migrations.AlterField(
            model_name='unidaddescripcion',
            name='legajo',
            field=models.CharField(blank=True, max_length=40, verbose_name='legajo'),
        ),
        migrations.RunPython(pasar_a_la_base, migrations.RunPython.noop),
    ]
