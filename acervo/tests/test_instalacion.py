"""Instalación desde la memoria USB: preparar_instalacion con el corte del equipo, diagnóstico y asistente."""
import io
import shutil
import tempfile
import zipfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from acervo.models import Instrumento, LoteImportacion, Nivel, Termino, UnidadDescripcion
from acervo.services import diagnostico, paquete


class PrepararInstalacionTests(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        self.parche = mock.patch("nucleo.rutas.INSTANCIA_DIR", self.tmp)
        self.parche.start()
        self.media = self.settings(MEDIA_ROOT=self.tmp / "media")
        self.media.enable()

    def tearDown(self):
        self.media.disable()
        self.parche.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_instalacion_nueva_con_el_corte_del_equipo(self):
        salida = io.StringIO()
        call_command("preparar_instalacion", stdout=salida)
        texto = salida.getvalue()
        unidades = UnidadDescripcion.objects.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE])
        self.assertEqual(unidades.count(), 2031)
        self.assertEqual(Instrumento.objects.count(), 2)
        self.assertEqual(Termino.objects.filter(instrumento__codigo="INS.03").count(), 82)
        # La TCA quedó aplicada: todas las querellas en versión pública.
        querellas = unidades.filter(padre__titulo="QUERELLAS")
        self.assertGreater(querellas.count(), 400)
        self.assertFalse(querellas.filter(datos_sensibles=False).exists())
        self.assertEqual(LoteImportacion.objects.get().informe["corte"]["fecha"], "2026-11-30")
        self.assertTrue((self.tmp / "fotografias").exists())
        self.assertEqual(len(list((self.tmp / "registros").glob("diagnostico_*.txt"))), 1)
        self.assertIn("Instalación preparada", texto)
        # El asistente ya no ofrece cargar el corte y crea la cuenta del desarrollador.
        r = self.client.get(reverse("acervo:instalacion"))
        self.assertContains(r, "<title>Instalación — Cántaro</title>")
        self.assertNotContains(r, "cargar_demo")
        r = self.client.post(reverse("acervo:instalacion"), {
            "institucion": "Instituto de Cultura de El Carmen de Viboral", "usuario": "desarrollador",
            "clave": "Clave-de-prueba-2026", "clave2": "Clave-de-prueba-2026"})
        self.assertRedirects(r, reverse("acervo:usuarios"))
        self.assertTrue(get_user_model().objects.get(username="desarrollador").is_superuser)
        # Una segunda ejecución (actualización) no vuelve a importar.
        salida = io.StringIO()
        call_command("preparar_instalacion", "--sin-diagnostico", stdout=salida)
        self.assertIn("no se volvió a importar", salida.getvalue())
        self.assertEqual(LoteImportacion.objects.count(), 1)


class DiagnosticoTests(SimpleTestCase):
    def test_diagnostico_del_equipo(self):
        d = diagnostico.generar(puerto=65530)
        for clave in ("sistema_operativo", "procesador", "memoria_gb", "disco_libre_gb", "python", "sqlite",
                      "navegadores", "observaciones"):
            self.assertIn(clave, d)
        self.assertEqual(d["estado_puerto"], "libre")
        texto = diagnostico.texto(d)
        self.assertTrue(texto.startswith("DIAGNÓSTICO DEL EQUIPO"))
        self.assertIn("OBSERVACIONES", texto)
        sin_navegador = diagnostico.observaciones({**d, "navegadores": [], "ucrt": False, "memoria_gb": 8})
        self.assertTrue(any("Firefox ESR 115" in o for o in sin_navegador))
        self.assertTrue(any("KB2999226" in o for o in sin_navegador))


class PaqueteUsbTests(SimpleTestCase):
    def test_instalador_y_navegador_en_el_paquete(self):
        tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        try:
            raiz = tmp / "proyecto"
            for rel, texto in {"manage.py": "x\n", "INSTALAR.bat": "@echo off\r\n", "datos/corte.json": "{}"}.items():
                p = raiz / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(texto, encoding="utf-8")
            firefox = tmp / "Firefox Setup 115.0esr.exe"
            firefox.write_bytes(b"MZ")
            m = paquete.empaquetar(tmp / "salida", raiz=raiz, navegador=firefox)
            with zipfile.ZipFile(m["ruta"]) as z:
                nombres = {n.split("/", 1)[1] for n in z.namelist()}
                leeme = z.read(next(n for n in z.namelist() if n.endswith("LEEME_INSTALACION.txt"))).decode("utf-8")
                sumas = z.read(next(n for n in z.namelist() if n.endswith("SHA256SUMS.txt"))).decode("utf-8")
            self.assertEqual(m["producto"], "Cántaro")
            self.assertTrue(Path(m["ruta"]).name.startswith("Cántaro_"))
            self.assertIn("«Cántaro»", leeme)
            self.assertIn("INSTALAR.bat", nombres)
            self.assertIn("instaladores/Firefox Setup 115.0esr.exe", nombres)
            self.assertNotIn("instaladores/", sumas, "el instalador del navegador no se copia al servidor")
            self.assertIn("INSTALAR.bat", leeme)
            self.assertIn("Firefox ESR", leeme)
            self.assertEqual(m["navegador_incluido"], "Firefox Setup 115.0esr.exe")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_scripts_de_windows_en_ascii_y_crlf(self):
        for rel in ("INSTALAR.bat", "iniciar.bat", "scripts/nombre_producto.bat", "scripts/reiniciar_servidor.bat", "scripts/inicio_automatico_windows.bat"):
            datos = (Path(settings.BASE_DIR) / rel).read_bytes()
            datos.decode("ascii")  # cmd de Windows Server 2012 R2 lee los .bat en la página de códigos del sistema
            self.assertNotIn(b"\n", datos.replace(b"\r\n", b""), f"{rel}: fin de línea CRLF")
