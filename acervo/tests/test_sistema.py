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
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from acervo.models import (Caja, Configuracion, Deposito, Estante, EventoAuditoria, Nivel, NivelAcceso,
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
        self.assertEqual(u.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-C0001-0001")
        self.assertEqual(u.caja.estante.numero, 2)
        self.assertEqual(u.productor, "Municipio de El Carmen de Viboral, Secretaría de Gobierno")
        self.assertEqual(u.padre.titulo, "Querellas de policía")
        self.assertEqual(u.padre.padre.titulo, "Secretaría de Gobierno")
        self.assertTrue(u.clasificacion_propuesta)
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
        if not MATRIZ.exists():
            self.skipTest("matriz real no incluida")
        inf = importar_matriz(MATRIZ)
        self.assertGreater(inf.creados, 1600)
        self.assertEqual(inf.estadisticas["cajas_sin_descripcion"], [22, 25, 27])
        self.assertEqual(Caja.objects.count(), 26)
        sin_caja = UnidadDescripcion.objects.filter(nivel=Nivel.UNIDAD, caja__isnull=True).count()
        self.assertEqual(sin_caja, 0)
        r, total, _ = busqueda.buscar("querella servidumbre", busqueda.Filtros(anio_desde=1910, anio_hasta=1910))
        self.assertGreaterEqual(total, 1)
        self.assertEqual(r[0].unidad.caja.numero, 1)
        # Plano de la foto: cinco estantes de 5 × 4; las cajas de los entrepaños 6 a 8 pasan al estante 3.
        self.assertEqual(Estante.objects.count(), 5)
        self.assertFalse(Estante.objects.exclude(entrepanos=5).exists())
        c29 = Caja.objects.get(numero=29)
        self.assertEqual((c29.estante.numero, c29.entrepano, c29.posicion), (3, 3, 1))
        self.assertIn("entrepaño 8", c29.notas)
        self.assertTrue(any(h["titulo"] == "Ubicación ajustada al plano del depósito" for h in inf.hallazgos))
        # Reimportar no duplica las cajas que el plano ya movió.
        importar_matriz(MATRIZ)
        self.assertEqual(Caja.objects.count(), 26)


class LedTests(TestCase):
    def setUp(self):
        dep = Deposito.objects.create(codigo="3", nombre="Depósito 3")
        self.e = Estante.objects.create(deposito=dep, numero=2, entrepanos=8, cajas_por_entrepano=4, leds_por_caja=3)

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
        c = Caja.objects.create(estante=self.e, entrepano=1, posicion=2, numero=2)
        r = led.iluminar(cfg, [{"caja": c, "estados": {"restringido"}}])
        self.assertIn("BLK 3 3 229 72 77 600", r["ordenes"])
        self.assertTrue(led.estado_actual()["activo"])
        led.apagar(cfg)
        self.assertFalse(led.estado_actual()["activo"])

    def test_animacion_conserva_orden_de_relevancia(self):
        """La vista de sala necesita saber cuál caja va primero (las claves numéricas se reordenan en JS)."""
        cfg = Configuracion.actual()
        cfg.led_driver = "simulador"
        cfg.save()
        c12 = Caja.objects.create(estante=self.e, entrepano=3, posicion=4, numero=12)
        c3 = Caja.objects.create(estante=self.e, entrepano=1, posicion=3, numero=3)
        led.iluminar(cfg, [{"caja": c12, "estados": set()}, {"caja": c3, "estados": set()}])
        estado = led.estado_actual()
        self.assertEqual(estado["cajas"][str(c12.pk)]["orden"], 0)
        self.assertEqual(estado["cajas"][str(c3.pk)]["orden"], 1)
        self.assertEqual(estado["cajas"][str(c12.pk)]["clave"], "ubicacion")
        self.assertGreater(estado["desde"], 0)
        led.apagar(cfg)
        self.assertEqual(led.estado_actual()["desde"], 0)

    def test_driver_serial_loopback(self):
        cfg = Configuracion.actual()
        cfg.led_driver, cfg.led_puerto = "serial", "loop://"
        cfg.save()
        self.assertEqual(led.obtener_driver(cfg).probar(), "PING")


class PlanoTests(TestCase):
    PLANO = {"depositos": [{"codigo": "3", "nombre": "Depósito 3", "estantes": [
        {"numero": n, "cara": "A", "entrepanos": 5, "cajas_por_entrepano": 4} for n in (1, 2, 3)]}]}

    def setUp(self):
        dep = Deposito.objects.create(codigo="3", nombre="Depósito 3")
        self.e2 = Estante.objects.create(deposito=dep, numero=2, entrepanos=8, cajas_por_entrepano=4)
        for numero, ent, pos in [(20, 5, 4), (21, 6, 1), (24, 6, 4), (29, 8, 1)]:
            Caja.objects.create(estante=self.e2, entrepano=ent, posicion=pos, numero=numero)

    def test_desborde_sigue_en_el_estante_siguiente(self):
        res = plano.aplicar(self.PLANO)
        self.assertEqual(res["estantes_creados"], 2)
        self.assertEqual([r["caja"] for r in res["reubicadas"]], [21, 24, 29])
        ubic = {c.numero: (c.estante.numero, c.entrepano, c.posicion) for c in Caja.objects.select_related("estante")}
        self.assertEqual(ubic, {20: (2, 5, 4), 21: (3, 1, 1), 24: (3, 1, 4), 29: (3, 3, 1)})
        self.e2.refresh_from_db()
        self.assertEqual(self.e2.entrepanos, 5)
        self.assertIn("Ubicación según la matriz: estante 2 cara A, entrepaño 6, posición 1", Caja.objects.get(numero=21).notas)
        # Una sola tira recorre la pared: el estante 2 empieza donde termina el 1.
        self.assertEqual(self.e2.led_inicio, 60)
        self.assertTrue(EventoAuditoria.objects.filter(accion="plano_deposito").exists())

    def test_idempotente_y_sin_choques(self):
        e3 = Estante.objects.create(deposito=self.e2.deposito, numero=3, entrepanos=5, cajas_por_entrepano=4)
        Caja.objects.create(estante=e3, entrepano=1, posicion=1, numero=99)  # ya ocupa el lugar de destino
        plano.aplicar(self.PLANO)
        self.assertEqual((Caja.objects.get(numero=21).entrepano, Caja.objects.get(numero=21).posicion), (1, 2))
        segunda = plano.aplicar(self.PLANO)
        self.assertEqual(segunda["reubicadas"], [])
        self.assertEqual(segunda["estantes_ajustados"], 0)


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

    def tearDown(self):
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
        self.assertIn("CO170-AN-AHCV-ALCALDIA-C0001-0001", textos)
        wb2 = load_workbook(io.BytesIO(exportador.ccd_xlsx(None)))
        self.assertIn("Querellas de policía", [c.value for f in wb2.active.iter_rows() for c in f])

    def test_atom_csv(self):
        texto = exportador.atom_csv(None).decode("utf-8-sig")
        cabecera = texto.splitlines()[0].split(",")
        self.assertEqual(cabecera[:4], ["legacyId", "parentId", "identifier", "title"])
        self.assertIn("Fonds", texto)
        self.assertIn("Item", texto)

    def test_json_y_catalogo(self):
        d = json.loads(exportador.json_completo())
        self.assertEqual(d["formato"], "cividata-acervo/1")
        self.assertEqual(len([u for u in d["unidades"] if u["nivel"] == "unidad"]), 4)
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
        for nombre in ("acervo:inicio", "acervo:buscar", "acervo:explorar", "acervo:estanteria", "acervo:docs"):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200, nombre)
        r = self.client.get(reverse("acervo:buscar"), {"q": "¿dónde están las querellas de 1910?"})
        self.assertContains(r, "Caja 1, entrepaño 1")
        # Vista de sala animada: escena, linterna y datos de ubicación de cada caja.
        self.assertContains(r, "data-escena")
        self.assertContains(r, 'class="haz"')
        self.assertContains(r, 'data-entrepano="1" data-posicion="1"')
        self.assertContains(r, "estado-led-inicial")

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
        for nombre in ("acervo:calidad", "acervo:importar", "acervo:respaldos", "acervo:auditoria", "acervo:configuracion",
                       "acervo:panel_led", "acervo:panel_ia"):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 302, nombre)
        self.client.force_login(self.admin)
        for nombre in ("acervo:calidad", "acervo:importar", "acervo:respaldos", "acervo:auditoria", "acervo:configuracion",
                       "acervo:panel_led", "acervo:panel_ia", "acervo:exportar"):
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
                                                  "nivel_acceso", "disposicion_final", "soporte")}
        datos.update(padre=u.padre_id, caja=u.caja_id, titulo="Decreto # 07 corregido", conservacion="")
        r = self.client.post(reverse("acervo:unidad_editar", args=[u.pk]), datos)
        self.assertEqual(r.status_code, 302, getattr(r, "context", None) and r.context["form"].errors)
        u.refresh_from_db()
        self.assertEqual(u.titulo, "Decreto # 07 corregido")
        self.assertTrue(EventoAuditoria.objects.filter(accion="edicion").exists())
        self.assertTrue(auditoria.verificar_cadena()["integra"])
