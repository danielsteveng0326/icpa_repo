"""Pruebas del SGD Acervo. Ejecutar con:  python manage.py test acervo"""
import datetime as dt
import io
import json
import shutil
import tempfile
import zipfile
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse

from acervo.models import (Caja, Configuracion, Cuerpo, Deposito, Estante, EventoAuditoria, Nivel, NivelAcceso,
                           UnidadDescripcion)
from acervo.services import plano, auditoria, busqueda, exportador, led, respaldo
from acervo.services.importador import canonizar_productor, importar_matriz, parsear_fecha, parsear_folios
from acervo.services.intencion import interpretar
from acervo.services.normalizar import normalizar, tokens

MATRIZ = Path(settings.BASE_DIR) / "datos" / "matriz_fondo_alcaldia.xlsx"


def crear_matriz_minima(ruta: Path):
    """Matriz con la misma estructura que la del proyecto (encabezados en la fila 9)."""
    from openpyxl import Workbook

    wb = Workbook()
    enc = ["", "CÓDIGO DE REFERENCIA", "TÍTULO", "FECHA", "", "NIVEL DE DESCRIPCIÓN", "SOPORTE", "VOLUMEN",
           "LEGAJO", "FOLIOS", "NOMBRE DEL PRODUCTOR", "FORMA DE INGRESO", "ALCALCE Y CONTENIDO", "LUGARES",
           "NOMBRES / CARGOS", "TEMAS", "CARACTERÍSTCAS FÍSICAS Y REQUISITOS TÉCNICOS", "ORGANIZACIÓN",
           "NOTA DEL ARCHIVISTA", "REGLAS Y NORMAS", "FECHA DE DESCRIPCIÓN"]
    f = wb.active
    f.title = "FONDO"
    f["C4"] = "FONDO ALCALDÍA"
    for i, v in enumerate(enc, start=1):
        f.cell(row=9, column=i, value=v)
    f["D10"], f["E10"] = "FECHA INICIAL", "FECHA FINAL"
    for i, v in enumerate(["X", "CO170-AN-AHCV-ALCALDIA-C0001-C-0002", "Fondo Alcaldía", 1900, 1960, "Fondo",
                           "Papel", "1 Metros lineales", None, None, "Municipio de El Carmen de Viboral, Alcaldía Municipal"], start=1):
        f.cell(row=12, column=i, value=v)
    u = wb.create_sheet("UNIDAD DOCUMENTAL")
    u["C4"] = "FONDO ALCALDÍA"
    for i, v in enumerate(enc, start=1):
        u.cell(row=9, column=i, value=v)
    u["D10"], u["E10"] = "FECHA INICIAL", "FECHA FINAL"
    loc = "CO 170 ANT, CHM, DEPÓSITO 3, ESTANTE 2, CARA A, ENTREPAÑO {e}, CAJA {c}, LEGAJO {l}"
    filas = [
        (loc.format(e=1, c=1, l=1), "Querella de policía, sobre camino de servidumbre", dt.datetime(1910, 2, 3), 1, 1, "3",
         "Municipio de El Carmen de Viboral, Secretaria de Gobierno ", "Vallejuelo", "Camino-servidumbre, Querella de policía"),
        (loc.format(e=1, c=1, l=1), "Sumario por el delito de abigeato", "0196-01-22", 2, 1, "4-5",
         "Municipio de El Carmen Secretaría de Gobierno", "Rivera", "Abigeato, sumario"),
        (loc.format(e=2, c=5, l=2), "Decreto # 07 de la Alcaldía Municipal", "01/16/1939", 1, 2, "1",
         "Municipio de El Carmen de Viboral, Alcaldia Municipal", "", "Decreto"),
        (None, "Acta de la Junta de Caminos", "/1939", 3, 2, "2-4",
         "Municipio de El Carmen de Viboral, Junta de Caminos", "", "Caminos"),
    ]
    for r, (cod, tit, fec, vol, leg, fol, prod, lug, tem) in enumerate(filas, start=13):
        u.cell(row=r, column=2, value=cod)
        u.cell(row=r, column=3, value=tit)
        u.cell(row=r, column=4, value=fec)
        u.cell(row=r, column=6, value="Unidad documental")
        u.cell(row=r, column=7, value="Papel")
        u.cell(row=r, column=8, value=vol)
        u.cell(row=r, column=9, value=leg)
        u.cell(row=r, column=10, value=fol)
        u.cell(row=r, column=11, value=prod)
        u.cell(row=r, column=12, value="Trasladada del depósito 2 al 3")
        u.cell(row=r, column=13, value=tit + ", contenido de prueba")
        u.cell(row=r, column=14, value=lug)
        u.cell(row=r, column=16, value=tem)
        u.cell(row=r, column=18, value="Cronológica")
    wb.save(ruta)


class TmpInstancia(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class NormalizacionTests(TestCase):
    def test_normalizar_quita_tildes_y_conserva_enie(self):
        self.assertEqual(normalizar("  Querella de POLICÍA, Peñol "), "querella de policia peñol")

    def test_tokens_quita_vacias_y_plurales(self):
        self.assertEqual(tokens("las querellas sobre los caminos"), ["querella", "camino"])
        self.assertEqual(tokens("solicitudes"), ["solicitud"])


class FechasTests(TestCase):
    R = (1800, 1975)

    def test_fecha_excel(self):
        f = parsear_fecha(dt.datetime(1910, 3, 17), self.R)
        self.assertEqual((f.anio_inicial, f.inicial), (1910, dt.date(1910, 3, 17)))
        self.assertFalse(f.alerta)

    def test_formato_mes_dia(self):
        f = parsear_fecha("01/16/1939", self.R)
        self.assertEqual(f.inicial, dt.date(1939, 1, 16))
        self.assertEqual(f.tipo_alerta, "fecha_formato")

    def test_rango(self):
        f = parsear_fecha("17/12/1927- 11/02/1928", self.R)
        self.assertEqual((f.anio_inicial, f.anio_final), (1927, 1928))

    def test_imposible_no_se_corrige(self):
        f = parsear_fecha("0196-01-22", self.R)
        self.assertIsNone(f.anio_inicial)
        self.assertEqual(f.tipo_alerta, "fecha_ilegible")

    def test_fuera_de_rango(self):
        f = parsear_fecha(dt.datetime(2008, 3, 15), self.R)
        self.assertIsNone(f.anio_inicial)
        self.assertEqual(f.tipo_alerta, "fecha_fuera_de_rango")

    def test_sin_fecha(self):
        self.assertTrue(parsear_fecha("   SIN FECHA", self.R).sin_fecha)

    def test_solo_anio(self):
        f = parsear_fecha("/1939", self.R)
        self.assertEqual(f.anio_inicial, 1939)


class LimpiezaTests(TestCase):
    def test_productor_canonico(self):
        variantes = ["Municipio de El Carmen de Viboral, Secretaria de Gobierno ",
                     "Municipio de El Carmen Secretaría de Gobierno",
                     "Municipio de El Carmen de Viboral,  Secretaría de Gobierno"]
        self.assertEqual({canonizar_productor(v)[0] for v in variantes},
                         {"Municipio de El Carmen de Viboral, Secretaría de Gobierno"})
        self.assertTrue(canonizar_productor("Municipio de El Carmen de Viboral,")[1])

    def test_folios(self):
        self.assertEqual(parsear_folios("38- 45", 9.0)[0], 8)
        self.assertEqual(parsear_folios(127.0, 1.0)[0], 1)
        self.assertIn("no coincide", parsear_folios("229-353", 25)[2])


class IntencionTests(TestCase):
    def test_pregunta_natural(self):
        it = interpretar("¿Dónde están las querellas por camino de servidumbre de 1910?")
        self.assertEqual(it.palabras_clave, ["querellas", "camino", "servidumbre"])
        self.assertEqual((it.anio_desde, it.anio_hasta), (1910, 1910))

    def test_rango_y_decada(self):
        it = interpretar("actas entre 1930 y 1940")
        self.assertEqual((it.anio_desde, it.anio_hasta), (1930, 1940))
        it = interpretar("sumarios de los años 50")
        self.assertEqual((it.anio_desde, it.anio_hasta), (1950, 1959))

    def test_contar_y_fondo(self):
        it = interpretar("¿cuántos decretos hay en el fondo de la alcaldía?")
        self.assertEqual(it.accion, "contar")
        self.assertEqual(it.fondo, "alcaldia")


class ImportacionTests(TmpInstancia):
    def test_matriz_minima(self):
        ruta = self.tmp / "matriz_fondo_alcaldia.xlsx"
        crear_matriz_minima(ruta)
        inf = importar_matriz(ruta)
        self.assertEqual(inf.creados, 4)
        u = UnidadDescripcion.objects.get(nivel="unidad", titulo__startswith="Querella")
        # Código con subsección y consecutivo (decisión 8.1); el de la matriz queda como anterior.
        self.assertEqual(u.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-001")
        self.assertIn("ESTANTE 2", u.codigo_anterior)
        # La pared es el ES1; los códigos viejos de la matriz la llaman «Estante 2» (matriz del equipo, 2026-11-23).
        self.assertEqual((u.caja.estante.numero, u.caja.estante.numero_matriz), (1, 2))
        self.assertEqual(u.caja.signatura, "ES1-CU1-EN1")
        self.assertEqual(u.productor, "Municipio de El Carmen de Viboral, Secretaría de Gobierno")
        # Jerarquía 4.1 con el BANTER del equipo (INS.03): Fondo › Despacho del Alcalde › Misceláneo › serie ›
        # subserie, propuestas y sin código (P06 a P08).
        self.assertEqual((u.padre.nivel, u.padre.titulo), (Nivel.SUBSERIE, "QUERELLAS"))
        self.assertEqual((u.padre.padre.nivel, u.padre.padre.titulo), (Nivel.SERIE, "PROCESOS POLICIVOS"))
        self.assertEqual(u.padre.codigo_ccd, "")
        sub = u.padre.padre.padre
        self.assertEqual(sub.titulo, "Misceláneo")
        self.assertTrue(sub.provisional)
        self.assertEqual(sub.padre.titulo, "Despacho del Alcalde")
        self.assertEqual(sub.padre.padre.nivel, Nivel.FONDO)
        self.assertTrue(u.clasificacion_propuesta)
        self.assertEqual((u.fecha_inicial_iso, u.fecha_final_iso, u.fecha_final_copiada), ("1910-02-03", "1910-02-03", True))
        s = UnidadDescripcion.objects.get(nivel="unidad", titulo__startswith="Sumario")
        self.assertTrue(any(a["tipo"] == "fecha_ilegible" for a in s.alertas_calidad))
        acta = UnidadDescripcion.objects.get(nivel="unidad", titulo__startswith="Acta")
        self.assertEqual(acta.caja.numero, 5, "la ubicación vacía se infiere de la fila vecina")
        self.assertTrue(EventoAuditoria.objects.filter(accion="importacion").exists())

    def test_reimportar_reemplaza(self):
        ruta = self.tmp / "matriz_fondo_alcaldia.xlsx"
        crear_matriz_minima(ruta)
        importar_matriz(ruta)
        importar_matriz(ruta)
        self.assertEqual(UnidadDescripcion.objects.filter(nivel=Nivel.UNIDAD).count(), 4)
        self.assertEqual(UnidadDescripcion.objects.filter(nivel=Nivel.FONDO).count(), 1)

    def test_matriz_real_del_proyecto(self):
        """Corte del equipo del 2026-11-30: Alcaldía, Juzgado y Tesorería en la misma hoja, con UBICACIÓN."""
        if not MATRIZ.exists():
            self.skipTest("matriz real no incluida")
        inf = importar_matriz(MATRIZ)
        self.assertEqual(inf.creados, 2031)
        self.assertEqual(inf.subseccion, "Misceláneo, Judicial y Tesorería")
        por_sub = inf.estadisticas["por_subseccion"]
        self.assertEqual([por_sub[k]["unidades"] for k in ("Misceláneo", "Judicial", "Tesorería")], [1839, 189, 3])
        self.assertEqual(inf.estadisticas["cajas_sin_descripcion"], [22, 25, 27])
        self.assertEqual(por_sub["Judicial"]["cajas"], [1, 2, 3, 4, 5, 6, 7])
        self.assertEqual(Caja.objects.count(), 34)
        sin_caja = UnidadDescripcion.objects.filter(nivel=Nivel.UNIDAD, caja__isnull=True).count()
        self.assertEqual(sin_caja, 0)
        r, total, _ = busqueda.buscar("querella servidumbre", busqueda.Filtros(anio_desde=1910, anio_hasta=1910))
        self.assertGreaterEqual(total, 1)
        self.assertEqual(r[0].unidad.caja.numero, 1)
        # Decisión 8.1: todos los códigos son distintos; ejemplos de la sección 4.2 de los requisitos.
        codigos = list(UnidadDescripcion.objects.filter(nivel=Nivel.UNIDAD).values_list("codigo_referencia", flat=True))
        self.assertEqual(len(set(codigos)), 2031)
        fila = lambda n: UnidadDescripcion.objects.get(origen__endswith=f"· fila {n}")  # noqa: E731
        self.assertEqual(fila(12).codigo_referencia, "CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-001")
        self.assertEqual(fila(12).codigo_anterior, "CO170-AN-AHCV-ALCALDIA-C0001-0001")
        self.assertEqual(fila(13).codigo_referencia, "CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-002")
        # Decisión 8.7: el Juzgado va a Judicial con sus propias cajas y códigos.
        juz = fila(1873)
        self.assertEqual(juz.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-JUD-C0001-0001-001")
        self.assertEqual((juz.caja.sigla, juz.caja.signatura), ("JUD", "ES1-CU3-EN2"))
        # «TESORERÍA» con tilde en el código: la Tesorería va a su subsección.
        tes = fila(2100)
        self.assertEqual(tes.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-TES-C0001-0001-001")
        # «0122bis»: el código usa el número y el legajo conserva lo que escribió el equipo.
        bis = fila(2003)
        self.assertEqual((bis.codigo_referencia, bis.legajo), ("CO170-AN-AHCV-ALCALDIA-JUD-C0003-0122-001", "122 bis"))
        # La UBICACIÓN «ES3-CU3-EN3» nombra un estante que no existe: la caja queda sin ubicar, con la sugerencia.
        caja3 = Caja.objects.get(subseccion__sigla="JUD", numero=3)
        self.assertEqual(caja3.ubicacion_estado, Caja.EstadoUbicacion.SIN_UBICAR)
        self.assertTrue(any(a["tipo"] == "estante_inexistente" and "¿ES1-CU3-EN3?" in a["texto"]
                            for a in bis.alertas_calidad))
        self.assertEqual(inf.alertas_por_tipo["estante_inexistente"], 35)
        self.assertEqual(inf.alertas_por_tipo["ubicacion_invalida"], 1, "la UBICACIÓN «0.0» se ignora y se avisa")
        # Decisión 8.2: la pared es el ES1 (la matriz vieja la llama «Estante 2»), con 5 cuerpos de 5 × 4.
        self.assertEqual(list(Estante.objects.values_list("numero", "numero_matriz")), [(1, 2)])
        self.assertEqual(Cuerpo.objects.count(), 5)
        self.assertFalse(Cuerpo.objects.exclude(entrepanos=5).exists())
        ubic = {c.numero: (c.signatura, c.posicion) for c in
                Caja.objects.filter(subseccion__sigla="MIS").select_related("cuerpo__estante")}
        self.assertEqual(ubic[1], ("ES1-CU1-EN1", 1))
        self.assertEqual(ubic[16], ("ES1-CU1-EN4", 4))
        self.assertEqual(ubic[20], ("ES1-CU1-EN5", 4))
        self.assertEqual([ubic[n] for n in (21, 23, 24)], [("ES1-CU2-EN1", 1), ("ES1-CU2-EN1", 3), ("ES1-CU2-EN1", 4)])
        self.assertEqual([ubic[n] for n in (26, 28)], [("ES1-CU2-EN2", 2), ("ES1-CU2-EN2", 4)])
        # La caja 1 de Tesorería trae ES1-CU2-EN3 en la columna UBICACIÓN y gana el lugar a la caja 29, que lo pedía
        # por la lectura de la matriz vieja: la 29 pasa al siguiente lugar libre y queda en el informe.
        self.assertEqual(Caja.objects.get(subseccion__sigla="TES", numero=1).signatura, "ES1-CU2-EN3")
        self.assertEqual(ubic[29], ("ES1-CU2-EN3", 2))
        self.assertTrue(any(c["caja"] == 29 for c in inf.estadisticas["plano_deposito"]["choques"]))
        self.assertEqual(Caja.objects.get(subseccion__sigla="MIS", numero=29).ubicacion_matriz["entrepano"], 8)
        jud = {c.numero: c for c in Caja.objects.filter(subseccion__sigla="JUD").select_related("cuerpo__estante")}
        self.assertEqual((jud[1].signatura, jud[1].posicion), ("ES1-CU3-EN2", 1))
        # Las cajas del Juzgado sin UBICACIÓN quedan provisionalmente junto a la caja 1 (la 3 está en un estante que
        # no existe y no sirve de referencia).
        self.assertTrue(all(jud[n].signatura.startswith("ES1-CU3-") for n in (2, 4, 5, 6, 7)))
        self.assertTrue(any(h["titulo"].startswith("Ubicación según el plano") for h in inf.hallazgos))
        # P23: la custodia y la organización repetidas en todas las filas se registran una vez.
        mis = UnidadDescripcion.objects.get(nivel=Nivel.SUBSECCION, sigla="MIS")
        self.assertIn("trasladada del depósito 2", mis.historia_archivistica)
        self.assertFalse(UnidadDescripcion.objects.filter(nivel=Nivel.UNIDAD, codigo_referencia__contains="-MIS-")
                         .exclude(forma_ingreso="").exists())
        # Tesorería tiene 3 filas: muy pocas para tratar el dato como repetido; queda en cada unidad.
        self.assertEqual(UnidadDescripcion.objects.filter(codigo_referencia__contains="-TES-").exclude(
            forma_ingreso="").count(), 3)
        # RNF-02: búsqueda avanzada con facetas sobre todo el fondo en menos de un segundo.
        import time

        from django.http import QueryDict

        inicio = time.perf_counter()
        r = busqueda.ejecutar(busqueda.Consulta.desde_get(QueryDict(
            "c=todo&v=sumario&o=y&c=temas&v=abigeato&o=o&c=titulo&v=decreto&o=no&desde=1900")), publico=True)
        self.assertGreater(r.total, 0)
        self.assertTrue(r.facetas)
        r_todo = busqueda.ejecutar(busqueda.Consulta.desde_get(QueryDict("q=sumario")), publico=True)
        self.assertLess(time.perf_counter() - inicio, 2.0)
        self.assertGreater(r_todo.total, 100)
        # Reimportar no duplica cajas ni cambia los códigos.
        importar_matriz(MATRIZ)
        self.assertEqual(Caja.objects.count(), 34)
        self.assertEqual(fila(13).codigo_referencia, "CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-002")


class LedTests(TestCase):
    def setUp(self):
        dep = Deposito.objects.create(codigo="3", nombre="Depósito 3")
        est = Estante.objects.create(deposito=dep, numero=2)
        self.e = Cuerpo.objects.create(estante=est, numero=1, entrepanos=8, cajas_por_entrepano=4, leds_por_caja=3,
                                       leds_entre_entrepanos=0)

    def test_indices_simples(self):
        self.assertEqual(self.e.indices_led(1, 1), [0, 1, 2])
        self.assertEqual(self.e.indices_led(2, 1), [12, 13, 14])
        self.assertEqual(self.e.indices_led(9, 1), [])

    def test_serpentina(self):
        self.e.serpentina = True
        self.assertEqual(self.e.indices_led(2, 1), [21, 22, 23])
        self.assertEqual(self.e.indices_led(1, 1), [0, 1, 2])

    def test_sin_superposicion(self):
        vistos = set()
        for ent in range(1, 9):
            for pos in range(1, 5):
                idx = set(self.e.indices_led(ent, pos))
                self.assertFalse(vistos & idx)
                vistos |= idx
        self.assertEqual(len(vistos), self.e.total_leds)

    def test_ordenes_y_simulador(self):
        cfg = Configuracion.actual()
        cfg.led_driver = "simulador"
        cfg.save()
        c = Caja.objects.create(cuerpo=self.e, entrepano=1, posicion=2, numero=2)
        r = led.iluminar(cfg, [{"caja": c, "estados": {"restringido"}}])
        self.assertIn("BLK 3 3 229 72 77 600", r["ordenes"])
        self.assertEqual(r["ordenes"][0], "BRI 51")
        self.assertTrue(led.estado_actual()["activo"])
        led.apagar(cfg)
        self.assertFalse(led.estado_actual()["activo"])

    def test_animacion_conserva_orden_de_relevancia(self):
        """La vista de sala necesita saber cuál caja va primero (las claves numéricas se reordenan en JS)."""
        cfg = Configuracion.actual()
        cfg.led_driver = "simulador"
        cfg.save()
        c12 = Caja.objects.create(cuerpo=self.e, entrepano=3, posicion=4, numero=12)
        c3 = Caja.objects.create(cuerpo=self.e, entrepano=1, posicion=3, numero=3)
        led.iluminar(cfg, [{"caja": c12, "estados": set()}, {"caja": c3, "estados": set()}])
        estado = led.estado_actual()
        self.assertEqual(estado["cajas"][str(c12.pk)]["orden"], 0)
        self.assertEqual(estado["cajas"][str(c3.pk)]["orden"], 1)
        self.assertEqual(estado["cajas"][str(c12.pk)]["clave"], "ubicacion")
        self.assertGreater(estado["desde"], 0)
        led.apagar(cfg)
        self.assertEqual(led.estado_actual()["desde"], 0)

    def test_brillo_maximo_20_por_ciento(self):
        """Salvaguarda de conservación (4.3): la tira nunca recibe más de 51 de 255."""
        cfg = Configuracion.actual()
        cfg.led_driver, cfg.led_brillo = "simulador", 200
        r = led.iluminar(cfg, [{"caja": Caja.objects.create(cuerpo=self.e, entrepano=1, posicion=1, numero=1),
                                "estados": set()}])
        self.assertEqual(r["ordenes"][0], "BRI 51")
        led.apagar(cfg)

    def test_mapa_v2_trece_led_por_caja(self):
        """13 LED por caja, ≈54 por entrepaño y 270 por cuerpo; la excepción por caja se respeta (4.3)."""
        est = self.e.estante
        cu1 = Cuerpo.objects.create(estante=est, numero=3)
        cu2 = Cuerpo.objects.create(estante=est, numero=4, led_inicio=cu1.total_leds)
        self.assertEqual((cu1.leds_por_caja, cu1.leds_por_entrepano, cu1.total_leds), (13, 54, 270))
        self.assertEqual(cu1.indices_led(1, 2), list(range(13, 26)))
        self.assertEqual(cu1.indices_led(2, 1), list(range(54, 67)))
        self.assertEqual(cu2.indices_led(1, 1)[0], 270)
        vistos = set()
        for cu in (cu1, cu2):
            for ent in range(1, 6):
                for pos in range(1, 5):
                    idx = set(cu.indices_led(ent, pos))
                    self.assertFalse(vistos & idx)
                    vistos |= idx
        c = Caja.objects.create(cuerpo=cu1, entrepano=1, posicion=1, numero=7, led_inicio_manual=500)
        self.assertEqual(c.indices_led(), list(range(500, 513)))

    def test_driver_serial_loopback(self):
        cfg = Configuracion.actual()
        cfg.led_driver, cfg.led_puerto = "serial", "loop://"
        cfg.save()
        self.assertEqual(led.obtener_driver(cfg).probar(), "PING")


class PlanoTests(TestCase):
    """Plano v2 (decisión 8.2): estante = tramo, cuerpo = módulo, entrepaño = repisa del cuerpo."""

    PLANO = {"led": {"leds_por_caja": 13, "leds_entre_entrepanos": 2}, "depositos": [{
        "codigo": "3", "nombre": "Depósito 3", "estantes": [{"numero": 2, "cuerpos": [
            {"numero": n, "entrepanos": 5, "cajas_por_entrepano": 4} for n in (1, 2, 3)]}]}],
        "excepciones": []}

    def setUp(self):
        plano.asegurar_estructura(self.PLANO)
        self.cu1 = Cuerpo.objects.get(numero=1)
        self.cajas = {}
        # Cajas creadas en lugares provisionales, con la ubicación que trae la matriz.
        for i, (numero, ent) in enumerate([(20, 5), (21, 6), (24, 6), (29, 8)]):
            self.cajas[numero] = Caja.objects.create(
                cuerpo=self.cu1, entrepano=1, posicion=i + 1, numero=numero,
                ubicacion_matriz={"deposito": 3, "estante": 2, "entrepano": ent, "caja": numero})

    def _ubic(self):
        return {c.numero: (c.signatura, c.posicion) for c in Caja.objects.select_related("cuerpo__estante")}

    def test_entrepanos_seguidos_pasan_al_cuerpo_siguiente(self):
        res = plano.aplicar(self.PLANO)
        self.assertEqual(self._ubic(), {20: ("ES2-CU1-EN5", 4), 21: ("ES2-CU2-EN1", 1), 24: ("ES2-CU2-EN1", 4),
                                        29: ("ES2-CU2-EN3", 1)})
        self.assertEqual(len(res["reubicadas"]), 4)
        # Una sola tira: el cuerpo 2 empieza donde termina el 1 (270 LED).
        self.assertEqual(Cuerpo.objects.get(numero=2).led_inicio, 270)
        self.assertEqual(Caja.objects.get(numero=21).indices_led()[0], 270)
        self.assertTrue(EventoAuditoria.objects.filter(accion="plano_deposito").exists())
        # Idempotente
        segunda = plano.aplicar(self.PLANO)
        self.assertEqual(segunda["reubicadas"], [])
        self.assertEqual(segunda["cuerpos_ajustados"], 0)

    def test_caja_verificada_en_sitio_no_se_mueve(self):
        caja = self.cajas[29]
        caja.cuerpo, caja.entrepano, caja.posicion = Cuerpo.objects.get(numero=2), 4, 2
        caja.ubicacion_estado = Caja.EstadoUbicacion.VERIFICADA
        caja.save()
        plano.aplicar()
        caja.refresh_from_db()
        self.assertEqual((caja.signatura, caja.posicion), ("ES2-CU2-EN4", 2))
        self.assertEqual(caja.ubicacion_matriz["entrepano"], 8, "la caja conserva la ubicación de la matriz")

    def test_choque_va_al_siguiente_lugar_libre(self):
        # La caja 25 pide el mismo lugar que la 21: (25 - 1) mod 4 + 1 = 1, en el entrepaño 6 de la matriz.
        Caja.objects.create(cuerpo=self.cu1, entrepano=2, posicion=1, numero=25,
                            ubicacion_matriz={"deposito": 3, "estante": 2, "entrepano": 6, "caja": 25})
        res = plano.aplicar(self.PLANO)
        self.assertEqual(len(res["choques"]), 1)
        self.assertEqual(self._ubic()[21], ("ES2-CU2-EN1", 1))
        self.assertEqual(self._ubic()[25], ("ES2-CU2-EN1", 2))

    def test_no_borra_lo_creado_desde_el_sistema(self):
        nuevo = Estante.objects.create(deposito=Deposito.objects.get(codigo="3"), numero=5, cara="A")
        Cuerpo.objects.create(estante=nuevo, numero=1)
        res = plano.aplicar(self.PLANO)
        self.assertTrue(Estante.objects.filter(pk=nuevo.pk).exists())
        self.assertEqual(res["retirados"], [])


class AuditoriaTests(TestCase):
    def test_cadena_detecta_alteracion(self):
        for i in range(3):
            auditoria.registrar("prueba", f"evento {i}")
        self.assertTrue(auditoria.verificar_cadena()["integra"])
        EventoAuditoria.objects.filter(descripcion="evento 1").update(descripcion="alterado")
        v = auditoria.verificar_cadena()
        self.assertFalse(v["integra"])
        self.assertEqual(v["motivo"], "Contenido alterado")


class RespaldoTests(TransactionTestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        # La copia previa a la restauración va a la carpeta interna: en las pruebas, a la temporal.
        self.ajuste = override_settings(SGD_RESPALDOS_DIR=str(self.tmp / "internos"))
        self.ajuste.enable()

    def tearDown(self):
        self.ajuste.disable()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_crear_verificar_restaurar(self):
        fondo = UnidadDescripcion.objects.create(nivel=Nivel.FONDO, titulo="Fondo de prueba")
        cfg = Configuracion.actual()
        cfg.ruta_respaldo = str(self.tmp)
        cfg.save()
        ruta = respaldo.crear_respaldo(cfg)
        self.assertTrue(respaldo.verificar(ruta)["ok"])
        with zipfile.ZipFile(ruta) as z:
            self.assertIn("manifiesto.json", z.namelist())
        fondo.delete()
        self.assertFalse(UnidadDescripcion.objects.exists())
        respaldo.restaurar(ruta)
        self.assertTrue(UnidadDescripcion.objects.filter(titulo="Fondo de prueba").exists())

    def test_respaldo_alterado_se_rechaza(self):
        cfg = Configuracion.actual()
        cfg.ruta_respaldo = str(self.tmp)
        ruta = respaldo.crear_respaldo(cfg)
        malo = self.tmp / "malo.zip"
        with zipfile.ZipFile(ruta) as z, zipfile.ZipFile(malo, "w") as w:
            for n in z.namelist():
                datos = z.read(n)
                if n == "acervo.sqlite3":
                    datos = datos[:-10] + b"0123456789"
                w.writestr(n, datos)
        self.assertFalse(respaldo.verificar(malo)["ok"])


class ExportesTests(TmpInstancia):
    def setUp(self):
        super().setUp()
        ruta = self.tmp / "matriz_fondo_alcaldia.xlsx"
        crear_matriz_minima(ruta)
        importar_matriz(ruta)

    def test_fuid_y_ccd(self):
        from openpyxl import load_workbook

        wb = load_workbook(io.BytesIO(exportador.fuid_xlsx(None)))
        textos = [c.value for fila in wb.active.iter_rows() for c in fila if c.value]
        self.assertIn("FORMATO ÚNICO DE INVENTARIO DOCUMENTAL (FUID)", textos)
        self.assertIn("CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-001", textos)
        self.assertIn("ES1-CU1-EN1, posición 1", textos)
        self.assertIn("1910-02-03", textos)
        wb2 = load_workbook(io.BytesIO(exportador.ccd_xlsx(None)))
        valores = [c.value for f in wb2.active.iter_rows() for c in f]
        self.assertIn("QUERELLAS", valores)
        self.assertIn("PROCESOS POLICIVOS", valores)
        self.assertIn("Misceláneo", valores)
        self.assertIn("Despacho del Alcalde", valores)
        self.assertNotIn("100", valores, "el CCD va por nombres, sin códigos (P06 a P08)")

    def test_atom_csv(self):
        texto = exportador.atom_csv(None).decode("utf-8-sig")
        cabecera = texto.splitlines()[0].split(",")
        self.assertEqual(cabecera[:4], ["legacyId", "parentId", "identifier", "title"])
        self.assertIn("Fonds", texto)
        self.assertIn("Item", texto)

    def test_json_y_catalogo(self):
        d = json.loads(exportador.json_completo())
        self.assertEqual(d["formato"], "sgd-acervo/1")
        self.assertEqual(len([u for u in d["unidades"] if u["nivel"] == "unidad"]), 4)
        self.assertIn("cuerpos", d)
        self.assertTrue(d["puntos_acceso"])
        UnidadDescripcion.objects.filter(titulo__startswith="Sumario").update(nivel_acceso=NivelAcceso.RESERVADA)
        html = exportador.catalogo_html().decode("utf-8")
        self.assertIn("Querella de policía", html)
        self.assertNotIn("Sumario por el delito de abigeato", html, "lo reservado no sale en el catálogo público")


class VistasTests(TmpInstancia):
    def setUp(self):
        super().setUp()
        ruta = self.tmp / "matriz_fondo_alcaldia.xlsx"
        crear_matriz_minima(ruta)
        importar_matriz(ruta)
        self.admin = get_user_model().objects.create_superuser("administrador", "", "Clave-de-prueba-2026")

    def test_paginas_publicas(self):
        self.client.post(reverse("acervo:entrar"))  # «Entrar como invitado» en la bienvenida
        for nombre in ("acervo:inicio", "acervo:buscar", "acervo:explorar", "acervo:estanteria", "acervo:docs"):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200, nombre)
        r = self.client.get(reverse("acervo:buscar"), {"q": "¿dónde están las querellas de 1910?"})
        self.assertContains(r, "ES1-CU1-EN1, caja 1")
        # Vista de sala animada: un módulo por cuerpo, linterna y signatura de cada caja.
        self.assertContains(r, "data-escena")
        self.assertContains(r, 'class="haz"')
        self.assertContains(r, 'data-entrepano="1" data-posicion="1"')
        self.assertContains(r, 'data-signatura="ES1-CU1-EN1"')
        self.assertContains(r, "ES1 · CU1")
        self.assertContains(r, "estado-led-inicial")
        self.assertContains(self.client.get(reverse("acervo:explorar")), "Despacho del Alcalde")

    def test_inicio_con_la_sala_debajo_del_buscador(self):
        """Decisión de Daniel (2026-12-13): la vista de sala va justo debajo del buscador, a todo el ancho."""
        self.client.post(reverse("acervo:entrar"))
        html = self.client.get(reverse("acervo:inicio")).content.decode()
        buscador, sala = html.index('role="search"'), html.index("data-muro")
        self.assertLess(buscador, sala)
        self.assertIn('class="sala completa"', html)
        self.assertLess(html.index('class="sugerencias"'), sala)
        self.assertNotIn("foto-portada", html)

    def test_ver_caja_en_la_estanteria(self):
        """«Ver en la estantería» anima solo la pantalla de quien consulta: no cambia el estado compartido."""
        led.apagar()  # el estado compartido vive en memoria y otras pruebas pueden haberlo dejado activo
        c = Caja.objects.first()
        r = self.client.get(reverse("acervo:estanteria"), {"caja": c.pk})
        self.assertContains(r, "estado-led-inicial")
        self.assertContains(r, '"local": true')
        self.assertFalse(led.estado_actual()["activo"])
        self.assertContains(self.client.get(reverse("acervo:caja", args=[c.pk])), f"?caja={c.pk}")

    def test_admin_requerido(self):
        privadas = ("acervo:calidad", "acervo:importar", "acervo:respaldos", "acervo:auditoria", "acervo:configuracion",
                    "acervo:panel_led", "acervo:panel_ia", "acervo:usuarios", "acervo:verificacion", "acervo:plantilla")
        for nombre in privadas:
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 302, nombre)
        self.client.force_login(self.admin)
        for nombre in privadas + ("acervo:exportar",):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200, nombre)
        for slug in ("fuid", "ccd", "atom", "json", "catalogo"):
            self.assertEqual(self.client.get(reverse("acervo:exportar_formato", args=[slug])).status_code, 200, slug)
        for slug in ("arquitectura", "diccionario", "analisis", "normativa", "led", "ia", "instalacion", "pruebas"):
            self.assertEqual(self.client.get(reverse("acervo:doc", args=[slug])).status_code, 200, slug)

    def test_reservado_oculto_al_publico(self):
        u = UnidadDescripcion.objects.get(nivel="unidad", titulo__startswith="Sumario")
        u.nivel_acceso = NivelAcceso.RESERVADA
        u.save()
        r = self.client.get(reverse("acervo:unidad", args=[u.pk]))
        self.assertContains(r, "Acceso restringido")
        self.assertNotContains(r, "contenido de prueba")
        r = self.client.get(reverse("acervo:buscar"), {"q": "abigeato"})
        self.assertNotContains(r, "Sumario por el delito")

    def test_consulta_publica_desactivada(self):
        cfg = Configuracion.actual()
        cfg.consulta_publica = False
        cfg.save()
        self.assertEqual(self.client.get(reverse("acervo:inicio")).status_code, 302)

    def test_bloqueo_por_intentos(self):
        for _ in range(6):
            r = self.client.post(reverse("acervo:ingresar"), {"usuario": "administrador", "clave": "mala"})
        self.assertContains(r, "Demasiados intentos")

    def test_iluminar_requiere_permiso(self):
        caja = Caja.objects.first()
        self.assertEqual(self.client.post(reverse("acervo:iluminar"), {"caja": caja.pk}).status_code, 403)
        self.client.force_login(self.admin)
        r = self.client.post(reverse("acervo:iluminar"), {"caja": caja.pk}, HTTP_X_REQUESTED_WITH="fetch")
        self.assertTrue(r.json()["activo"])

    def test_editar_y_auditar(self):
        self.client.force_login(self.admin)
        u = UnidadDescripcion.objects.get(nivel="unidad", titulo__startswith="Decreto")
        datos = {f: getattr(u, f) or "" for f in ("titulo", "nivel", "lengua_escritura", "reglas_normas", "estado",
                                                  "nivel_acceso", "disposicion_final", "soporte", "legajo",
                                                  "fecha_inicial_iso", "fecha_final_iso", "folio_inicial",
                                                  "folio_inicial_cara", "folio_final", "folio_final_cara")}
        codigo = u.codigo_referencia
        datos.update(padre=u.padre_id, caja=u.caja_id, titulo="Decreto # 07 corregido", conservacion="")
        r = self.client.post(reverse("acervo:unidad_editar", args=[u.pk]), datos)
        self.assertEqual(r.status_code, 302, getattr(r, "context", None) and r.context["form"].errors)
        u.refresh_from_db()
        self.assertEqual(u.titulo, "Decreto # 07 corregido")
        self.assertEqual(u.codigo_referencia, codigo, "sin cambio de caja ni legajo el código se conserva")
        self.assertEqual(u.actualizado_por, "administrador")
        self.assertTrue(EventoAuditoria.objects.filter(accion="edicion", usuario="administrador").exists())
        self.assertTrue(auditoria.verificar_cadena()["integra"])
