"""Código de referencia v2 (requisitos v2, 4.2; decisión 8.1; P12)."""
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from acervo.models import Caja, EventoAuditoria, UnidadDescripcion
from acervo.services import codigos
from acervo.services.importador import importar_matriz
from acervo.tests.test_sistema import crear_matriz_minima


class FormatoTests(SimpleTestCase):
    def test_formato(self):
        self.assertEqual(codigos.formar("CO170-AN-AHCV", "ALCALDIA", "MIS", 1, 1, 1),
                         "CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-001")
        self.assertEqual(codigos.formar("CO170-AN-AHCV", "ALCALDIA", "JUD", 3, 0, 12),
                         "CO170-AN-AHCV-ALCALDIA-JUD-C0003-0000-012")

    def test_consecutivo_por_folio_y_fila(self):
        filas = [
            {"caja": 1, "legajo": 1, "folio": 10, "fila": 13, "documento": None},
            {"caja": 1, "legajo": 1, "folio": 3, "fila": 14, "documento": None},
            {"caja": 1, "legajo": 1, "folio": 3, "fila": 12, "documento": None},
            {"caja": 1, "legajo": 2, "folio": 1, "fila": 15, "documento": None},
        ]
        codigos.asignar_consecutivos(filas)
        self.assertEqual([f["consecutivo"] for f in filas], [3, 2, 1, 1])

    def test_documento_del_juzgado(self):
        self.assertEqual(codigos.numero_documento("Doc.01"), 1)
        self.assertEqual(codigos.numero_documento(None, "Documento 12"), 12)
        self.assertIsNone(codigos.numero_documento("Legajo 3"))
        filas = [{"caja": 2, "legajo": 0, "folio": 1, "fila": 1, "documento": 5},
                 {"caja": 2, "legajo": 0, "folio": 2, "fila": 2, "documento": None}]
        codigos.asignar_consecutivos(filas)
        self.assertEqual([f["consecutivo"] for f in filas], [5, 1])

    def test_continua_sin_reemplazar(self):
        filas = [{"caja": 1, "legajo": 1, "folio": 1, "fila": 1, "documento": None}]
        codigos.asignar_consecutivos(filas, inicio={(1, 1): 17})
        self.assertEqual(filas[0]["consecutivo"], 18)


class RecodificacionTests(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        ruta = self.tmp / "matriz_fondo_alcaldia.xlsx"
        crear_matriz_minima(ruta)
        importar_matriz(ruta)
        self.admin = get_user_model().objects.create_superuser("administrador", "", "Clave-de-prueba-2026")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_cambio_de_legajo_cambia_el_codigo_p12(self):
        u = UnidadDescripcion.objects.get(nivel="unidad", titulo__startswith="Querella")
        pk, anterior = u.pk, u.codigo_referencia
        u.legajo = "7"
        u.save()
        self.assertTrue(codigos.recodificar(u, usuario="prueba"))
        u.refresh_from_db()
        self.assertEqual(u.pk, pk, "el identificador interno no cambia")
        self.assertEqual(u.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-MIS-C0001-0007-001")
        self.assertEqual(u.codigo_anterior, anterior)
        self.assertTrue(EventoAuditoria.objects.filter(accion="recodificacion").exists())
        self.assertFalse(codigos.recodificar(u), "sin cambios no se recodifica")

    def test_cambio_de_caja_desde_el_formulario(self):
        self.client.force_login(self.admin)
        u = UnidadDescripcion.objects.get(nivel="unidad", titulo__startswith="Querella")
        caja5 = Caja.objects.get(numero=5)
        datos = {f: getattr(u, f) or "" for f in ("titulo", "nivel", "lengua_escritura", "reglas_normas", "estado",
                                                  "nivel_acceso", "disposicion_final", "soporte", "legajo",
                                                  "fecha_inicial_iso", "fecha_final_iso")}
        datos.update(padre=u.padre_id, caja=caja5.pk, legajo="2", conservacion="")
        r = self.client.post(reverse("acervo:unidad_editar", args=[u.pk]), datos)
        self.assertEqual(r.status_code, 302)
        u.refresh_from_db()
        # En la caja 5, legajo 2, ya hay dos unidades (decreto y acta): esta toma el consecutivo 3.
        self.assertEqual(u.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-MIS-C0005-0002-003")
        self.assertEqual(u.codigo_anterior, "CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-001")

    def test_unidad_nueva_recibe_codigo(self):
        self.client.force_login(self.admin)
        serie = UnidadDescripcion.objects.get(nivel="subserie", titulo="DECRETOS")
        caja5 = Caja.objects.get(numero=5)
        r = self.client.post(reverse("acervo:unidad_nueva"), {
            "padre": serie.pk, "nivel": "unidad", "titulo": "Decreto nuevo", "caja": caja5.pk, "legajo": "2",
            "fecha_inicial_iso": "1940", "lengua_escritura": "Español", "reglas_normas": "ISAD(G)",
            "estado": "disponible", "nivel_acceso": "publico", "disposicion_final": "CT", "soporte": "Papel",
            "conservacion": "",
        })
        self.assertEqual(r.status_code, 302)
        u = UnidadDescripcion.objects.get(titulo="Decreto nuevo")
        self.assertEqual(u.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-MIS-C0005-0002-003")
        self.assertEqual((u.fecha_final_iso, u.fecha_final_copiada), ("1940", True))
        self.assertEqual(u.descrito_por, "administrador")
