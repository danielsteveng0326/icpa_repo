"""Matriz del equipo del 2026-11-23: UBICACIÓN, CARPETA, FONDO por fila y personas y temas separados por «/»."""
import datetime as dt
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.test import TestCase

from acervo.models import Caja, Nivel, PuntoAcceso, UnidadDescripcion
from acervo.services.importador import importar_matriz
from acervo.services.reglas_datos import entradas_tema, parsear_personas

ENCABEZADOS = ["UBICACIÓN", "CÓDIGO DE REFERENCIA", "CARPETA", "CENTRO COSTOS", "FONDO", "TÍTULO", "FECHA", "",
               "NIVEL DE DESCRIPCIÓN", "SOPORTE", "VOLUMEN", "LEGAJO", "FOLIOS", "NOMBRE DEL PRODUCTOR",
               "FORMA DE INGRESO", "ALCALCE Y CONTENIDO", "LUGARES", "NOMBRES / CARGOS", "TEMAS",
               "CARACTERÍSTCAS FÍSICAS Y REQUISITOS TÉCNICOS", "ORGANIZACIÓN", "NOTA DEL ARCHIVISTA",
               "REGLAS Y NORMAS", "FECHA DE DESCRIPCIÓN"]


def crear_matriz_equipo(ruta: Path):
    """Misma forma que la matriz del equipo: encabezados en la fila 9, fila 11 de instrucciones, datos desde la 12."""
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "UNIDAD DOCUMENTAL"
    ws["F4"] = "FONDO ALCALDÍA"
    for i, v in enumerate(ENCABEZADOS, start=1):
        ws.cell(row=9, column=i, value=v or None)
    ws["G10"], ws["H10"] = "FECHA INICIAL", "FECHA FINAL"
    ws["A11"] = "ESTANTE (ES) - CUERPO (CU) - ENTREPAÑO (EN)\nES1-CU1-EN1"
    ws["R11"] = "Los nombres y cargos deben seguir este formato: Apellidos, Nombre (Cargo)"
    filas = [
        # UBICACIÓN, código, carpeta, CCD, fondo, título, fecha, legajo, folios, personas, temas
        ("ES1-CU1-EN1", "CO170-AN-AHCV-ALCALDIA-C0001-0001", 1, None, None, "Querella de policía sobre camino",
         dt.datetime(1910, 2, 3), 1, "1-2", "Londoño, Antonio (Ofendido)/ Osorio, Nemesio (Sindicado)", "Riña/ Heridas"),
        (None, "CO 170 ANT, CHM, DEPÓSITO 3, ESTANTE 2, CARA A, ENTREPAÑO 6, CAJA 21, LEGAJO 3", None, None, None,
         "Decreto municipal", dt.datetime(1950, 5, 1), 3, "1", "Pérez, Juan/ Ofendido", "Decreto"),
        ("ES1-CU3-EN2", "CO170-AN-AHCV-JUZGADO-C0001-0001", None, None, "Juzgado", "Sumario por heridas",
         dt.datetime(1949, 9, 21), 1, "1R-13V", "Ramírez, Víctor (Sindicado / Ofendido)", "Riña/ Arma blanca"),
        (None, "CO170-AN-AHCV-JUZGADO-C0002-0050", None, None, "Juzgado", "Sumario por lesiones",
         dt.datetime(1950, 1, 2), 50, "1R-5V", "Gómez, Luis (Sindicado)", "Lesiones"),
    ]
    for r, (ub, cod, carp, ccd, fondo, tit, fecha, leg, fol, nombres, temas) in enumerate(filas, start=12):
        for col, v in ((1, ub), (2, cod), (3, carp), (4, ccd), (5, fondo), (6, tit), (7, fecha), (9, "Unidad documental"),
                       (10, "Papel"), (11, 2), (12, leg), (13, fol), (14, "Municipio de El Carmen de Viboral, Alcaldía Municipal"),
                       (16, tit + ", contenido"), (17, "El Carmen de Viboral"), (18, nombres), (19, temas),
                       (21, "Cronológica"), (24, dt.datetime(2026, 11, 20))):
            ws.cell(row=r, column=col, value=v)
    wb.save(ruta)


class MatrizEquipoTests(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        self.ruta = self.tmp / "2026-11-23_Cuadro_de_Clasificación_Documental_Fondo_Alcaldía.xlsx"
        crear_matriz_equipo(self.ruta)
        self.inf = importar_matriz(self.ruta)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def unidad(self, titulo):
        return UnidadDescripcion.objects.select_related("caja__cuerpo__estante", "caja__subseccion").get(
            nivel=Nivel.UNIDAD, titulo__startswith=titulo)

    def test_cada_fila_va_a_su_subseccion(self):
        self.assertEqual(self.inf.creados, 4, "la fila 11 de instrucciones no se importa")
        self.assertEqual(self.inf.subseccion, "Misceláneo y Judicial")
        q, s = self.unidad("Querella"), self.unidad("Sumario por heridas")
        self.assertEqual(q.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-001")
        self.assertEqual(s.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-JUD-C0001-0001-001")
        self.assertEqual(s.codigo_anterior, "CO170-AN-AHCV-JUZGADO-C0001-0001")
        self.assertNotEqual(q.caja_id, s.caja_id, "la caja 1 de Misceláneo y la del Juzgado son distintas")
        self.assertEqual(s.obtener_subseccion().sigla, "JUD")

    def test_ubicacion_del_equipo_y_texto_viejo_en_el_mismo_estante(self):
        self.assertEqual(self.unidad("Querella").caja.signatura, "ES1-CU1-EN1")
        self.assertEqual(self.unidad("Decreto").caja.signatura, "ES1-CU2-EN1", "ESTANTE 2, entrepaño 6 → ES1-CU2-EN1")
        sumario = self.unidad("Sumario por heridas")
        self.assertEqual((sumario.caja.signatura, sumario.caja.posicion), ("ES1-CU3-EN2", 1))
        self.assertEqual(sumario.caja.ubicacion_matriz["fuente"], "ubicacion")

    def test_caja_sin_ubicacion_va_junto_a_otra_de_su_subseccion(self):
        u = self.unidad("Sumario por lesiones")
        self.assertEqual((u.caja.numero, u.caja.signatura, u.caja.posicion), (2, "ES1-CU3-EN2", 2))
        self.assertTrue(any(a["tipo"] == "ubicacion_provisional" for a in u.alertas_calidad))
        self.assertTrue(any(h["titulo"].startswith("Cajas sin UBICACIÓN") for h in self.inf.hallazgos))

    def test_carpeta_no_reemplaza_al_legajo(self):
        q = self.unidad("Querella")
        self.assertEqual((q.legajo, q.carpeta), ("1", "1"))
        d = self.unidad("Decreto")
        self.assertEqual((d.legajo, d.carpeta), ("3", ""))
        self.assertEqual(self.unidad("Sumario por lesiones").legajo, "50")

    def test_personas_y_temas_separados_por_barra(self):
        q = self.unidad("Querella")
        self.assertEqual(q.nombres, "Londoño, Antonio (Ofendido)\nOsorio, Nemesio (Sindicado)")
        self.assertEqual(self.unidad("Decreto").nombres, "Pérez, Juan (Ofendido)", "el rol suelto se une a la persona")
        self.assertEqual(self.unidad("Sumario por heridas").nombres, "Ramírez, Víctor (Sindicado / Ofendido)")
        self.assertEqual(q.temas, "Riña/ Heridas", "el texto del tema se guarda como se escribió (P28)")
        temas = set(PuntoAcceso.objects.filter(unidad=q, tipo="tema").values_list("texto", flat=True))
        self.assertEqual(temas, {"Riña", "Heridas"})
        self.assertEqual(q.valores_originales["nombres"], "Londoño, Antonio (Ofendido)/ Osorio, Nemesio (Sindicado)")

    def test_reglas_sueltas(self):
        self.assertEqual([p["texto"] for p in parsear_personas("Gómez, Ana (Testigo / Ofendida)/ Ruiz, Eva")],
                         ["Gómez, Ana (Testigo / Ofendida)", "Ruiz, Eva"])
        self.assertEqual(entradas_tema("Riña/ Heridas, Arma blanca"), ["Riña", "Heridas", "Arma blanca"])

    def test_reimportar_no_mueve_una_caja_verificada(self):
        from acervo.services import verificacion as sitio

        caja = self.unidad("Querella").caja
        destino = caja.cuerpo.estante.cuerpos.get(numero=4)
        lugares = {(destino.pk, e, p): None for e in range(1, 6) for p in range(1, 5)}
        lugares[(destino.pk, 5, 4)] = caja.pk
        sitio.guardar(lugares, set(), usuario="prueba")
        importar_matriz(self.ruta)
        caja = Caja.objects.get(pk=caja.pk)
        self.assertEqual(caja.signatura, "ES1-CU4-EN5")
        self.assertEqual(self.unidad("Querella").caja_id, caja.pk)
