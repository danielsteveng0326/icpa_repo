"""Correcciones de la revisión del Bloque C (2.0.0-rc1)."""
import datetime as dt
import importlib
import shutil
import tempfile
from pathlib import Path

from django.apps import apps as apps_actuales
from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import QueryDict
from django.test import RequestFactory, TestCase
from django.urls import reverse

from acervo import forms as F
from acervo.models import Caja, Cuerpo, Deposito, Estante, EventoAuditoria, Nivel, PuntoAcceso, UnidadDescripcion
from acervo.services import codigos, exportador, plano, sensibles
from acervo.services.busqueda import Consulta
from acervo.services.importador import importar_matriz
from acervo.tests.test_sistema import crear_matriz_minima
from acervo.views import volver_seguro


class ConMatriz(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        ruta = self.tmp / "matriz_fondo_alcaldia.xlsx"
        crear_matriz_minima(ruta)
        importar_matriz(ruta)
        self.admin = get_user_model().objects.create_superuser("administrador", "", "Clave-de-prueba-2026")
        self.u = UnidadDescripcion.objects.filter(nivel=Nivel.UNIDAD).first()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class DatosPreviosTests(ConMatriz):
    def _como_v1(self, u):
        """Deja la unidad como venía de la versión 1.1: sin fecha ISO, sin texto público ni puntos de acceso."""
        UnidadDescripcion.objects.filter(pk=u.pk).update(
            fecha_inicial_iso="", fecha_final_iso="", fecha_inicial=dt.date(1950, 3, 2), fecha_final=None,
            anio_inicial=1950, anio_final=1951, texto_publico="")
        PuntoAcceso.objects.filter(unidad=u).delete()
        u.refresh_from_db()
        return u

    def test_migracion_completa_texto_publico_fechas_y_puntos(self):
        u = self._como_v1(self.u)
        UnidadDescripcion.objects.filter(pk=u.pk).update(lugares="El Carmen de Viboral/ La Chapa")
        migracion = importlib.import_module("acervo.migrations.0006_completar_datos_previos")
        migracion.completar(apps_actuales, None)
        u.refresh_from_db()
        self.assertEqual(u.fecha_inicial_iso, "1950-03-02")
        self.assertEqual(u.fecha_final_iso, "1951", "sin fecha final completa se toma el año")
        self.assertTrue(u.texto_publico)
        self.assertTrue(PuntoAcceso.objects.filter(unidad=u, tipo="lugar").exists())

    def test_editar_una_unidad_previa_no_pierde_la_fecha(self):
        u = self._como_v1(self.u)
        form = F.UnidadForm(instance=u)
        self.assertEqual(form.initial["fecha_inicial_iso"], "1950-03-02")
        self.assertEqual(form.initial["fecha_final_iso"], "1951")


class BuscadorTests(ConMatriz):
    def test_caja_y_legajo_sin_numero_de_caja_buscan(self):
        sub = UnidadDescripcion.objects.filter(nivel=Nivel.SUBSECCION).first()
        self.assertTrue(Consulta.desde_get(QueryDict(f"sub={sub.pk}")).hay_criterios())
        self.assertTrue(Consulta.desde_get(QueryDict("legajo=1")).hay_criterios())


class RedireccionTests(TestCase):
    def test_volver_solo_a_rutas_del_sistema(self):
        rf = RequestFactory()
        for destino in ("https://otro.example/", "//otro.example/", "/\\otro.example/"):
            r = volver_seguro(rf.post("/", {"volver": destino}), "/calidad/")
            self.assertEqual(r["Location"], "/calidad/", destino)
        self.assertEqual(volver_seguro(rf.post("/", {"volver": "/unidad/3/"}), "/")["Location"], "/unidad/3/")


class SensiblesTests(ConMatriz):
    def test_bitacora_guarda_la_marca_anterior_al_editar(self):
        self.client.force_login(self.admin)
        u = self.u
        datos = {k: v for k, v in F.UnidadForm(instance=u).initial.items() if v is not None}
        datos.update({"datos_sensibles": "on", "motivo_sensible": "Menor de edad"})
        datos = {k: (v.pk if hasattr(v, "pk") else v) for k, v in datos.items() if not isinstance(v, (list, dict))}
        self.client.post(reverse("acervo:unidad_editar", args=[u.pk]), datos)
        ev = EventoAuditoria.objects.filter(accion="datos_sensibles").last()
        self.assertIsNotNone(ev)
        self.assertEqual((ev.datos["antes"], ev.datos["despues"]), (False, True))

    def test_atom_no_publica_la_nota_del_archivero(self):
        UnidadDescripcion.objects.filter(pk=self.u.pk).update(nota_archivero="Nombre de la menor: X")
        sensibles.marcar(UnidadDescripcion.objects.get(pk=self.u.pk), True, "Menor de edad")
        fondo = UnidadDescripcion.objects.get(nivel=Nivel.FONDO)
        self.assertNotIn("Nombre de la menor", exportador.atom_csv(fondo).decode("utf-8"))


class CodigosTests(ConMatriz):
    def test_sin_subseccion_no_repite_consecutivo(self):
        fondo = UnidadDescripcion.objects.get(nivel=Nivel.FONDO)
        serie = UnidadDescripcion.objects.create(nivel=Nivel.SECCION, padre=fondo, titulo="Sin subsección")
        caja = Caja.objects.first()
        a = UnidadDescripcion.objects.create(nivel=Nivel.UNIDAD, padre=serie, titulo="A", caja=caja, legajo="9")
        codigos.recodificar(a)
        b = UnidadDescripcion.objects.create(nivel=Nivel.UNIDAD, padre=serie, titulo="B", caja=caja, legajo="9")
        codigos.recodificar(b)
        a.refresh_from_db()
        b.refresh_from_db()
        self.assertNotEqual(a.codigo_referencia, b.codigo_referencia)


class PlanoTests(TestCase):
    def test_caja_sin_lugar_no_choca_con_la_que_toma_su_sitio(self):
        dep = Deposito.objects.create(codigo="9", nombre="Prueba")
        est = Estante.objects.create(deposito=dep, numero=1)
        cu = Cuerpo.objects.create(estante=est, numero=1, entrepanos=1, cajas_por_entrepano=1)
        plano_prueba = {"depositos": [{"codigo": "9", "estantes": [
            {"numero": 1, "cuerpos": [{"numero": 1, "entrepanos": 1, "cajas_por_entrepano": 1}]}]}]}
        # La caja 2 ocupa el único lugar, pero el plano se lo da a la caja 1; la 2 se queda sin lugar.
        Caja.objects.create(cuerpo=cu, entrepano=plano.TEMPORAL, posicion=1, numero=1,
                            ubicacion_matriz={"deposito": "9", "estante": 1, "entrepano": 1, "posicion": 1})
        Caja.objects.create(cuerpo=cu, entrepano=1, posicion=1, numero=2,
                            ubicacion_matriz={"deposito": "9", "estante": 1, "entrepano": 1, "posicion": 1})
        informe = plano.aplicar(plano_prueba)
        c1, c2 = Caja.objects.get(numero=1), Caja.objects.get(numero=2)
        self.assertEqual((c1.entrepano, c1.posicion), (1, 1))
        self.assertGreaterEqual(c2.entrepano, plano.TEMPORAL)
        self.assertTrue(any(x["caja"] == 2 for x in informe["sin_lugar"]))
