"""Buscador nuevo (B-01 a B-08), índices y «mi lista»."""
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import QueryDict
from django.test import TestCase
from django.urls import reverse

from acervo.models import Caja, Nivel, UnidadDescripcion
from acervo.services import busqueda
from acervo.services.busqueda import Consulta
from acervo.services.importador import importar_matriz
from acervo.tests.test_sistema import crear_matriz_minima


def consulta(cadena: str) -> Consulta:
    return Consulta.desde_get(QueryDict(cadena))


def titulos(r) -> list[str]:
    """Primer palabra del título de los documentos encontrados (las series también pueden aparecer)."""
    return sorted(x.unidad.titulo.split(" ")[0] for x in r.resultados if x.unidad.es_unidad)


class BaseBuscador(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        ruta = self.tmp / "matriz_fondo_alcaldia.xlsx"
        crear_matriz_minima(ruta)
        importar_matriz(ruta)
        self.admin = get_user_model().objects.create_superuser("administrador", "", "Clave-de-prueba-2026")
        self.querella = UnidadDescripcion.objects.get(nivel="unidad", titulo__startswith="Querella")
        self.mis = UnidadDescripcion.objects.get(nivel=Nivel.SUBSECCION, sigla="MIS")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class MotorTests(BaseBuscador):
    def test_rapida_sin_tildes_ni_mayusculas_b01(self):
        r = busqueda.ejecutar(consulta("q=POLICIA"), publico=True)
        self.assertEqual(titulos(r), ["Querella"])

    def test_filas_y_o_no_b02(self):
        r = busqueda.ejecutar(consulta("c=titulo&v=querella&o=y&c=titulo&v=decreto&o=o"), publico=False)
        self.assertEqual(titulos(r), ["Decreto", "Querella"])
        r = busqueda.ejecutar(consulta("c=titulo&v=querella&o=y&c=titulo&v=decreto&o=o&c=temas&v=decreto&o=no"),
                              publico=False)
        self.assertEqual(titulos(r), ["Querella"])
        r = busqueda.ejecutar(consulta("c=lugares&v=vallejuelo&o=y"), publico=False)
        self.assertEqual(titulos(r), ["Querella"])

    def test_anios_ambito_y_orden(self):
        r = busqueda.ejecutar(consulta("desde=1939&hasta=1939"), publico=False)
        self.assertEqual(titulos(r), ["Acta", "Decreto"])
        r = busqueda.ejecutar(consulta(f"ambito={self.mis.pk}&orden=titulo"), publico=False)
        self.assertEqual([x.unidad.titulo.split(" ")[0] for x in r.resultados], ["Acta", "Decreto", "Querella", "Sumario"])
        r = busqueda.ejecutar(consulta(f"ambito={self.mis.pk}&orden=fecha_desc"), publico=False)
        self.assertEqual(r.resultados[0].unidad.anio_inicial, 1939)

    def test_paginacion_b04(self):
        serie = self.querella.padre
        for i in range(60):
            UnidadDescripcion.objects.create(padre=serie, nivel=Nivel.UNIDAD, titulo=f"Querella de prueba {i}",
                                             fecha_inicial_iso="1920")
        r = busqueda.ejecutar(consulta("q=querella&f_nivel=unidad"), publico=False)
        self.assertEqual((r.total, r.primero, r.ultimo, r.paginas), (61, 1, 50, 2))
        r = busqueda.ejecutar(consulta("q=querella&f_nivel=unidad&pagina=2"), publico=False)
        self.assertEqual((r.primero, r.ultimo), (51, 61))
        r = busqueda.ejecutar(consulta("q=querella&f_nivel=unidad&pagina=99"), publico=False)
        self.assertEqual(r.pagina, 2, "una página fuera de rango va a la última")

    def test_facetas_se_suman_b05(self):
        r = busqueda.ejecutar(consulta(f"ambito={self.mis.pk}"), publico=False)
        temas = next(f for f in r.facetas if f["clave"] == "f_tema")
        self.assertIn("abigeato", [v["valor"] for v in temas["valores"]])
        decadas = next(f for f in r.facetas if f["clave"] == "f_dec")
        self.assertIn("1930", [v["valor"] for v in decadas["valores"]])
        r = busqueda.ejecutar(consulta(f"ambito={self.mis.pk}&f_dec=1930"), publico=False)
        self.assertEqual(titulos(r), ["Acta", "Decreto"])
        r = busqueda.ejecutar(consulta(f"ambito={self.mis.pk}&f_dec=1930&f_tema=decreto"), publico=False)
        self.assertEqual(titulos(r), ["Decreto"])
        r = busqueda.ejecutar(consulta("f_lugar=vallejuelo"), publico=False)
        self.assertEqual(titulos(r), ["Querella"])
        r = busqueda.ejecutar(consulta("q=1939&dentro=junta"), publico=False)
        self.assertEqual(titulos(r), ["Acta"])

    def test_por_numero_b03(self):
        r = busqueda.ejecutar(consulta("num=C0005-0002"), publico=False)
        self.assertEqual(titulos(r), ["Acta", "Decreto"])
        r = busqueda.ejecutar(consulta("num=ES1-CU1-EN2"), publico=False)
        self.assertEqual(titulos(r), ["Acta", "Decreto"])
        r = busqueda.ejecutar(consulta(f"caja=1&legajo=1&sub={self.mis.pk}"), publico=False)
        self.assertEqual(titulos(r), ["Querella", "Sumario"])
        r = busqueda.ejecutar(consulta(f"num={self.querella.codigo_referencia}"), publico=True)
        self.assertEqual(r.exacta, self.querella)

    def test_publico_no_encuentra_sensibles_por_personas(self):
        self.querella.nombres = "Pérez Juan (Ofendido)"
        self.querella.datos_sensibles = True
        self.querella.motivo_sensible = "Menor de edad"
        self.querella.save()
        self.assertEqual(busqueda.ejecutar(consulta("c=personas&v=perez"), publico=True).total, 0)
        self.assertEqual(busqueda.ejecutar(consulta("c=todo&v=perez"), publico=True).total, 0)
        self.assertEqual(busqueda.ejecutar(consulta("c=personas&v=perez"), publico=False).total, 1)
        r = busqueda.ejecutar(consulta(f"ambito={self.mis.pk}"), publico=True)
        self.assertFalse(any(f["clave"] == "f_persona" for f in r.facetas))


class VistasBuscadorTests(BaseBuscador):
    def test_resultados_etiquetas_y_paginas(self):
        r = self.client.get(reverse("acervo:buscar"), {"q": "querella", "modo": "exacto", "f_dec": "1910",
                                                       "f_nivel": "unidad"})
        self.assertContains(r, "1 a 1 de 1")
        self.assertContains(r, "Nivel: Unidad documental simple")
        self.assertContains(r, "Década: 1910–1919")
        self.assertContains(r, 'aria-label="Quitar: Década: 1910–1919"')
        self.assertContains(r, "<mark>Querella</mark>", html=False)
        self.assertContains(r, self.querella.codigo_referencia)

    def test_codigo_exacto_abre_la_ficha(self):
        r = self.client.get(reverse("acervo:buscar"), {"num": self.querella.codigo_referencia})
        self.assertRedirects(r, reverse("acervo:unidad", args=[self.querella.pk]))

    def test_avanzada_e_indices(self):
        self.assertContains(self.client.get(reverse("acervo:buscar_avanzada")), "Por caja y legajo")
        self.querella.nombres = "Pérez Juan (Ofendido)\nPérez Juan (Testigo)"
        self.querella.save()
        r = self.client.get(reverse("acervo:indice", args=["personas"]), {"letra": "p"})
        self.assertContains(r, "Pérez Juan", count=1)
        self.assertContains(r, "Ofendido, Testigo")
        r = self.client.get(reverse("acervo:indice", args=["lugares"]))
        self.assertContains(r, "Vallejuelo")
        self.assertContains(r, "f_lugar=vallejuelo")
        self.assertContains(self.client.get(reverse("acervo:indice", args=["temas"]), {"letra": "a"}), "Abigeato")

    def test_explorar_enlaza_a_los_documentos_b07(self):
        self.assertContains(self.client.get(reverse("acervo:explorar")), f"?ambito={self.mis.pk}")


class MiListaTests(BaseBuscador):
    def test_agregar_ver_exportar_y_quitar_b06(self):
        decreto = UnidadDescripcion.objects.get(nivel="unidad", titulo__startswith="Decreto")
        r = self.client.post(reverse("acervo:mi_lista_agregar"), {"unidad": [self.querella.pk, decreto.pk],
                                                                  "volver": reverse("acervo:buscar")})
        self.assertRedirects(r, reverse("acervo:buscar"), fetch_redirect_response=False)
        r = self.client.get(reverse("acervo:mi_lista"))
        self.assertContains(r, self.querella.codigo_referencia)
        self.assertContains(r, "ES1-CU1-EN2 · Caja 5")
        self.assertContains(r, "Imprimir o guardar como PDF")
        csv = self.client.get(reverse("acervo:mi_lista_csv")).content.decode("utf-8-sig")
        self.assertIn(decreto.codigo_referencia, csv)
        self.client.post(reverse("acervo:mi_lista_quitar"), {"unidad": decreto.pk})
        self.assertNotContains(self.client.get(reverse("acervo:mi_lista")), decreto.codigo_referencia)
        self.client.post(reverse("acervo:mi_lista_vaciar"))
        self.assertContains(self.client.get(reverse("acervo:mi_lista")), "Su lista está vacía")

    def test_publico_no_agrega_restringidos(self):
        self.querella.nivel_acceso = "reservada"
        self.querella.save()
        self.client.post(reverse("acervo:mi_lista_agregar"), {"unidad": [self.querella.pk]})
        self.assertNotContains(self.client.get(reverse("acervo:mi_lista")), self.querella.codigo_referencia)

    def test_compatibilidad_busqueda_simple(self):
        r, total, _ = busqueda.buscar("abigeato", busqueda.Filtros())
        self.assertEqual(total, 1)
        self.assertEqual(Caja.objects.get(pk=r[0].unidad.caja_id).numero, 1)
