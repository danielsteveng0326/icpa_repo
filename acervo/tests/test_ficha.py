"""Ficha nueva (F-01 a F-08), EAD y CSV."""
import base64
import shutil
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from acervo.models import Configuracion, Nivel, ObjetoDigital, UnidadDescripcion
from acervo.services import ead
from acervo.services.importador import importar_matriz
from acervo.tests.test_sistema import crear_matriz_minima

NS = {"e": "urn:isbn:1-931666-22-9"}
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


class FichaTests(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        self.media = override_settings(MEDIA_ROOT=str(self.tmp / "media"))
        self.media.enable()
        ruta = self.tmp / "matriz_fondo_alcaldia.xlsx"
        crear_matriz_minima(ruta)
        importar_matriz(ruta)
        self.admin = get_user_model().objects.create_superuser("administrador", "", "Clave-de-prueba-2026")
        self.u = UnidadDescripcion.objects.get(nivel="unidad", titulo__startswith="Querella")
        self.u.nombres = "Pérez Juan (Ofendido)"
        self.u.tipo_escritura = "Manuscrita"
        self.u.save()

    def tearDown(self):
        self.media.disable()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def ficha(self):
        return self.client.get(reverse("acervo:unidad", args=[self.u.pk]))

    def test_encabezado_y_acciones_f01_f02(self):
        r = self.ficha()
        self.assertContains(r, f'<a href="{reverse("acervo:explorar")}">AHCV</a>', html=False)
        self.assertContains(r, "Misceláneo")
        for accion in ("Imprimir", "Exportar EAD", "Exportar CSV", "Añadir a mi lista", "Copiar enlace permanente",
                       "Ver en la estantería"):
            self.assertContains(r, accion)
        self.assertContains(r, f'data-copiar="http://testserver/unidad/{self.u.pk}/"')
        cfg = Configuracion.actual()
        cfg.direccion_red = "http://192.168.1.20:8000/"
        cfg.save()
        self.assertContains(self.ficha(), f'data-copiar="http://192.168.1.20:8000/unidad/{self.u.pk}/"')

    def test_areas_soporte_indices_y_escritura_f03_a_f07(self):
        r = self.ficha()
        self.assertContains(r, "<h2>Acceso y uso</h2>", html=False)
        self.assertNotContains(r, "<h2>Puntos de acceso</h2>", html=False)
        self.assertContains(r, "1 unidad documental simple en papel, 1 folio (f. 3R)")
        self.assertContains(r, "Índices de descripción")
        self.assertContains(r, "?f_persona=perez juan")
        self.assertContains(r, "?f_lugar=vallejuelo")
        self.assertContains(r, "Español · Manuscrita")
        self.assertContains(r, "Pública")

    def test_ficha_sensible_para_el_publico_f06(self):
        self.u.datos_sensibles, self.u.motivo_sensible = True, "Menor de edad"
        self.u.save()
        r = self.ficha()
        self.assertContains(r, "Contiene datos sensibles: consulta en sala")
        self.assertNotContains(r, "Pérez Juan")
        self.client.force_login(self.admin)
        self.assertContains(self.ficha(), "Pérez Juan")

    def test_objetos_digitales_f08(self):
        img = ObjetoDigital.objects.create(unidad=self.u, archivo=SimpleUploadedFile("hoja.png", PNG), descripcion="Folio 3")
        pdf = ObjetoDigital.objects.create(unidad=self.u, archivo=SimpleUploadedFile("exp.pdf", b"%PDF-1.4\n%%EOF"))
        r = self.ficha()
        self.assertContains(r, f'src="{reverse("acervo:objeto", args=[img.pk])}"')
        self.assertContains(r, reverse("acervo:objeto_visor", args=[pdf.pk]))
        r = self.client.get(reverse("acervo:objeto_visor", args=[img.pk]))
        self.assertContains(r, "Siguiente")
        self.assertContains(self.client.get(reverse("acervo:objeto_visor", args=[pdf.pk])), "<iframe")
        self.assertEqual(self.client.get(reverse("acervo:objeto", args=[pdf.pk]))["X-Frame-Options"], "SAMEORIGIN")

    def test_ead_bien_formado(self):
        r = self.client.get(reverse("acervo:unidad_ead", args=[self.u.pk]))
        raiz = ET.fromstring(r.content)
        self.assertEqual(raiz.find("e:archdesc", NS).get("level"), "item")
        self.assertEqual(raiz.find(".//e:unitid", NS).text, self.u.codigo_referencia)
        self.assertEqual(raiz.find(".//e:unitdate", NS).get("normal"), "1910-02-03")
        self.assertIn("ES1-CU1-EN1", raiz.find(".//e:physloc", NS).text)
        self.assertEqual(raiz.find(".//e:persname", NS).text, "Pérez Juan")
        # El fondo completo lleva sus componentes anidados.
        fondo = UnidadDescripcion.objects.get(nivel=Nivel.FONDO)
        arbol = ET.fromstring(ead.generar(fondo, publico=False))
        self.assertEqual(arbol.find("e:archdesc", NS).get("level"), "fonds")
        self.assertEqual(len(arbol.findall(".//e:c[@level='item']", NS)), 4)
        self.assertTrue(arbol.findall(".//e:c[@otherlevel='subsección']", NS))

    def test_ead_y_csv_publicos_sin_nombres_de_unidades_sensibles(self):
        self.u.datos_sensibles, self.u.motivo_sensible = True, "Salud"
        self.u.save()
        raiz = ET.fromstring(self.client.get(reverse("acervo:unidad_ead", args=[self.u.pk])).content)
        self.assertIsNone(raiz.find(".//e:persname", NS))
        self.assertIsNone(raiz.find(".//e:scopecontent", NS))
        self.assertIn("datos sensibles", raiz.find(".//e:accessrestrict/e:p", NS).text)
        csv = self.client.get(reverse("acervo:unidad_csv", args=[self.u.pk])).content.decode("utf-8-sig")
        self.assertIn(self.u.codigo_referencia, csv)
        self.assertNotIn("Pérez", csv)
        self.client.force_login(self.admin)
        csv = self.client.get(reverse("acervo:unidad_csv", args=[self.u.pk])).content.decode("utf-8-sig")
        self.assertIn("Pérez Juan", csv)

    def test_restringida_no_se_exporta_al_publico(self):
        self.u.nivel_acceso = "reservada"
        self.u.save()
        self.assertEqual(self.client.get(reverse("acervo:unidad_ead", args=[self.u.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("acervo:unidad_csv", args=[self.u.pk])).status_code, 404)
