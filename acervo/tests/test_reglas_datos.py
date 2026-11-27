"""Reglas de datos de la versión 2 (requisitos v2, 4.4 y 4.5)."""
import datetime as dt

from django.test import SimpleTestCase, TestCase

from acervo.models import Nivel, PuntoAcceso, UnidadDescripcion
from acervo.services.reglas_datos import (entradas_tema, fecha_iso_valida, lugares_texto, parsear_fecha,
                                          parsear_folios, parsear_lugares, parsear_personas, personas_texto)

R = (1800, 1975)


class FechasV2Tests(SimpleTestCase):
    def test_fecha_completa_en_iso(self):
        f = parsear_fecha(dt.datetime(1910, 3, 17), R)
        self.assertEqual(f.iso_inicial, "1910-03-17")

    def test_fechas_parciales_p16(self):
        self.assertEqual(parsear_fecha("1916", R).iso_inicial, "1916")
        self.assertEqual(parsear_fecha("1916-03", R).iso_inicial, "1916-03")
        self.assertEqual(parsear_fecha(1939.0, R).iso_inicial, "1939")

    def test_sin_fecha(self):
        f = parsear_fecha("s. f.", R)
        self.assertTrue(f.sin_fecha)
        self.assertEqual(f.texto, "s. f.")

    def test_fecha_deducida_entre_corchetes_p17(self):
        f = parsear_fecha("[1916]", R)
        self.assertTrue(f.deducida)
        self.assertEqual((f.iso_inicial, f.anio_inicial), ("1916", 1916))

    def test_mes_dia_se_lee_y_avisa(self):
        f = parsear_fecha("01/16/1939", R)
        self.assertEqual(f.iso_inicial, "1939-01-16")
        self.assertEqual(f.tipo_alerta, "fecha_formato")

    def test_imposible_no_se_corrige_p18(self):
        f = parsear_fecha("0196-01-22", R)
        self.assertEqual(f.iso_inicial, "")
        self.assertEqual(f.tipo_alerta, "fecha_ilegible")

    def test_validacion_iso(self):
        for ok in ("1916", "1916-03", "1916-03-02"):
            self.assertTrue(fecha_iso_valida(ok), ok)
        for malo in ("1916-13", "1916-02-30", "02/03/1916", "19160"):
            self.assertFalse(fecha_iso_valida(malo), malo)


class FoliosV2Tests(SimpleTestCase):
    def test_sin_letra_es_recto(self):
        f = parsear_folios("38- 45", 9.0)
        self.assertEqual((f.inicial, f.cara_inicial, f.final, f.cara_final, f.numero), (38, "R", 45, "R", 8))
        self.assertIn("no coincide", parsear_folios("229-353", 25).alerta)

    def test_b_de_la_matriz_es_vuelto_p20(self):
        f = parsear_folios("122B-123", None)
        self.assertEqual((f.inicial, f.cara_inicial, f.final, f.cara_final, f.numero), (122, "V", 123, "R", 2))
        self.assertEqual(f.texto, "122V-123R")
        self.assertEqual(parsear_folios("10B", None).texto, "10V")

    def test_un_folio(self):
        f = parsear_folios(127.0, 1.0)
        self.assertEqual((f.numero, f.texto), (1, "127R"))

    def test_raros_van_a_calidad(self):
        f = parsear_folios("1-2-2B", None)
        self.assertIn("no reconocido", f.alerta)
        self.assertEqual(f.texto, "1-2-2B")


class PersonasTests(SimpleTestCase):
    def test_formas_de_la_matriz_p26(self):
        p = parsear_personas("Ramírez Jesús, Ofendido\nCardona Jovido, Sindicado\n")
        self.assertEqual(personas_texto(p), "Ramírez Jesús (Ofendido)\nCardona Jovido (Sindicado)")

    def test_punto_y_coma_y_parentesis(self):
        p = parsear_personas("Londoño, Antonio José (Ofendido)/  Londoño, Juan de la Cruz (Sindicado)")
        self.assertEqual([x["nombre"] for x in p], ["Londoño, Antonio José", "Londoño, Juan de la Cruz"])
        p = parsear_personas("Zuluaga Francisco, Ofendido; \nGómez Lucas, Sindicado")
        self.assertEqual([x["rol"] for x in p], ["Ofendido", "Sindicado"])

    def test_nombre_sin_rol_no_se_parte(self):
        p = parsear_personas("Londoño, Antonio José")
        self.assertEqual((p[0]["nombre"], p[0]["rol"]), ("Londoño, Antonio José", ""))

    def test_rol_no_se_estandariza(self):
        p = parsear_personas("Pérez, Juan (agente de policía)")
        self.assertEqual(p[0]["rol"], "agente de policía")

    def test_varias_personas_en_una_linea_se_revisan(self):
        p = parsear_personas("García Simona y Zuluaga Antonio, Sindicados")
        self.assertTrue(p[0]["revisar"])
        self.assertEqual(p[0]["rol"], "Sindicados")


class LugaresYTemasTests(SimpleTestCase):
    def test_ruta_con_barras_p27(self):
        rutas, propuesta = parsear_lugares("El Carmen de Viboral/ La Chapa/ Santo Domingo/ Quebrada la Paloma/ Finca la Linda")
        self.assertEqual(rutas, [["El Carmen de Viboral", "La Chapa", "Santo Domingo", "Quebrada la Paloma", "Finca la Linda"]])
        self.assertFalse(propuesta)

    def test_matriz_antigua_lineas_como_ruta(self):
        rutas, propuesta = parsear_lugares("El Carmen de Viboral \nVallejuelo\nQuebrada Piedras", lineas_como_ruta=True)
        self.assertTrue(propuesta)
        self.assertEqual(lugares_texto(rutas), "El Carmen de Viboral/ Vallejuelo/ Quebrada Piedras")

    def test_una_ruta_por_linea(self):
        rutas, _ = parsear_lugares("El Carmen de Viboral/ Rivera\nRionegro")
        self.assertEqual(rutas, [["El Carmen de Viboral", "Rivera"], ["Rionegro"]])

    def test_temas_juntos_y_entradas_del_indice_p28(self):
        self.assertEqual(entradas_tema("Tierras-invasión, rocería, Querella de policía."),
                         ["Tierras-invasión", "Rocería", "Querella de policía"])


class PuntosDeAccesoTests(TestCase):
    def test_indice_se_reconstruye_al_guardar(self):
        u = UnidadDescripcion.objects.create(
            nivel=Nivel.FONDO, titulo="Prueba",
            nombres="Ramírez Jesús (Ofendido)\nRamírez Jesús (Testigo)",
            lugares="El Carmen de Viboral/ La Chapa", temas="Abigeato, sumario")
        personas = list(PuntoAcceso.objects.filter(unidad=u, tipo="persona").values_list("clave", "rol"))
        self.assertEqual(personas, [("ramirez jesus", "Ofendido"), ("ramirez jesus", "Testigo")])
        self.assertEqual(PuntoAcceso.objects.get(unidad=u, tipo="lugar").nombre, "El Carmen de Viboral/ La Chapa")
        self.assertEqual(PuntoAcceso.objects.filter(unidad=u, tipo="tema").count(), 2)
        u.lugares = ""
        u.save()
        self.assertFalse(PuntoAcceso.objects.filter(unidad=u, tipo="lugar").exists())
        # La búsqueda encuentra cualquier tramo de la ruta.
        u.lugares = "El Carmen de Viboral/ La Chapa/ Santo Domingo"
        u.save()
        self.assertIn("santo domingo", u.texto_busqueda)

    def test_fechas_y_folios_en_la_ficha(self):
        u = UnidadDescripcion(nivel=Nivel.UNIDAD, titulo="x", fecha_inicial_iso="1916", fecha_final_iso="1916",
                              fecha_deducida=True, folio_inicial=38, folio_inicial_cara="R", folio_final=45,
                              folio_final_cara="V")
        self.assertEqual(u.fechas, "[1916]")
        self.assertEqual(u.folios_texto, "f. 38R a 45V")
        u = UnidadDescripcion(nivel=Nivel.UNIDAD, titulo="x", fecha_inicial_iso="1910-03-17", fecha_final_iso="1910-04-02")
        self.assertEqual(u.fechas, "1910-03-17 a 1910-04-02")
