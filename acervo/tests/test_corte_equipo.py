"""Corte del equipo del 2026-11-30: instructivos INS.03 (BANTER) e INS.05 (TCA), cuadro y versión pública."""
import io
import re
import shutil
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from acervo.models import EventoAuditoria, Instrumento, Nivel, Termino, UnidadDescripcion
from acervo.services import banter, ccd, exportador, instructivos, instrumentos, sensibles, tca
from acervo.services.importador import importar_matriz
from acervo.tests.test_sistema import crear_matriz_minima

DATOS = Path(settings.BASE_DIR) / "datos" / "instrumentos"
INS03 = DATOS / "INS.03_BANTER_v1.docx"
INS05 = DATOS / "INS.05_TCA_v1.docx"
MATRIZ = Path(settings.BASE_DIR) / "datos" / "matriz_fondo_alcaldia.xlsx"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def tca_modificada(cambios: dict[str, str]) -> bytes:
    """Copia del INS.05 con la clasificación de algunas filas cambiada: {«QUERELLAS»: «Pública»}."""
    salida = io.BytesIO()
    with zipfile.ZipFile(INS05) as origen, zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as destino:
        for info in origen.infolist():
            datos = origen.read(info.filename)
            if info.filename == "word/document.xml":
                for _, (prefijo, uri) in ET.iterparse(io.BytesIO(datos), events=["start-ns"]):
                    ET.register_namespace(prefijo, uri)
                raiz = ET.fromstring(datos)
                for fila in raiz.iter(W + "tr"):
                    celdas = [" ".join(t.text or "" for t in c.iter(W + "t")).strip() for c in fila.iter(W + "tc")]
                    for nombre, nuevo in cambios.items():
                        if len(celdas) >= 4 and celdas[2].strip(" .").upper() == nombre:
                            ultima = list(fila.iter(W + "tc"))[-1]
                            textos = list(ultima.iter(W + "t"))
                            textos[0].text = nuevo
                            for t in textos[1:]:
                                t.text = ""
                datos = ET.tostring(raiz, encoding="UTF-8", xml_declaration=True)
            destino.writestr(info, datos)
    return salida.getvalue()


class LectorDeInstructivosTests(SimpleTestCase):
    def test_banter_ins03(self):
        ins = instructivos.leer(INS03)
        self.assertEqual((ins.tipo, ins.codigo, ins.version), ("banter", "INS.03", "1"))
        self.assertEqual(len(ins.filas), 60)
        primera = ins.filas[0]
        self.assertEqual((primera["no"], primera["serie"], primera["subserie"]), ("1", "ACTAS", "ACTAS DE CONCILIACIÓN"))
        self.assertTrue(primera["definicion"])
        captura = next(f for f in ins.filas if f["unidad"] == "BOLETAS DE CAPTURA")
        self.assertEqual((captura["serie"], captura["subserie"]), ("PROCESOS POLICIVOS", "PROCESOS"))

    def test_tca_ins05(self):
        ins = instructivos.leer(INS05)
        self.assertEqual((ins.tipo, ins.codigo), ("tca", "INS.05"))
        self.assertEqual(len(ins.filas), 60)
        clasificadas = [f["no"] for f in ins.filas if instructivos.acceso_de(f["clasificacion"]) == "clasificada"]
        self.assertEqual(clasificadas, ["45", "47", "48", "52", "54", "59"])

    def test_documento_sin_tabla(self):
        tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        try:
            ruta = tmp / "otro.docx"
            with zipfile.ZipFile(ruta, "w") as z:
                z.writestr("word/document.xml", f'<w:document xmlns:w="{W[1:-1]}"><w:body><w:p><w:r><w:t>Hola</w:t>'
                                                '</w:r></w:p></w:body></w:document>')
            with self.assertRaises(ValueError):
                instructivos.leer(ruta)
            (tmp / "no.docx").write_text("no es un zip", encoding="utf-8")
            with self.assertRaises(ValueError):
                instructivos.leer(tmp / "no.docx")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class ConInstrumentos(TestCase):
    """Instrumentos del catálogo, BANTER y TCA cargados, y la matriz mínima importada."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        self.media = self.settings(MEDIA_ROOT=self.tmp / "media")
        self.media.enable()
        instrumentos.sembrar(usuario="prueba")
        instrumentos.cargar_vigentes(usuario="prueba")
        ruta = self.tmp / "matriz_fondo_alcaldia.xlsx"
        crear_matriz_minima(ruta)
        importar_matriz(ruta, usuario="prueba")
        User = get_user_model()
        self.dev = User.objects.create_superuser("desarrollador", "", "Clave-de-prueba-2026")
        self.descriptor = User.objects.create_user("pfranco", "", "Clave-de-prueba-2026")
        self.descriptor.groups.add(Group.objects.get_or_create(name="Descriptor")[0])
        self.querella = UnidadDescripcion.objects.get(nivel=Nivel.UNIDAD, titulo__startswith="Querella")

    def tearDown(self):
        self.media.disable()
        shutil.rmtree(self.tmp, ignore_errors=True)


class BanterYCuadroTests(ConInstrumentos):
    def test_arbol_del_equipo(self):
        arbol = banter.arbol()
        hojas = [f for f in arbol if f["hoja"]]
        self.assertEqual(len(hojas), 60)
        self.assertEqual(len(arbol), 82)
        self.assertTrue(all(f["t"].validado and f["t"].instrumento.codigo == "INS.03" for f in arbol))
        captura = Termino.objects.get(termino="BOLETAS DE CAPTURA")
        self.assertEqual(captura.ruta, "PROCESOS POLICIVOS › PROCESOS › BOLETAS DE CAPTURA")
        self.assertEqual(captura.orden, 45)
        self.assertTrue(captura.fuente.startswith("INS.03 v1"))
        # Dos «AUTORIZACIONES Y PERMISOS» en subseries distintas: no chocan.
        self.assertEqual(Termino.objects.filter(termino="AUTORIZACIONES Y PERMISOS").count(), 2)
        self.assertTrue(EventoAuditoria.objects.filter(accion="banter", descripcion__contains="INS.03 v1").exists())

    def test_cuadro_con_series_y_subseries_del_equipo(self):
        self.assertEqual((self.querella.padre.nivel, self.querella.padre.titulo), (Nivel.SUBSERIE, "QUERELLAS"))
        self.assertEqual(self.querella.padre.padre.titulo, "PROCESOS POLICIVOS")
        sumario = UnidadDescripcion.objects.get(nivel=Nivel.UNIDAD, titulo__startswith="Sumario")
        self.assertEqual((sumario.padre.nivel, sumario.padre.titulo), (Nivel.SERIE, "SUMARIOS"),
                         "SUMARIOS › SUMARIOS: la subserie con el nombre de la serie no se repite")
        acta = UnidadDescripcion.objects.get(nivel=Nivel.UNIDAD, titulo__startswith="Acta")
        self.assertEqual(acta.padre.titulo, "ACTAS")
        self.assertTrue(any(a["tipo"] == "serie_sin_subserie" for a in acta.alertas_calidad))
        # El orden de las series en el cuadro sigue el «No» del BANTER.
        mis = UnidadDescripcion.objects.get(nivel=Nivel.SUBSECCION, sigla="MIS")
        self.assertEqual([s.titulo for s in mis.hijos.order_by("orden")],
                         ["ACTAS", "ACTOS ADMINISTRATIVOS", "PROCESOS POLICIVOS", "SUMARIOS"])

    def test_conteo_y_exportes_del_banter(self):
        conteo = banter.unidades_por_termino()
        querellas = Termino.objects.get(termino="QUERELLAS")
        self.assertEqual(conteo[querellas.pk], 1)
        self.assertEqual(conteo[Termino.objects.get(termino="PROCESOS POLICIVOS", padre=None).pk], 1)
        from openpyxl import load_workbook

        wb = load_workbook(io.BytesIO(banter.xlsx()))
        valores = [c.value for f in wb["BANTER"].iter_rows() for c in f if c.value is not None]
        self.assertIn("UNIDAD DOCUMENTAL", valores)
        self.assertIn("BOLETAS DE CAPTURA", valores)
        self.assertIn("Clasificada", valores)
        # La página del BANTER muestra el árbol y el instructivo vigente.
        self.client.force_login(self.descriptor)
        r = self.client.get(reverse("acervo:banter"))
        self.assertContains(r, "Instructivo vigente: INS.03 v1")
        self.assertContains(r, "BOLETAS DE CAPTURA")

    def test_reclasificar_con_una_categoria_nueva_del_banter(self):
        from acervo.services.importador import Clasificacion

        mis = UnidadDescripcion.objects.get(nivel=Nivel.SUBSECCION, sigla="MIS")
        sin = ccd.nodo_para(mis, Clasificacion("Documentos sin serie asignada (revisar)", asignada=False), {})
        alerta = [{"tipo": "serie_sin_asignar", "texto": "Sin categoría"}]
        u = UnidadDescripcion.objects.create(padre=sin, nivel=Nivel.UNIDAD, clasificacion_propuesta=True,
                                             titulo="Juicio ejecutivo por jurisdicción coactiva", alertas_calidad=alerta)
        validada = UnidadDescripcion.objects.create(padre=sin, nivel=Nivel.UNIDAD, clasificacion_propuesta=False,
                                                    titulo="Juicio ejecutivo de prueba")
        ins = Instrumento.objects.get(codigo="INS.03")
        serie = Termino.objects.create(tipo="serie", termino="JUICIOS", instrumento=ins, orden=61)
        Termino.objects.create(tipo="serie", termino="JUICIOS EJECUTIVOS", padre=serie, instrumento=ins, orden=61)
        res = ccd.reclasificar(usuario="prueba")
        u.refresh_from_db()
        self.assertEqual((u.padre.titulo, u.padre.padre.titulo), ("JUICIOS EJECUTIVOS", "JUICIOS"))
        self.assertFalse(any(a["tipo"] == "serie_sin_asignar" for a in u.alertas_calidad))
        self.assertEqual(res["movidas"], 1)
        validada.refresh_from_db()
        self.assertEqual(validada.padre_id, sin.pk, "lo validado por el archivista no se mueve")
        self.assertTrue(EventoAuditoria.objects.filter(accion="clasificacion").exists())

    def test_proponer_no_duplica_el_arbol(self):
        banter.proponer(usuario="prueba")
        self.assertFalse(Termino.objects.filter(padre=None, termino="QUERELLAS").exists())

    def test_cobertura_de_la_clasificacion_en_el_corte(self):
        if not MATRIZ.exists():
            self.skipTest("matriz real no incluida")
        from openpyxl import load_workbook

        ws = load_workbook(MATRIZ, read_only=True, data_only=True)["UNIDAD DOCUMENTAL"]
        titulos = [str(f[4]).strip() for f in ws.iter_rows(min_row=10, values_only=True) if f[4] and str(f[4]).strip()]
        clasificar = ccd.clasificador()
        asignadas = sum(1 for t in titulos if clasificar(t).asignada)
        self.assertEqual(len(titulos), 2031)
        self.assertGreaterEqual(asignadas / len(titulos), 0.90)


class TcaVersionPublicaTests(ConInstrumentos):
    def test_lo_clasificado_queda_en_version_publica(self):
        q = self.querella
        self.assertTrue(q.datos_sensibles)
        self.assertEqual(q.origen_sensible, "tca")
        self.assertIn("TCA INS.05 v1", q.motivo_sensible)
        self.assertIn("Ley 1712 de 2014, art. 18", q.motivo_sensible)
        decreto = UnidadDescripcion.objects.get(nivel=Nivel.UNIDAD, titulo__startswith="Decreto")
        self.assertFalse(decreto.datos_sensibles)
        # Consulta libre: sin nombres y con el aviso de la TCA.
        r = self.client.get(reverse("acervo:unidad", args=[q.pk]))
        self.assertContains(r, "Versión pública según la tabla de control de acceso")
        self.assertNotContains(r, "contenido de prueba")

    def test_excepcion_del_archivista(self):
        self.client.force_login(self.descriptor)
        url = reverse("acervo:unidad_sensible", args=[self.querella.pk])
        self.client.post(url, {"marcar": "0", "motivo": ""})
        self.querella.refresh_from_db()
        self.assertTrue(self.querella.datos_sensibles, "sin motivo no se quita la marca de la TCA")
        self.client.post(url, {"marcar": "0", "motivo": "La querella no nombra a menores ni a víctimas"})
        self.querella.refresh_from_db()
        self.assertEqual((self.querella.datos_sensibles, self.querella.origen_sensible), (False, "excepcion"))
        self.assertIn("no nombra", self.querella.motivo_sensible)
        tca.aplicar(usuario="prueba")
        self.querella.refresh_from_db()
        self.assertFalse(self.querella.datos_sensibles, "la TCA respeta la excepción")
        self.assertTrue(EventoAuditoria.objects.filter(descripcion__startswith="Excepción a la TCA").exists())

    def test_marca_del_archivista_no_la_toca_la_tca(self):
        decreto = UnidadDescripcion.objects.get(nivel=Nivel.UNIDAD, titulo__startswith="Decreto")
        sensibles.marcar(decreto, True, "Menor de edad", usuario="prueba")
        tca.aplicar(usuario="prueba")
        decreto.refresh_from_db()
        self.assertEqual((decreto.datos_sensibles, decreto.origen_sensible), (True, "archivista"))

    def test_version_nueva_de_la_tca_actualiza_el_sistema(self):
        ins = Instrumento.objects.get(codigo="INS.05")
        archivo = SimpleUploadedFile("INS.05_TCA_v2.docx", tca_modificada({"QUERELLAS": "Pública"}))
        v2 = instrumentos.nueva_version(ins, archivo, "2", cambios="Querellas pasan a públicas", usuario="prueba")
        self.assertFalse(ins.versiones.get(numero="1").vigente)
        res = instrumentos.actualizar_modulo(v2, usuario="prueba")
        self.assertEqual(res["aplicacion"]["quitadas"], 1)
        self.querella.refresh_from_db()
        self.assertFalse(self.querella.datos_sensibles)
        self.assertEqual(Termino.objects.get(termino="QUERELLAS").acceso, "publico")
        self.assertEqual(tca.referencia(), "TCA INS.05 v2")

    def test_exporte_de_la_tca_del_equipo(self):
        from openpyxl import load_workbook

        wb = load_workbook(io.BytesIO(exportador.tca_xlsx(None)))
        self.assertEqual(wb.sheetnames, ["TCA", "Resumen por serie", "Unidades en versión pública"])
        valores = [c.value for f in wb["TCA"].iter_rows() for c in f if c.value is not None]
        self.assertIn("TCA INS.05 v1", valores)
        self.assertIn("SUBSERIE / UNIDAD DOCUMENTAL", valores)
        fila = next(f for f in wb["TCA"].iter_rows(values_only=True) if f[2] == "QUERELLAS")
        self.assertEqual(fila[3:7], ("Clasificada", "Ley 1712 de 2014, art. 18", 1, 1))
        publicas = [c.value for f in wb["Unidades en versión pública"].iter_rows() for c in f]
        self.assertIn("Subserie clasificada en la TCA", publicas)


class ImportadorDelCorteTests(SimpleTestCase):
    def test_codigo_con_tilde_y_bis(self):
        from acervo.services.importador import RE_CODIGO_EQUIPO

        m = RE_CODIGO_EQUIPO.search("CO170-AN-AHCV-TESORERÍA-C0001-0001")
        self.assertEqual((m["fondo"], m["caja"], m["leg"]), ("TESORERÍA", "0001", "0001"))
        m = RE_CODIGO_EQUIPO.search("CO170-AN-AHCV-JUZGADO-C0003-0122bis")
        self.assertEqual((m["caja"], m["leg"]), ("0003", "0122"))
        self.assertTrue(re.search(r"\d", "0.0"))
