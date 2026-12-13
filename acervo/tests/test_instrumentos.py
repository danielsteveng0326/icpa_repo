"""Instrumentos (CCD, FUID, BANTER, TCA), listas editables y rótulos de caja (Bloque B)."""
import io
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from openpyxl import load_workbook

from acervo.forms import UnidadForm
from acervo.models import Caja, Configuracion, EventoAuditoria, Nivel, Termino, UnidadDescripcion
from acervo.services import banter, exportador, rotulos
from acervo.services.importador import importar_matriz
from acervo.tests.test_sistema import crear_matriz_minima


def textos(datos: bytes, hoja=None) -> list:
    wb = load_workbook(io.BytesIO(datos))
    ws = wb[hoja] if hoja else wb.active
    return [c.value for fila in ws.iter_rows() for c in fila if c.value is not None]


class BaseInstrumentos(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        ruta = self.tmp / "matriz_fondo_alcaldia.xlsx"
        crear_matriz_minima(ruta)
        importar_matriz(ruta)
        self.admin = get_user_model().objects.create_superuser("administrador", "", "Clave-de-prueba-2026")
        self.mis = UnidadDescripcion.objects.get(nivel=Nivel.SUBSECCION, sigla="MIS")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class InstrumentosTests(BaseInstrumentos):
    def test_ccd_con_encabezado_y_firmas(self):
        valores = textos(exportador.ccd_xlsx(None))
        self.assertIn("REPOSITORIO", valores)
        self.assertTrue(any("provisionales" in str(v) for v in valores))
        self.assertIn("Aprobó:", valores)

    def test_fuid_por_subseccion(self):
        valores = textos(exportador.fuid_xlsx(None, subseccion=self.mis))
        self.assertIn("Misceláneo (subsección provisional)", valores)
        self.assertEqual(len([v for v in valores if str(v).startswith("CO170-AN-AHCV-ALCALDIA-MIS-")]), 4)
        judicial = UnidadDescripcion.objects.get(nivel=Nivel.SUBSECCION, sigla="JUD")
        self.assertFalse([v for v in textos(exportador.fuid_xlsx(None, subseccion=judicial))
                          if str(v).startswith("CO170-")])

    def test_tca_por_serie_y_hoja_de_sensibles(self):
        u = UnidadDescripcion.objects.get(nivel="unidad", titulo__startswith="Sumario")
        u.datos_sensibles, u.motivo_sensible = True, "Menor de edad"
        u.save()
        datos = exportador.tca_xlsx(None)
        valores = textos(datos)
        self.assertIn("TABLA DE CONTROL DE ACCESO", valores)
        self.assertTrue(any("1 unidad(es) en versión pública" in str(v) for v in valores))
        self.assertIn("Menor de edad", textos(datos, "Unidades en versión pública"))

    def test_banter_propone_en_borrador_y_se_valida(self):
        for i in range(3):
            UnidadDescripcion.objects.create(padre=UnidadDescripcion.objects.get(nivel="subserie", titulo="DECRETOS"),
                                             nivel=Nivel.UNIDAD, titulo=f"Decreto # {i} de la Alcaldía")
        creados = banter.proponer(usuario="prueba")
        self.assertGreaterEqual(creados.get("serie", 0), 3)
        decreto = Termino.objects.get(tipo="tipologia", normalizado="decreto")
        self.assertFalse(decreto.validado, "lo que propone el sistema queda en borrador")
        self.assertEqual(banter.proponer(), {}, "no repite términos")
        self.client.force_login(self.admin)
        r = self.client.post(reverse("acervo:banter_validar", args=[decreto.pk]))
        self.assertRedirects(r, reverse("acervo:termino_editar", args=[decreto.pk]), fetch_redirect_response=False)
        decreto.definicion = "Acto administrativo del alcalde."
        decreto.save()
        self.client.post(reverse("acervo:banter_validar", args=[decreto.pk]))
        decreto.refresh_from_db()
        self.assertTrue(decreto.validado)
        self.assertTrue(EventoAuditoria.objects.filter(accion="banter", descripcion__contains="Decreto").exists())
        self.assertIn("Validado", textos(banter.xlsx(), "Otros términos"))
        self.assertContains(self.client.get(reverse("acervo:banter")), "DECRETOS")

    def test_tipo_documental_desde_el_titulo(self):
        self.assertEqual(banter.tipo_documental("Querella de policía, sobre camino"), "Querella de policía")
        self.assertEqual(banter.tipo_documental("Sumario por el delito de abigeato"), "Sumario")
        self.assertEqual(banter.tipo_documental("Decreto # 07 de la Alcaldía Municipal"), "Decreto")
        self.assertEqual(banter.tipo_documental("Contrato de arrendamiento de terreno municipal"), "")

    def test_exportes_desde_la_pagina(self):
        self.client.force_login(self.admin)
        for formato in ("tca", "banter", "ead"):
            self.assertEqual(self.client.get(reverse("acervo:exportar_formato", args=[formato])).status_code, 200, formato)
        r = self.client.get(reverse("acervo:exportar_formato", args=["fuid"]), {"subseccion": self.mis.pk})
        self.assertIn("_mis_", r["Content-Disposition"])


class ListasTests(BaseInstrumentos):
    def test_soporte_ampliable_y_desactivar_no_borra_p21(self):
        self.assertIn("VHS", [v for v, _ in UnidadForm().fields["soporte"].choices])
        self.client.force_login(self.admin)
        r = self.client.post(reverse("acervo:termino_nuevo") + "?tipo=soporte",
                             {"tipo": "soporte", "termino": "Casete de audio", "fuente": "Equipo", "activo": "on", "orden": 9})
        self.assertRedirects(r, reverse("acervo:listas"), fetch_redirect_response=False)
        self.assertIn("Casete de audio", [v for v, _ in UnidadForm().fields["soporte"].choices])
        papel = Termino.objects.get(tipo="soporte", termino="Papel")
        self.client.post(reverse("acervo:lista_activar", args=[papel.pk]))
        papel.refresh_from_db()
        self.assertFalse(papel.activo)
        vhs = UnidadDescripcion(nivel=Nivel.UNIDAD, titulo="Grabación", soporte="VHS")
        self.assertNotIn("Papel", [v for v, _ in UnidadForm(instance=vhs).fields["soporte"].choices])
        u = UnidadDescripcion.objects.filter(nivel="unidad").first()
        self.assertIn("Papel", [v for v, _ in UnidadForm(instance=u).fields["soporte"].choices],
                      "el valor guardado se conserva aunque se desactive")
        self.assertTrue(EventoAuditoria.objects.filter(accion="listas").exists())
        self.assertContains(self.client.get(reverse("acervo:listas")), "Casete de audio")

    def test_escritura_en_la_lista(self):
        self.assertIn("Manuscrita", [v for v, _ in UnidadForm().fields["tipo_escritura"].choices])


class RotulosTests(BaseInstrumentos):
    def test_rotulo_con_qr_de_la_caja(self):
        cfg = Configuracion.actual()
        cfg.direccion_red = "http://192.168.1.20:8000"
        cfg.save()
        self.client.force_login(self.admin)
        caja = Caja.objects.get(numero=1)
        r = self.client.get(reverse("acervo:rotulos"), {"caja": caja.pk})
        url = f"http://192.168.1.20:8000/caja/{caja.pk}/"
        self.assertContains(r, rotulos.qr_svg(url), html=False)
        self.assertContains(r, "CO170-AN-AHCV-ALCALDIA-MIS-C0001")
        self.assertContains(r, "ES1-CU1-EN1")
        self.assertContains(r, "Caja 1")
        self.assertContains(r, "QUERELLAS")
        self.assertNotContains(r, "no está fijada")
        self.assertTrue(EventoAuditoria.objects.filter(accion="rotulos").exists())

    def test_dos_rotulos_por_hoja_y_aviso_de_direccion(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("acervo:rotulos"), {"subseccion": self.mis.pk, "generar": "1"})
        self.assertContains(r, 'class="hoja-rotulos"', count=1)
        self.assertContains(r, 'class="rotulo"', count=2)
        self.assertContains(r, "no está fijada")
        datos = rotulos.datos_rotulo(Caja.objects.get(numero=5), "http://x")
        self.assertEqual((datos["fechas"], datos["legajos"], datos["unidades"]), ("1939", "2", 2))

    def test_el_publico_no_imprime_rotulos(self):
        self.assertEqual(self.client.get(reverse("acervo:rotulos")).status_code, 302)


class UtilidadesRotuloTests(SimpleTestCase):
    def test_rango_y_compactar(self):
        self.assertEqual(rotulos.rango("1-3, 7"), [1, 2, 3, 7])
        self.assertEqual(rotulos.compactar([1, 2, 3, 5, 7, 8]), "1–3, 5, 7–8")
