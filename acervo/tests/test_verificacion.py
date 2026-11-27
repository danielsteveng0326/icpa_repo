"""Verificación en sitio desde el sistema (requisitos v2, 4.3): sin archivos de datos ni cargas externas."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from acervo.models import Caja, Cuerpo, Estante, EventoAuditoria, Nivel, UnidadDescripcion
from acervo.services import plano
from acervo.services import verificacion as sitio


class ConEstanteria(TestCase):
    """El plano inicial: ES1 (la matriz vieja lo llama «Estante 2»), 5 cuerpos de 5 × 4."""

    def setUp(self):
        plano.sembrar()
        self.est = Estante.objects.get()
        self.cu1, self.cu2 = Cuerpo.objects.get(numero=1), Cuerpo.objects.get(numero=2)
        fondo = UnidadDescripcion.objects.create(nivel=Nivel.FONDO, titulo="Fondo", sigla="ALCALDIA")
        self.mis = UnidadDescripcion.objects.create(nivel=Nivel.SUBSECCION, titulo="Misceláneo", sigla="MIS", padre=fondo)
        self.cajas = {}
        for n in (1, 2, 3):
            self.cajas[n] = Caja.objects.create(
                cuerpo=self.cu1, entrepano=1, posicion=n, numero=n, subseccion=self.mis,
                ubicacion_matriz={"deposito": 3, "estante": 2, "entrepano": 1, "caja": n,
                                  "texto": f"DEPÓSITO 3, ESTANTE 2, ENTREPAÑO 1, CAJA {n}"})
        self.admin = get_user_model().objects.create_superuser("administrador", "", "Clave-de-prueba-2026")
        self.descriptor = get_user_model().objects.create_user("descriptora", "", "Clave-de-prueba-2026")
        self.descriptor.groups.add(Group.objects.get(name="Descriptor"))

    def lugares(self, cuerpo, asignar: dict) -> dict:
        """Todos los lugares del cuerpo, con lo que está hoy, cambiando los de `asignar` {(ent, pos): caja}."""
        actuales = {(c.entrepano, c.posicion): c.pk for c in cuerpo.cajas.all()}
        salida = {}
        for e in range(1, cuerpo.entrepanos + 1):
            for p in range(1, cuerpo.cajas_por_entrepano + 1):
                v = asignar.get((e, p), actuales.get((e, p)))
                salida[(cuerpo.pk, e, p)] = v.pk if isinstance(v, Caja) else v
        return salida

    def recargar(self):
        for c in self.cajas.values():
            c.refresh_from_db()


class VerificacionTests(ConEstanteria):
    def test_plano_inicial_es1_con_alias_de_la_matriz(self):
        self.assertEqual((self.est.numero, self.est.numero_matriz, self.est.cuerpo_inicial_matriz), (1, 2, 1))
        self.assertEqual(self.cajas[1].signatura, "ES1-CU1-EN1")
        # El texto viejo «ESTANTE 2» se lee como el mismo estante.
        self.assertEqual(plano.lugar_deseado(self.cajas[2])[:3], (self.cu1, 1, 2))

    def test_intercambiar_y_confirmar(self):
        inf = sitio.guardar(self.lugares(self.cu1, {(1, 1): self.cajas[2], (1, 2): self.cajas[1]}), {self.cu1.pk},
                            usuario=self.descriptor)
        self.recargar()
        self.assertEqual((self.cajas[1].posicion, self.cajas[2].posicion, self.cajas[3].posicion), (2, 1, 3))
        self.assertEqual((len(inf["movidas"]), len(inf["confirmadas"])), (2, 1))
        for c in self.cajas.values():
            self.assertEqual(c.ubicacion_estado, Caja.EstadoUbicacion.VERIFICADA)
            self.assertEqual(c.verificada_por, "descriptora")
            self.assertIsNotNone(c.verificada_el)
        evento = EventoAuditoria.objects.filter(accion="verificacion_en_sitio").latest("id")
        self.assertEqual(evento.usuario, "descriptora")
        self.assertEqual(evento.datos["cuerpos_revisados"], ["ES1-CU1"])
        self.assertEqual({m["caja"] for m in evento.datos["movidas"]}, {"MIS 1", "MIS 2"})
        # Una caja verificada no vuelve al lugar de la matriz al aplicar el plano.
        plano.aplicar()
        self.recargar()
        self.assertEqual((self.cajas[1].posicion, self.cajas[2].posicion), (2, 1))

    def test_una_caja_no_puede_estar_en_dos_lugares(self):
        with self.assertRaisesMessage(ValueError, "MIS 1"):
            sitio.guardar(self.lugares(self.cu1, {(2, 1): self.cajas[1]}), set())
        self.recargar()
        self.assertEqual(self.cajas[1].entrepano, 1)
        self.assertFalse(EventoAuditoria.objects.filter(accion="verificacion_en_sitio").exists())

    def test_no_encontrada_queda_sin_ubicar_hasta_que_se_ubique(self):
        inf = sitio.guardar(self.lugares(self.cu1, {(1, 3): None}), {self.cu1.pk}, usuario=self.admin)
        self.recargar()
        self.assertEqual(inf["sin_ubicar"], ["MIS 3 (estaba en ES1-CU1-EN1)"])
        self.assertEqual(self.cajas[3].ubicacion_estado, Caja.EstadoUbicacion.SIN_UBICAR)
        self.assertGreaterEqual(self.cajas[3].entrepano, plano.TEMPORAL)
        self.assertIn(self.cajas[3], list(sitio.sin_ubicar()))
        plano.aplicar()  # el plano no la devuelve a su lugar de la matriz
        self.recargar()
        self.assertGreaterEqual(self.cajas[3].entrepano, plano.TEMPORAL)
        # Cuando aparece, se elige en su lugar y queda verificada.
        sitio.guardar(self.lugares(self.cu2, {(3, 1): self.cajas[3]}), set(), usuario=self.admin)
        self.recargar()
        self.assertEqual((self.cajas[3].signatura, self.cajas[3].ubicacion_estado), ("ES1-CU2-EN3", "verificada"))
        self.assertNotIn(self.cajas[3], list(sitio.sin_ubicar()))

    def test_estante_desde_el_sistema(self):
        cambios = sitio.configurar_estante(self.est, 3, 2, Estante.Sentido.DER_IZQ, "Pared norte", usuario=self.admin)
        self.assertTrue(cambios)
        self.cajas[1].refresh_from_db()
        self.assertEqual(self.cajas[1].signatura, "ES3-CU1-EN1")
        self.assertTrue(EventoAuditoria.objects.filter(accion="estanteria", descripcion__contains="ES1 → ES3").exists())
        # El cuerpo 1 a la derecha: se dibuja al final, pero la signatura y la tira LED no cambian.
        self.assertEqual([b["cuerpo"].numero for b in sitio.mapa()[0]["cuerpos"]], [5, 4, 3, 2, 1])
        plano.aplicar()
        self.assertEqual(Cuerpo.objects.get(numero=1).led_inicio, 0)
        # El plano inicial no se vuelve a leer: el estante sigue como lo dejó el equipo.
        plano.sembrar()
        self.assertEqual(list(Estante.objects.values_list("numero", "nombre")), [(3, "Pared norte")])
        # Dos estantes con el mismo número no.
        otro = Estante.objects.create(deposito=self.est.deposito, numero=7)
        with self.assertRaises(ValueError):
            sitio.configurar_estante(otro, 3, None, Estante.Sentido.IZQ_DER, "")

    def test_pagina_de_verificacion(self):
        url = reverse("acervo:verificacion")
        self.assertEqual(self.client.get(url).status_code, 302)  # el público no entra
        self.client.force_login(self.descriptor)
        r = self.client.get(url)
        self.assertContains(r, "Revisé este cuerpo completo")
        self.assertContains(r, f'name="l_{self.cu1.pk}_1_1"')
        self.assertNotContains(r, "plano_deposito.json")
        datos = {"accion": "guardar", f"revisado_{self.cu1.pk}": "1"}
        datos.update({f"l_{cu}_{e}_{p}": (str(v) if v else "") for (cu, e, p), v in
                      self.lugares(self.cu1, {(1, 1): self.cajas[3], (1, 3): self.cajas[1]}).items()})
        r = self.client.post(url, datos, follow=True)
        self.assertContains(r, "Verificación guardada")
        self.recargar()
        self.assertEqual((self.cajas[1].posicion, self.cajas[3].posicion), (3, 1))
        r = self.client.post(url, {"accion": "estante", "estante": self.est.pk, "numero": "1", "numero_matriz": "2",
                                   "sentido": "der_izq", "nombre": "Pared de la sala"}, follow=True)
        self.assertContains(r, "Estante guardado")
        self.est.refresh_from_db()
        self.assertEqual(self.est.sentido, "der_izq")

    def test_mover_una_caja_a_mano_la_verifica(self):
        self.client.force_login(self.admin)
        c = self.cajas[2]
        r = self.client.post(reverse("acervo:caja_editar", args=[c.pk]), {
            "cuerpo": self.cu2.pk, "entrepano": 4, "posicion": 2, "numero": 2, "subseccion": self.mis.pk,
            "fondo": "", "rotulo": "", "led_inicio_manual": "", "notas": ""})
        self.assertEqual(r.status_code, 302)
        c.refresh_from_db()
        self.assertEqual((c.signatura, c.ubicacion_estado), ("ES1-CU2-EN4", "verificada"))
        plano.aplicar()
        c.refresh_from_db()
        self.assertEqual(c.signatura, "ES1-CU2-EN4")


class Migracion0007Tests(TransactionTestCase):
    """La migración 0007 conserva estantes y cajas, y deja el número de la matriz como alias."""

    def tearDown(self):
        ejecutor = MigrationExecutor(connection)
        ejecutor.loader.build_graph()
        ejecutor.migrate(ejecutor.loader.graph.leaf_nodes())

    def test_conserva_estante_y_marca_las_cajas_de_paso(self):
        anterior = [("acervo", "0006_completar_datos_previos")]
        ejecutor = MigrationExecutor(connection)
        ejecutor.migrate(anterior)
        apps = ejecutor.loader.project_state(anterior).apps
        Deposito, Estante_ = apps.get_model("acervo", "Deposito"), apps.get_model("acervo", "Estante")
        Cuerpo_, Caja_ = apps.get_model("acervo", "Cuerpo"), apps.get_model("acervo", "Caja")
        dep = Deposito.objects.create(codigo="3", nombre="Depósito 3")
        est = Estante_.objects.create(deposito=dep, numero=2)
        cu = Cuerpo_.objects.create(estante=est, numero=1, led_inicio=0)
        normal = Caja_.objects.create(cuerpo=cu, entrepano=1, posicion=1, numero=1)
        de_paso = Caja_.objects.create(cuerpo=cu, entrepano=1000, posicion=1, numero=2)

        ejecutor = MigrationExecutor(connection)
        ejecutor.loader.build_graph()
        siguiente = [("acervo", "0007_estanteria_en_la_base")]
        ejecutor.migrate(siguiente)
        apps = ejecutor.loader.project_state(siguiente).apps
        Estante_, Caja_ = apps.get_model("acervo", "Estante"), apps.get_model("acervo", "Caja")
        e = Estante_.objects.get(pk=est.pk)
        self.assertEqual((e.numero, e.numero_matriz, e.cuerpo_inicial_matriz, e.sentido), (2, 2, 1, "izq_der"))
        self.assertEqual(Caja_.objects.get(pk=normal.pk).ubicacion_estado, "matriz")
        self.assertEqual(Caja_.objects.get(pk=de_paso.pk).ubicacion_estado, "sin_ubicar")
