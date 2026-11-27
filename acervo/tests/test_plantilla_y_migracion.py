"""Plantilla única (P33) para Juzgado y Tesorería, y migración que conserva los datos de la v1.1."""
import io
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase

from acervo.models import Caja, Nivel, UnidadDescripcion
from acervo.services import plantilla
from acervo.services.importador import importar_matriz
from acervo.tests.test_sistema import crear_matriz_minima


def llenar_plantilla(ruta: Path, subseccion: str, filas: list[dict]):
    from openpyxl import load_workbook

    wb = load_workbook(io.BytesIO(plantilla.generar()))
    ws = wb["UNIDAD DOCUMENTAL"]
    ws["C4"] = f"SUBSECCIÓN: {subseccion}"
    columnas = {ws.cell(row=9, column=c).value: c for c in range(2, ws.max_column + 1)}
    ws.delete_rows(11)  # la fila de ejemplo
    for r, datos in enumerate(filas, start=11):
        for nombre, valor in datos.items():
            ws.cell(row=r, column=columnas[nombre], value=valor)
    wb.save(ruta)


class PlantillaJuzgadoTests(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_plantilla_generada_se_lee(self):
        from openpyxl import load_workbook

        wb = load_workbook(io.BytesIO(plantilla.generar()))
        self.assertEqual(wb.sheetnames, ["UNIDAD DOCUMENTAL", "INSTRUCCIONES"])
        self.assertEqual(wb["UNIDAD DOCUMENTAL"]["B9"].value, "CÓDIGO ANTERIOR")

    def test_juzgado_va_a_judicial_con_sus_cajas(self):
        alcaldia = self.tmp / "matriz_fondo_alcaldia.xlsx"
        crear_matriz_minima(alcaldia)
        importar_matriz(alcaldia)
        ruta = self.tmp / "matriz_juzgado.xlsx"
        base = {"NIVEL DE DESCRIPCIÓN": "Unidad documental simple", "SOPORTE": "Papel",
                "NOMBRE DEL PRODUCTOR": "Juzgado Municipal de El Carmen de Viboral", "DEPÓSITO": 3, "ESTANTE": 2,
                "CUERPO": 3, "ENTREPAÑO": 1, "CAJA": 1}
        llenar_plantilla(ruta, "JUDICIAL", [
            {**base, "TÍTULO": "Juicio ejecutivo de Gómez contra Restrepo", "FECHA INICIAL": "[1932]",
             "FECHA DEDUCIDA": "S", "NOTA DEL ARCHIVERO": "Fecha deducida por el papel sellado",
             "FOLIO INICIAL": "1", "FOLIO FINAL": "4V", "N.º DE DOCUMENTO": "Doc.01", "POSICIÓN": 1,
             "PERSONAS": "Gómez Arango, Pedro (Demandante)\nRestrepo, Luis (Demandado)",
             "LUGARES": "El Carmen de Viboral/ La Madera"},
            {**base, "TÍTULO": "Sumario por lesiones a un menor", "FECHA INICIAL": "1940-05-02",
             "FOLIO INICIAL": "5", "FOLIO FINAL": "9", "N.º DE DOCUMENTO": "Doc.02", "POSICIÓN": 1,
             "DATOS SENSIBLES": "S", "MOTIVO DE LOS DATOS SENSIBLES": "Menor de edad"},
        ])
        inf = importar_matriz(ruta, subseccion_clave="juzgado")
        self.assertEqual((inf.creados, inf.subseccion), (2, "Judicial"))
        juicio = UnidadDescripcion.objects.get(titulo__startswith="Juicio ejecutivo")
        self.assertEqual(juicio.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-JUD-C0001-0000-001")
        self.assertEqual(juicio.obtener_subseccion().sigla, "JUD")
        self.assertEqual(juicio.fechas, "[1932]")
        self.assertEqual(juicio.folios_texto, "f. 1R a 4V")
        self.assertEqual(juicio.caja.signatura, "ES2-CU3-EN1")
        self.assertIn("Gómez Arango, Pedro (Demandante)", juicio.nombres)
        sumario = UnidadDescripcion.objects.get(titulo__startswith="Sumario por lesiones")
        self.assertEqual(sumario.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-JUD-C0001-0000-002")
        self.assertTrue(sumario.datos_sensibles)
        # «Caja 1» de Judicial y de Misceláneo son cajas distintas, con códigos distintos.
        cajas_1 = Caja.objects.filter(numero=1)
        self.assertEqual(sorted(c.sigla for c in cajas_1), ["JUD", "MIS"])
        # Cargar Judicial no toca Misceláneo.
        self.assertEqual(UnidadDescripcion.objects.filter(nivel=Nivel.UNIDAD, codigo_referencia__contains="-MIS-").count(), 4)
        # Recargar Judicial reemplaza solo Judicial.
        importar_matriz(ruta, subseccion_clave="jud")
        self.assertEqual(UnidadDescripcion.objects.filter(nivel=Nivel.UNIDAD).count(), 6)


class MigracionV2Tests(TransactionTestCase):
    """La migración 0003 conserva cajas, ubicación y LED de la versión 1.1 (CLAUDE.md, regla de migraciones)."""

    def tearDown(self):
        # Deja la base en la última migración para las pruebas que siguen.
        ejecutor = MigrationExecutor(connection)
        ejecutor.loader.build_graph()
        ejecutor.migrate(ejecutor.loader.graph.leaf_nodes())

    def test_estantes_v11_pasan_a_cuerpos_sin_mover_nada(self):
        ejecutor = MigrationExecutor(connection)
        ejecutor.migrate([("acervo", "0002_animacion_en_pantalla")])
        apps = ejecutor.loader.project_state([("acervo", "0002_animacion_en_pantalla")]).apps
        Deposito = apps.get_model("acervo", "Deposito")
        Estante = apps.get_model("acervo", "Estante")
        Caja = apps.get_model("acervo", "Caja")
        Unidad = apps.get_model("acervo", "UnidadDescripcion")
        dep = Deposito.objects.create(codigo="3", nombre="Depósito 3")
        est = Estante.objects.create(deposito=dep, numero=3, cara="A", entrepanos=5, cajas_por_entrepano=4,
                                     led_inicio=120, leds_por_caja=3)
        caja = Caja.objects.create(estante=est, entrepano=3, posicion=1, numero=29)
        Unidad.objects.create(nivel="fondo", titulo="Fondo", codigo_referencia="CO170-AN-AHCV-ALCALDIA-C0001-0001")

        ejecutor = MigrationExecutor(connection)
        ejecutor.loader.build_graph()
        ejecutor.migrate([("acervo", "0004_grupo_descriptor")])
        apps = ejecutor.loader.project_state([("acervo", "0004_grupo_descriptor")]).apps
        Caja = apps.get_model("acervo", "Caja")
        Cuerpo = apps.get_model("acervo", "Cuerpo")
        Unidad = apps.get_model("acervo", "UnidadDescripcion")
        c = Caja.objects.get(pk=caja.pk)
        cu = Cuerpo.objects.get(pk=c.cuerpo_id)
        self.assertEqual((cu.numero, cu.led_inicio, cu.leds_por_caja, c.entrepano, c.posicion), (1, 120, 3, 3, 1))
        self.assertEqual(Unidad.objects.get().codigo_anterior, "CO170-AN-AHCV-ALCALDIA-C0001-0001")
        apps.get_model("auth", "Group").objects.get(name="Descriptor")
