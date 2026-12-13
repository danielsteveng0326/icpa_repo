"""Roles (decisión de Daniel del 2026-12-13): desarrollador, administrador, descriptor y consulta libre."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from acervo import permisos
from acervo.forms import cuentas_con_recuperacion
from acervo.models import Caja, Cuerpo, Deposito, Estante, EventoAuditoria


class ConRoles(TestCase):
    CLAVE = "Clave-de-prueba-2026"

    def setUp(self):
        User = get_user_model()
        self.dev = User.objects.create_superuser("desarrollador", "", self.CLAVE)
        self.admin = User.objects.create_user("archivista", "", self.CLAVE, first_name="Ana", last_name="Ruiz")
        permisos.asignar_rol(self.admin, permisos.ADMINISTRADOR)
        self.desc = User.objects.create_user("pfranco", "", self.CLAVE)
        permisos.asignar_rol(self.desc, permisos.DESCRIPTOR)


class MatrizDePermisosTests(ConRoles):
    PUBLICAS = ["acervo:inicio", "acervo:buscar", "acervo:explorar", "acervo:indices", "acervo:estanteria",
                "acervo:docs", "acervo:manual", "acervo:instrumentos"]
    DESCRIPTOR = ["acervo:calidad", "acervo:verificacion", "acervo:banter", "acervo:listas", "acervo:rotulos"]
    ADMINISTRADOR = ["acervo:importar", "acervo:exportar", "acervo:respaldos", "acervo:auditoria", "acervo:usuarios",
                     "acervo:institucion", "acervo:instrumento_nuevo"]
    DESARROLLADOR = ["acervo:configuracion", "acervo:panel_led", "acervo:panel_ia", "acervo:estante_nuevo",
                     "acervo:cuerpo_nuevo"]

    def _codigos(self, nombres):
        return {n: self.client.get(reverse(n)).status_code for n in nombres}

    def test_consulta_libre(self):
        self.assertRedirects(self.client.get(reverse("acervo:inicio")), reverse("acervo:bienvenida"))
        self.client.post(reverse("acervo:entrar"))  # «Entrar como invitado» en la bienvenida
        self.assertEqual(set(self._codigos(self.PUBLICAS).values()), {200})
        for n in self.DESCRIPTOR + self.ADMINISTRADOR + self.DESARROLLADOR:
            r = self.client.get(reverse(n))
            self.assertEqual(r.status_code, 302, n)
            self.assertIn(reverse("acervo:ingresar"), r["Location"], n)

    def test_descriptor(self):
        self.client.force_login(self.desc)
        self.assertEqual(set(self._codigos(self.PUBLICAS + self.DESCRIPTOR).values()), {200})
        for n in self.ADMINISTRADOR + self.DESARROLLADOR:
            r = self.client.get(reverse(n))
            self.assertEqual((r.status_code, r["Location"]), (302, reverse("acervo:inicio")), n)

    def test_administrador_sin_la_parte_tecnica(self):
        self.client.force_login(self.admin)
        self.assertEqual(set(self._codigos(self.PUBLICAS + self.DESCRIPTOR + self.ADMINISTRADOR).values()), {200})
        for n in self.DESARROLLADOR:
            r = self.client.get(reverse(n))
            self.assertEqual((r.status_code, r["Location"]), (302, reverse("acervo:inicio")), n)
        r = self.client.get(reverse("acervo:inicio"))
        for tecnico in ("Luces de la estantería", "IA local", "Apariencia técnica"):
            self.assertNotContains(r, tecnico)
        self.assertContains(r, "Institución y acceso")
        self.assertContains(r, "Administrador: Ana Ruiz")

    def test_desarrollador_todo(self):
        self.client.force_login(self.dev)
        nombres = self.PUBLICAS + self.DESCRIPTOR + self.ADMINISTRADOR + self.DESARROLLADOR
        self.assertEqual(set(self._codigos(nombres).values()), {200})
        r = self.client.get(reverse("acervo:inicio"))
        self.assertContains(r, "Sistema (desarrollador)")
        self.assertContains(r, "Desarrollador: desarrollador")

    def test_roles_de_la_sesion(self):
        self.assertEqual([permisos.rol(u) for u in (self.dev, self.admin, self.desc)],
                         ["desarrollador", "administrador", "descriptor"])
        self.assertTrue(permisos.es_admin(self.admin))
        self.assertFalse(permisos.es_desarrollador(self.admin))
        self.assertTrue(Group.objects.filter(name="Administrador").exists(), "lo crea la migración 0008")

    def test_el_administrador_registra_cajas_pero_no_la_geometria(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("acervo:caja_nueva")).status_code, 200)
        est = Estante.objects.create(deposito=Deposito.objects.create(codigo="9", nombre="Prueba"), numero=9)
        cu = Cuerpo.objects.create(estante=est, numero=1)
        self.assertEqual(self.client.get(reverse("acervo:cuerpo_editar", args=[cu.pk])).status_code, 302)
        self.assertFalse(Caja.objects.exists())


class UsuariosPorRolTests(ConRoles):
    def _crear(self, usuario, rol):
        return self.client.post(reverse("acervo:usuarios"), {
            "usuario": usuario, "nombres": "Nombre", "apellidos": "Apellido", "rol": rol,
            "clave": "Archivo-Historico-2026", "clave2": "Archivo-Historico-2026"})

    def test_el_administrador_crea_cuentas_con_rol(self):
        self.client.force_login(self.admin)
        self.assertEqual(self._crear("jperez", "administrador").status_code, 302)
        nuevo = get_user_model().objects.get(username="jperez")
        self.assertEqual(permisos.rol_de_cuenta(nuevo), "administrador")
        self.assertFalse(nuevo.is_superuser)
        r = self._crear("otrodev", "desarrollador")
        self.assertEqual(r.status_code, 200, "el administrador no puede crear desarrolladores")
        self.assertFalse(get_user_model().objects.filter(username="otrodev").exists())
        self.assertTrue(EventoAuditoria.objects.filter(descripcion__contains="cuenta de administrador «jperez»").exists())

    def test_el_administrador_no_ve_ni_toca_al_desarrollador(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("acervo:usuarios"))
        self.assertNotContains(r, ">desarrollador<")
        clave_antes = get_user_model().objects.get(pk=self.dev.pk).password
        self.client.post(reverse("acervo:usuario_clave", args=[self.dev.pk]), {"clave": "Otra-clave-larga-2026"})
        self.client.post(reverse("acervo:usuario_estado", args=[self.dev.pk]))
        self.client.post(reverse("acervo:usuario_rol", args=[self.dev.pk]), {"rol": "descriptor"})
        self.dev.refresh_from_db()
        self.assertEqual((self.dev.password, self.dev.is_active, self.dev.is_superuser), (clave_antes, True, True))

    def test_nadie_se_desactiva_ni_se_cambia_el_rol_a_si_mismo(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("acervo:usuario_estado", args=[self.admin.pk]))
        self.client.post(reverse("acervo:usuario_rol", args=[self.admin.pk]), {"rol": "descriptor"})
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)
        self.assertEqual(permisos.rol_de_cuenta(self.admin), "administrador")

    def test_cambiar_el_rol_sin_borrar_la_cuenta(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("acervo:usuario_rol", args=[self.desc.pk]), {"rol": "administrador"})
        self.assertEqual(permisos.rol_de_cuenta(get_user_model().objects.get(pk=self.desc.pk)), "administrador")
        self.client.force_login(self.dev)
        self.client.post(reverse("acervo:usuario_rol", args=[self.desc.pk]), {"rol": "desarrollador"})
        self.assertTrue(get_user_model().objects.get(pk=self.desc.pk).is_superuser)

    def test_la_recuperacion_sirve_para_administradores(self):
        nombres = list(cuentas_con_recuperacion().values_list("username", flat=True))
        self.assertEqual(nombres, ["desarrollador", "archivista"])
