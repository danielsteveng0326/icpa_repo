"""Bienvenida al abrir el sistema (2.0.3): qué contiene, qué se puede hacer, ingreso del equipo y entrada como
invitado. Los enlaces directos (QR de los rótulos, fichas) no pasan por ella."""
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from acervo import permisos
from acervo.models import Caja, Configuracion, Nivel, UnidadDescripcion
from acervo.services import fotografias
from acervo.services.importador import importar_matriz
from acervo.tests.test_sistema import crear_matriz_minima


class BienvenidaTests(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        self.parche = mock.patch("nucleo.rutas.INSTANCIA_DIR", self.tmp)
        self.parche.start()
        ruta = self.tmp / "matriz.xlsx"
        crear_matriz_minima(ruta)
        importar_matriz(ruta)
        User = get_user_model()
        User.objects.create_superuser("desarrollador", "", "Clave-de-prueba-2026")
        self.desc = User.objects.create_user("pfranco", "", "Clave-de-prueba-2026", first_name="Paula", last_name="Franco")
        permisos.asignar_rol(self.desc, permisos.DESCRIPTOR)

    def tearDown(self):
        self.parche.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_al_abrir_el_sistema_aparece_la_bienvenida(self):
        self.assertRedirects(self.client.get("/"), reverse("acervo:bienvenida"))
        fotografias.sembrar()
        r = self.client.get(reverse("acervo:bienvenida"))
        self.assertContains(r, "<h1>Cántaro</h1>")
        self.assertContains(r, "<title>Bienvenida — Cántaro</title>")
        for texto in ("Le damos la bienvenida", "Qué contiene", "Qué puede hacer", "Estado del acervo",
                      "unidades documentales", "Misceláneo (4 unidades)", "Despacho del Alcalde",
                      "Equipo del archivo", "Entrar como invitado", "¿Olvidó la contraseña?",
                      "Fotografía perteneciente al Centro de Historia"):
            self.assertContains(r, texto)
        self.assertContains(r, f'action="{reverse("acervo:ingresar")}?next=/"')
        self.assertContains(r, 'localStorage.getItem("sgd-tema")', msg_prefix="el mismo tema que las demás páginas")

    def test_entrar_como_invitado_y_terminar_la_visita(self):
        self.assertEqual(self.client.get(reverse("acervo:entrar")).status_code, 405, "solo por el botón (POST)")
        self.assertRedirects(self.client.post(reverse("acervo:entrar")), reverse("acervo:inicio"))
        r = self.client.get("/")
        self.assertContains(r, 'role="search"')
        self.assertContains(r, "Terminar la visita")
        self.client.post(reverse("acervo:salir"))
        self.assertRedirects(self.client.get("/"), reverse("acervo:bienvenida"))

    def test_ingreso_desde_la_bienvenida(self):
        r = self.client.post(f'{reverse("acervo:ingresar")}?next=/', {"usuario": "pfranco",
                                                                      "clave": "Clave-de-prueba-2026"})
        self.assertRedirects(r, "/", fetch_redirect_response=False)
        self.assertContains(self.client.get("/"), "Descriptor: Paula Franco")
        r = self.client.get(reverse("acervo:bienvenida"))
        self.assertContains(r, "Sesión iniciada como")
        self.assertNotContains(r, 'name="clave"')

    def test_el_equipo_va_directo_al_buscador(self):
        self.client.force_login(self.desc)
        self.assertContains(self.client.get("/"), 'role="search"')

    def test_los_enlaces_directos_no_pasan_por_la_bienvenida(self):
        caja = Caja.objects.first()
        unidad = UnidadDescripcion.objects.filter(nivel=Nivel.UNIDAD).first()
        for url in (reverse("acervo:caja", args=[caja.pk]), reverse("acervo:unidad", args=[unidad.pk]),
                    reverse("acervo:buscar") + "?q=querella", reverse("acervo:instrumentos")):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_con_la_consulta_libre_desactivada_solo_ofrece_el_ingreso(self):
        cfg = Configuracion.actual()
        cfg.consulta_publica = False
        cfg.save()
        r = self.client.get(reverse("acervo:bienvenida"))
        self.assertNotContains(r, "Entrar como invitado")
        self.assertContains(r, "La consulta libre está desactivada")
        self.assertContains(r, 'name="clave"')
        self.assertRedirects(self.client.post(reverse("acervo:entrar")), reverse("acervo:bienvenida"))
        self.assertRedirects(self.client.get("/"), reverse("acervo:bienvenida"))
