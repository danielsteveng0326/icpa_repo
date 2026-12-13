"""Carpeta de fotografías: pantalla de ingreso, crédito por nombre de archivo, subir y retirar sin borrar."""
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from acervo import permisos
from acervo.models import EventoAuditoria
from acervo.services import fotografias

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64


class FotografiasTests(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        self.parche = mock.patch("nucleo.rutas.INSTANCIA_DIR", self.tmp)
        self.parche.start()
        self.admin = get_user_model().objects.create_user("archivista", "", "Clave-de-prueba-2026")
        permisos.asignar_rol(self.admin, permisos.ADMINISTRADOR)

    def tearDown(self):
        self.parche.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_semilla_una_sola_vez(self):
        self.assertEqual(fotografias.sembrar(), 1)
        nombre = fotografias.lista()[0]["nombre"]
        self.assertEqual(fotografias.lista()[0]["credito"],
                         "Fotografía perteneciente al Centro de Historia de El Carmen de Viboral",
                         "el crédito viene de creditos.json")
        self.assertTrue(nombre.isascii(), "nombres sin tildes: el .zip se descomprime igual en cualquier Windows")
        fotografias.retirar(nombre, usuario="prueba")
        self.assertEqual(fotografias.sembrar(), 0, "una carpeta ya sembrada no se vuelve a llenar")
        self.assertEqual(fotografias.lista(), [])
        self.assertTrue((self.tmp / "fotografias" / "retiradas" / nombre).exists(), "retirar no borra")

    def test_credito_y_ruta_segura(self):
        self.assertEqual(fotografias.credito_de("Parque principal 1925.jpg"), "Parque principal 1925")
        self.assertEqual(fotografias.credito_de("parque_principal (2).png"), "Parque principal")
        (fotografias.carpeta() / "a.jpg").write_bytes(JPEG)
        self.assertIsNotNone(fotografias.ruta_segura("a.jpg"))
        for malo in ("../a.jpg", "..\\a.jpg", "sub/a.jpg", ".sembrada", "no.jpg", "a.txt"):
            self.assertIsNone(fotografias.ruta_segura(malo), malo)

    def test_solo_en_el_ingreso_y_vista(self):
        fotografias.sembrar()
        nombre = fotografias.lista()[0]["nombre"]
        credito = "Fotografía perteneciente al Centro de Historia de El Carmen de Viboral"
        r = self.client.get(reverse("acervo:ingresar"))
        self.assertContains(r, credito)
        self.assertContains(r, reverse("acervo:fotografia", args=[nombre]))
        self.client.post(reverse("acervo:entrar"))
        r = self.client.get(reverse("acervo:inicio"))
        self.assertNotContains(r, credito, msg_prefix="el buscador del inicio no lleva la fotografía")
        self.assertNotContains(r, "/fotografias/")
        r = self.client.get(reverse("acervo:fotografia", args=[nombre]))
        self.assertEqual((r.status_code, r["Content-Type"]), (200, "image/jpeg"))
        self.assertEqual(self.client.get("/fotografias/..%2Fconfig.json").status_code, 404)

    def test_subir_y_retirar_desde_institucion(self):
        self.client.force_login(self.admin)
        url = reverse("acervo:institucion")
        self.client.post(url, {"accion": "foto_subir", "credito": "Parque principal, hacia 1930",
                               "foto": SimpleUploadedFile("p.jpg", JPEG, content_type="image/jpeg")})
        self.assertEqual([f["credito"] for f in fotografias.lista()], ["Parque principal, hacia 1930"])
        r = self.client.post(url, {"accion": "foto_subir", "foto": SimpleUploadedFile("falsa.jpg", b"texto")},
                             follow=True)
        self.assertContains(r, "no es una imagen válida")
        self.client.post(url, {"accion": "foto_retirar", "nombre": "Parque principal, hacia 1930.jpg"})
        self.assertEqual(fotografias.lista(), [])
        self.assertEqual(EventoAuditoria.objects.filter(accion="fotografias").count(), 2)
