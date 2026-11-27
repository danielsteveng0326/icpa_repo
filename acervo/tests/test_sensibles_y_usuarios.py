"""Datos sensibles (4.6, P29) y cuentas de descriptor (8.5, 8.6)."""
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from acervo.models import EventoAuditoria, UnidadDescripcion
from acervo.services import exportador, sensibles
from acervo.services.importador import importar_matriz
from acervo.tests.test_sistema import crear_matriz_minima


class ConMatriz(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        ruta = self.tmp / "matriz_fondo_alcaldia.xlsx"
        crear_matriz_minima(ruta)
        importar_matriz(ruta)
        self.admin = get_user_model().objects.create_superuser("administrador", "", "Clave-de-prueba-2026")
        self.sumario = UnidadDescripcion.objects.get(nivel="unidad", titulo__startswith="Sumario")
        self.sumario.nombres = "Rivera Pedro (Sindicado)"
        self.sumario.save()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class SensiblesTests(ConMatriz):
    def test_el_sistema_solo_sugiere(self):
        u = UnidadDescripcion.objects.get(nivel="unidad", titulo__startswith="Querella")
        u.titulo = "Sumario por estupro de una menor de edad"
        u.save()
        self.assertEqual(sensibles.sugerir(), 1)
        u.refresh_from_db()
        self.assertFalse(u.datos_sensibles, "la marca la pone el archivista")
        alerta = next(a for a in u.alertas_calidad if a["tipo"] == sensibles.TIPO_ALERTA)
        self.assertIn("estupro", alerta["terminos"])
        self.assertEqual(sensibles.sugerir(), 0, "no repite la sugerencia")

    def test_violacion_de_conminacion_no_es_sensible(self):
        self.assertIsNone(sensibles.alerta_para("Sumario por violación de conminación"))
        self.assertIsNotNone(sensibles.alerta_para("Sumario por violación carnal"))

    def test_publico_no_ve_nombres_ni_encuentra_por_nombre(self):
        sensibles.marcar(self.sumario, True, "Menor de edad", usuario="archivista")
        self.assertTrue(EventoAuditoria.objects.filter(accion="datos_sensibles", usuario="archivista").exists())
        r = self.client.get(reverse("acervo:unidad", args=[self.sumario.pk]))
        self.assertContains(r, "Contiene datos sensibles: consulta en sala")
        self.assertNotContains(r, "Rivera Pedro")
        self.assertNotContains(r, "contenido de prueba")
        self.assertContains(r, "Sumario por el delito de abigeato", msg_prefix="el título sí se describe")
        r = self.client.get(reverse("acervo:buscar"), {"q": "Rivera Pedro", "modo": "exacto"})
        self.assertNotContains(r, "Sumario por el delito")
        # Con sesión del equipo se ve todo.
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("acervo:unidad", args=[self.sumario.pk])), "Rivera Pedro")
        r = self.client.get(reverse("acervo:buscar"), {"q": "Rivera Pedro", "modo": "exacto"})
        self.assertContains(r, "Sumario por el delito")

    def test_catalogo_sin_nombres(self):
        sensibles.marcar(self.sumario, True, "Salud")
        html = exportador.catalogo_html().decode("utf-8")
        self.assertIn("Sumario por el delito de abigeato", html)
        self.assertNotIn("Rivera Pedro", html)

    def test_marcar_exige_motivo(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("acervo:unidad_sensible", args=[self.sumario.pk]), {"marcar": "1", "motivo": ""})
        self.sumario.refresh_from_db()
        self.assertFalse(self.sumario.datos_sensibles)
        self.client.post(reverse("acervo:unidad_sensible", args=[self.sumario.pk]), {"marcar": "1", "motivo": "Salud"})
        self.sumario.refresh_from_db()
        self.assertTrue(self.sumario.datos_sensibles)


class UsuariosTests(ConMatriz):
    def crear_descriptor(self):
        self.client.force_login(self.admin)
        r = self.client.post(reverse("acervo:usuarios"), {
            "usuario": "pfranco", "nombres": "Paula", "apellidos": "Franco",
            "clave": "Archivo-Historico-2026", "clave2": "Archivo-Historico-2026"})
        self.assertEqual(r.status_code, 302)
        self.client.logout()
        return get_user_model().objects.get(username="pfranco")

    def test_descriptor_describe_y_la_bitacora_lo_muestra(self):
        d = self.crear_descriptor()
        self.assertTrue(EventoAuditoria.objects.filter(accion="usuarios", usuario="administrador").exists())
        r = self.client.post(reverse("acervo:ingresar"), {"usuario": "pfranco", "clave": "Archivo-Historico-2026"})
        self.assertEqual(r.status_code, 302)
        u = UnidadDescripcion.objects.get(nivel="unidad", titulo__startswith="Decreto")
        datos = {f: getattr(u, f) or "" for f in ("titulo", "nivel", "lengua_escritura", "reglas_normas", "estado",
                                                  "nivel_acceso", "disposicion_final", "soporte", "legajo",
                                                  "fecha_inicial_iso", "fecha_final_iso")}
        datos.update(padre=u.padre_id, caja=u.caja_id, titulo="Decreto revisado", conservacion="")
        r = self.client.post(reverse("acervo:unidad_editar", args=[u.pk]), datos)
        self.assertEqual(r.status_code, 302)
        u.refresh_from_db()
        self.assertEqual(u.actualizado_por, "Paula Franco (pfranco)")
        self.assertTrue(EventoAuditoria.objects.filter(accion="edicion", usuario=d.username).exists())
        # Lo que es solo del administrador
        for nombre in ("acervo:importar", "acervo:respaldos", "acervo:configuracion", "acervo:usuarios", "acervo:exportar"):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 302, nombre)
        self.assertEqual(self.client.get(reverse("acervo:calidad")).status_code, 200)
        self.assertEqual(self.client.post(reverse("acervo:unidad_eliminar", args=[u.pk])).status_code, 302)
        self.assertTrue(UnidadDescripcion.objects.filter(pk=u.pk).exists(), "el descriptor no elimina")

    def test_cuenta_desactivada_no_entra(self):
        d = self.crear_descriptor()
        self.client.force_login(self.admin)
        self.client.post(reverse("acervo:usuario_estado", args=[d.pk]))
        self.client.logout()
        d.refresh_from_db()
        self.assertFalse(d.is_active)
        r = self.client.post(reverse("acervo:ingresar"), {"usuario": "pfranco", "clave": "Archivo-Historico-2026"})
        self.assertContains(r, "incorrectos")

    def test_usuario_sin_perfil_no_entra(self):
        get_user_model().objects.create_user("visitante", "", "Clave-de-prueba-2026")
        r = self.client.post(reverse("acervo:ingresar"), {"usuario": "visitante", "clave": "Clave-de-prueba-2026"})
        self.assertContains(r, "incorrectos")
