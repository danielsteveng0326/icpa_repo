"""Restablecer la contraseña del administrador desde el propio servidor, con el código escrito en su disco."""
import json
import re
import shutil
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from acervo.models import EventoAuditoria
from acervo.services import recuperacion

CLAVE_VIEJA = "Clave-de-prueba-2026"
CLAVE_NUEVA = "Otra-clave-larga-2027"
LAN = "192.168.1.20"


class RecuperarClaveTests(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        self.ajuste = override_settings(INSTANCIA_DIR=self.tmp)
        self.ajuste.enable()
        cache.clear()
        self.admin = get_user_model().objects.create_superuser("administrador", "", CLAVE_VIEJA)
        self.url = reverse("acervo:recuperar_clave")

    def tearDown(self):
        self.ajuste.disable()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _codigo(self) -> str:
        self.client.post(self.url, {"accion": "codigo"})
        texto = recuperacion.archivo_codigo().read_text(encoding="utf-8")
        return re.search(r"Código: ([A-Z0-9-]+)", texto).group(1)

    def _restablecer(self, codigo, clave=CLAVE_NUEVA, **extra):
        return self.client.post(self.url, {"accion": "restablecer", "usuario": "administrador", "codigo": codigo,
                                           "clave": clave, "clave2": clave}, **extra)

    def test_enlace_discreto_en_el_ingreso(self):
        r = self.client.get(reverse("acervo:ingresar"))
        self.assertContains(r, "¿Olvidó la contraseña?")
        self.assertContains(r, self.url)

    def test_desde_otro_equipo_no_se_puede(self):
        r = self.client.get(self.url, REMOTE_ADDR=LAN)
        self.assertEqual(r.status_code, 403)
        self.assertContains(r, "en el propio servidor", status_code=403)
        self.client.post(self.url, {"accion": "codigo"}, REMOTE_ADDR=LAN)
        self.assertFalse(recuperacion.archivo_codigo().exists())
        # Aun con un código válido emitido en el servidor, la petición desde la red no cambia nada.
        codigo = self._codigo()
        self._restablecer(codigo, REMOTE_ADDR=LAN)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password(CLAVE_VIEJA))
        self.assertTrue(recuperacion.archivo_codigo().exists())

    def test_el_codigo_va_al_disco_y_no_a_la_pagina(self):
        r = self.client.get(self.url)
        self.assertContains(r, "Generar el código")
        self.assertNotContains(r, "Restablecer la contraseña</button>")
        codigo = self._codigo()
        self.assertRegex(codigo, r"^[A-Z2-9]{4}-[A-Z2-9]{4}-[A-Z2-9]{4}$")
        r = self.client.get(self.url)
        self.assertNotContains(r, codigo)
        self.assertContains(r, "RECUPERAR_CLAVE.txt")
        self.assertContains(r, "Le quedan 5 intentos")
        estado = (self.tmp / "tmp" / "recuperacion.json").read_text(encoding="utf-8")
        self.assertNotIn(codigo, estado)  # solo la huella
        evento = EventoAuditoria.objects.filter(accion="recuperacion_clave").latest("id")
        self.assertEqual(evento.datos["ip"], "127.0.0.1")

    def test_restablece_con_el_codigo_y_lo_anula(self):
        cache.set("intentos:127.0.0.1", 5, 600)  # el ingreso estaba bloqueado por intentos fallidos
        codigo = self._codigo()
        r = self._restablecer(codigo.lower().replace("-", " "))  # admite minúsculas y espacios
        self.assertRedirects(r, reverse("acervo:ingresar"))
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password(CLAVE_NUEVA))
        self.assertFalse(recuperacion.archivo_codigo().exists())
        self.assertIsNone(cache.get("intentos:127.0.0.1"))
        evento = EventoAuditoria.objects.filter(accion="clave_restablecida").latest("id")
        self.assertEqual(evento.usuario, "administrador")
        self.assertNotIn(CLAVE_NUEVA, json.dumps(evento.datos) + evento.descripcion)
        # El mismo código no sirve dos veces.
        self._restablecer(codigo, clave="Tercera-clave-larga-2028")
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password(CLAVE_NUEVA))
        # Y se puede ingresar con la nueva.
        r = self.client.post(reverse("acervo:ingresar"), {"usuario": "administrador", "clave": CLAVE_NUEVA})
        self.assertEqual(r.status_code, 302)

    def test_clave_debil_no_gasta_el_codigo(self):
        codigo = self._codigo()
        r = self._restablecer(codigo, clave="123")
        self.assertEqual(r.status_code, 200)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password(CLAVE_VIEJA))
        self.assertEqual(recuperacion.codigo_vigente()["intentos"], 0)
        r = self.client.post(self.url, {"accion": "restablecer", "usuario": "administrador", "codigo": codigo,
                                        "clave": CLAVE_NUEVA, "clave2": "Distinta-clave-2027"})
        self.assertContains(r, "no coinciden")

    def test_cinco_intentos_fallidos_anulan_el_codigo(self):
        codigo = self._codigo()
        for i in range(recuperacion.MAX_INTENTOS_CODIGO):
            r = self._restablecer("AAAA-AAAA-AAAA")
            if i < recuperacion.MAX_INTENTOS_CODIGO - 1:
                self.assertContains(r, "no es válido")
        self.assertFalse(recuperacion.archivo_codigo().exists())
        self.assertIsNone(recuperacion.codigo_vigente())
        self._restablecer(codigo)  # ya no sirve, aunque sea el correcto
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password(CLAVE_VIEJA))
        self.assertEqual(EventoAuditoria.objects.filter(accion="recuperacion_clave_fallida").count(),
                         recuperacion.MAX_INTENTOS_CODIGO)

    def test_el_codigo_vence(self):
        codigo = self._codigo()
        ruta = self.tmp / "tmp" / "recuperacion.json"
        estado = json.loads(ruta.read_text(encoding="utf-8"))
        estado["vence"] = (datetime.now() - timedelta(minutes=1)).isoformat(timespec="seconds")
        ruta.write_text(json.dumps(estado), encoding="utf-8")
        self._restablecer(codigo)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password(CLAVE_VIEJA))
        self.assertFalse(recuperacion.archivo_codigo().exists())

    def test_solo_cuentas_de_administrador(self):
        descriptor = get_user_model().objects.create_user("descriptora", "", CLAVE_VIEJA)
        codigo = self._codigo()
        r = self.client.post(self.url, {"accion": "restablecer", "usuario": "descriptora", "codigo": codigo,
                                        "clave": CLAVE_NUEVA, "clave2": CLAVE_NUEVA})
        self.assertEqual(r.status_code, 200)
        descriptor.refresh_from_db()
        self.assertTrue(descriptor.check_password(CLAVE_VIEJA))
