"""Un manual por rol, a un clic desde cualquier página (decisión de Daniel del 2026-12-13)."""
import re
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from acervo import permisos
from acervo.context_processors import ANCLAS_MANUAL
from acervo.views import MANUALES

CARPETA = Path(settings.SGD_DOCS_DIR) / "manuales"


class TextoDeLosManualesTests(SimpleTestCase):
    def test_estructura_ejecutiva(self):
        for _, codigo, titulo, archivo in MANUALES:
            texto = (CARPETA / archivo).read_text(encoding="utf-8")
            self.assertTrue(texto.startswith(f"# {codigo} · {titulo}"), archivo)
            for seccion in ("Objetivo", "Alcance", "Situaciones frecuentes", "Términos", "Control de cambios"):
                self.assertIn(seccion, texto, f"{archivo}: falta «{seccion}»")
            self.assertIn("| Código | Versión | Fecha | Rol | Sistema |", texto)
            self.assertNotIn("!", texto.replace("<!--", ""), f"{archivo}: redacción sin signos de admiración")
            self.assertNotRegex(texto.lower(), r"civi\s*data", archivo)

    def test_cada_pagina_tiene_su_seccion_en_algun_manual(self):
        anclas = set()
        for _, _, _, archivo in MANUALES:
            anclas |= set(re.findall(r"\{#([a-z0-9-]+)\}", (CARPETA / archivo).read_text(encoding="utf-8")))
        faltan = sorted({a for a in ANCLAS_MANUAL.values() if a not in anclas})
        self.assertEqual(faltan, [])


class ManualPorRolTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.dev = User.objects.create_superuser("desarrollador", "", "Clave-de-prueba-2026")
        self.admin = User.objects.create_user("archivista", "", "Clave-de-prueba-2026")
        permisos.asignar_rol(self.admin, permisos.ADMINISTRADOR)
        self.desc = User.objects.create_user("pfranco", "", "Clave-de-prueba-2026")
        permisos.asignar_rol(self.desc, permisos.DESCRIPTOR)

    def test_cada_rol_abre_su_manual(self):
        casos = [(None, "MAN-01"), (self.desc, "MAN-02"), (self.admin, "MAN-03"), (self.dev, "MAN-04")]
        for usuario, codigo in casos:
            self.client.logout()
            if usuario:
                self.client.force_login(usuario)
            r = self.client.get(reverse("acervo:manual"))
            self.assertContains(r, f"{codigo} ·", msg_prefix=codigo)

    def test_los_roles_de_abajo_si_y_los_de_arriba_no(self):
        self.client.force_login(self.admin)
        for rol in ("publico", "descriptor", "administrador"):
            self.assertEqual(self.client.get(reverse("acervo:manual_rol", args=[rol])).status_code, 200, rol)
        self.assertEqual(self.client.get(reverse("acervo:manual_rol", args=["desarrollador"])).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(reverse("acervo:manual_rol", args=["descriptor"])).status_code, 404)

    def test_boton_manual_con_la_seccion_de_la_pagina(self):
        self.client.force_login(self.desc)
        r = self.client.get(reverse("acervo:calidad"))
        self.assertContains(r, 'href="/manual/#calidad"')
        r = self.client.get(reverse("acervo:inicio"))
        self.assertContains(r, 'href="/manual/#inicio"')
        self.client.logout()
        self.assertContains(self.client.get(reverse("acervo:buscar")), 'href="/manual/#buscar"')
        # La sección existe con su ancla en el manual del rol.
        self.client.force_login(self.desc)
        self.assertContains(self.client.get(reverse("acervo:manual")), 'id="calidad"')
