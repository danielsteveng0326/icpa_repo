"""Pruebas de consulta, seguimiento ambiental e incorporación segura del Excel."""
import json
import tempfile
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from openpyxl import load_workbook

from acervo import permisos
from acervo.models import (ArchivoVersion, Caja, Configuracion, EquivalenciaIndice, Instrumento, LoteImportacion,
                           MedicionAmbiental, Nivel, Termino, UnidadDescripcion)
from acervo.services import auditoria, instrumentos
from acervo.services.importador import importar_matriz
from acervo.tests.test_plantilla_y_migracion import llenar_plantilla
from acervo.tests.test_sistema import crear_matriz_minima


class ConsultaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = get_user_model().objects.create_superuser("archivista")
        cls.descriptor = get_user_model().objects.create_user("descriptor")
        permisos.asignar_rol(cls.descriptor, permisos.DESCRIPTOR)
        with tempfile.TemporaryDirectory(dir=settings.INSTANCIA_DIR / "tmp") as tmp:
            ruta = Path(tmp) / "matriz_fondo_alcaldia.xlsx"
            crear_matriz_minima(ruta)
            importar_matriz(ruta)
        cls.u = UnidadDescripcion.objects.get(nivel=Nivel.UNIDAD, titulo__startswith="Querella")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=settings.INSTANCIA_DIR / "tmp")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.enterContext(self.settings(MEDIA_ROOT=self.tmp / "media", SGD_RESPALDOS_DIR=self.tmp / "respaldos"))

    def test_ficha_y_caja_protegen_el_contenido(self):
        self.u.organizacion = ""
        self.u.datos_sensibles = True
        self.u.alcance_contenido = "Contenido exclusivamente en sala"
        self.u.save()
        self.u.padre.organizacion = "Orden cronológico de la serie"
        self.u.padre.save()
        self.assertContains(self.client.get("/bienvenida/"), "Alcaldía de El Carmen de Viboral")
        csv = self.client.get(reverse("acervo:unidad_csv", args=[self.u.pk])).content.decode("utf-8-sig")
        self.assertIn("Alcaldía de El Carmen de Viboral", csv)
        self.assertNotIn(self.u.alcance_contenido, csv)
        url = reverse("acervo:caja", args=[self.u.caja_id])
        for enlace in (self.u.get_absolute_url(), url):
            r = self.client.get(enlace)
            self.assertNotContains(r, self.u.alcance_contenido)
            self.assertContains(r, "Vallejuelo")
        self.client.force_login(self.descriptor)
        self.assertContains(self.client.get(url), self.u.alcance_contenido)
        self.assertContains(self.client.get(self.u.get_absolute_url()), self.u.padre.organizacion)
        self.assertContains(self.client.get(reverse("acervo:verificacion")), "Recorrido digital")

    def test_banco_consulta_y_gestion(self):
        instrumentos.sembrar()
        instrumentos.cargar_vigentes()
        termino = Termino.objects.filter(instrumento__modulo="banter").exclude(definicion="").first()
        termino.definicion = "Significado " * 30 + "texto final de la definición"
        termino.save()
        r = self.client.get(reverse("acervo:banco"), {"q": "texto final"})
        self.assertContains(r, "texto final de la definición")
        self.assertNotContains(r, "Editar")
        self.assertEqual(self.client.get(reverse("acervo:banter")).status_code, 302)
        termino.validado = False
        termino.save()
        self.assertNotContains(self.client.get(reverse("acervo:banco")), "texto final de la definición")
        cfg = Configuracion.actual()
        cfg.consulta_publica = False
        cfg.save()
        self.assertEqual(self.client.get(reverse("acervo:banco")).status_code, 302)

    def test_equivalencias_cuentan_unidades_distintas_y_conservan_original(self):
        self.u.temas = "Junta caminos / Junta de caminos"
        self.u.save()
        segunda = UnidadDescripcion.objects.get(nivel=Nivel.UNIDAD, titulo__startswith="Sumario")
        segunda.temas = "Junta caminos"
        segunda.save()
        url = reverse("acervo:equivalencias")
        datos = {"tipo": "tema", "variante": "Junta caminos", "autorizada": "Junta de Caminos"}
        self.client.force_login(self.descriptor)
        self.assertEqual(self.client.post(url, datos).status_code, 302)
        self.assertFalse(EquivalenciaIndice.objects.exists())
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(url, datos).status_code, 302)
        self.client.logout()
        entradas = self.client.get("/indices/temas/?letra=j").context["entradas"]
        self.assertEqual([(e["nombre"], e["n"]) for e in entradas], [("Junta de Caminos", 2)])
        for clave in ("junta caminos", "junta de caminos"):
            r = self.client.get("/buscar/", {"f_tema": clave})
            self.assertContains(r, segunda.titulo)
        segunda.refresh_from_db()
        self.assertEqual(segunda.temas, "Junta caminos")

    def test_originales_publicacion_y_paquete(self):
        self.client.force_login(self.admin)
        r = self.client.post(reverse("acervo:instrumento_nuevo"), {
            "codigo": "DOC.01", "nombre": "Reseña del fondo", "tipo": "otro", "modulo": "historia",
            "estado": "vigente", "publico": "on", "fecha_copia": "2026-12-12",
            "archivo": SimpleUploadedFile("historia.xml", b"<historia/>")})
        self.assertEqual(r.status_code, 302)
        i = Instrumento.objects.get(codigo="DOC.01")
        v = i.vigente
        self.assertEqual(str(v.fecha_copia), "2026-12-12")
        url = reverse("acervo:original", args=[v.pk])
        self.client.post(url, {"archivo": SimpleUploadedFile("anexo.xhtml", b"<html/>"), "fecha_copia": "2026-12-14"})
        adj = ArchivoVersion.objects.get(version=v)
        self.assertTrue(Path(adj.archivo.path).is_file())
        catalogo = self.tmp / "catalogo.json"
        datos = instrumentos.incluir_en_paquete(i, ruta=catalogo)
        self.assertEqual(datos["versiones"][0]["originales"][0]["fecha_copia"], "2026-12-14")
        self.client.logout()
        self.assertContains(self.client.get("/bienvenida/"), "Historia institucional")
        descarga = reverse("acervo:original_descargar", args=[adj.pk])
        r = self.client.get(descarga)
        self.assertEqual(b"".join(r.streaming_content), b"<html/>")
        i.publico = False
        i.save()
        self.assertEqual(self.client.get(descarga).status_code, 404)
        self.assertNotContains(self.client.get("/bienvenida/"), "Reseña del fondo")

    def test_mediciones_historial_y_excel_interno(self):
        url = reverse("acervo:medicion")
        excel = reverse("acervo:exportar_mediciones")
        self.assertEqual(self.client.get(excel).status_code, 302)
        self.client.force_login(self.descriptor)
        datos = {"fecha": "2026-12-10", "hora": "09:30", "ubicacion": "Sala norte", "temperatura": "21.5",
                 "humedad": "101", "responsable": "Equipo", "observaciones": "=1+1"}
        self.assertEqual(self.client.post(url, datos).status_code, 200)
        self.assertEqual(MedicionAmbiental.objects.count(), 0)
        datos["humedad"] = "63.4"
        self.assertEqual(self.client.post(url, datos).status_code, 302)
        primero = MedicionAmbiental.objects.get()
        corregir = reverse("acervo:corregir_medicion", args=[primero.pk])
        self.client.post(corregir, {**datos, "humedad": "62", "motivo": "Revisión del equipo"})
        self.assertEqual(MedicionAmbiental.objects.count(), 2)
        self.assertEqual(self.client.get(corregir).status_code, 404)
        self.assertContains(self.client.get("/conservacion/"), "Sala norte")
        for filtro, total in [({}, 2), ({"historial": "on"}, 3), ({"desde": "2026-12-11"}, 1)]:
            wb = load_workbook(BytesIO(self.client.get(excel, filtro).content))
            self.assertEqual(wb.active.max_row, total)
            if total > 1:
                self.assertEqual(wb.active["H2"].data_type, "s")
                self.assertEqual(wb.active["F2"].value, 62)
                self.assertEqual(wb.active["P2"].value, "Alcaldía de El Carmen de Viboral")
        self.client.logout()
        r = self.client.get("/conservacion/?historial=on")
        self.assertNotContains(r, "Sala norte")
        self.assertNotContains(r, "Exportar a Excel")
        self.assertTrue(auditoria.verificar_cadena()["integra"])

    def _revision(self):
        self.client.force_login(self.admin)
        ruta = self.tmp / "plantilla.xlsx"
        nueva = {"TÍTULO": "Oficio de educación", "CAJA": 1, "LEGAJO": 1, "FECHA INICIAL": "1910"}
        llenar_plantilla(ruta, "MISCELÁNEO", [
            nueva, {**nueva, "TÍTULO": self.u.titulo, "FECHA INICIAL": "1910-02-03", "FOLIO INICIAL": 3},
            {**nueva, "TÍTULO": "Otra unidad", "CÓDIGO ANTERIOR": self.u.codigo_referencia},
            {**nueva, "TÍTULO": ""}, {**nueva, "TÍTULO": "Omitido"},
            {**nueva, "TÍTULO": "Repetido"}, {**nueva, "TÍTULO": "Repetido"}])
        r = self.client.post("/importar/", {"archivo": SimpleUploadedFile(ruta.name, ruta.read_bytes())})
        self.assertContains(r, "Vista previa")
        self.assertEqual(r.context["revision"]["resumen"], {"Nueva": 2, "Posible duplicado": 3,
                                                            "Error": 1, "Conflicto": 1})
        return r.context["revision"]["token"]

    def test_revision_seleccion_y_proteccion_del_catalogo(self):
        antes = list(UnidadDescripcion.objects.filter(nivel="unidad").values().order_by("id"))
        cajas = list(Caja.objects.values().order_by("id"))
        lotes = LoteImportacion.objects.count()
        token = self._revision()
        self.assertEqual(LoteImportacion.objects.count(), lotes)
        self.assertFalse(self.client.get("/importar/").context["form"]["reemplazar"].value())
        r = self.client.post("/importar/", {"token": token, "fila": [11]})
        self.assertContains(r, "Se importó 1 unidad")
        self.assertEqual(len(list((self.tmp / "respaldos").glob("*.zip"))), 1)
        self.assertEqual(list(Caja.objects.values().order_by("id")), cajas)
        self.assertEqual(list(UnidadDescripcion.objects.filter(nivel="unidad").exclude(
            titulo="Oficio de educación").values().order_by("id")), antes)
        self.client.post("/importar/", {"token": token, "fila": [11]})
        self.assertEqual(LoteImportacion.objects.count(), lotes + 1)
        self.assertTrue(auditoria.verificar_cadena()["integra"])

    def test_retomar_plantilla_solo_con_las_filas_pendientes(self):
        token = self._revision()
        ruta = self.tmp / "plantilla.xlsx"
        self.client.post("/importar/", {"token": token, "fila": [11]})
        UnidadDescripcion.objects.filter(titulo="Oficio de educación").update(titulo="Título corregido")
        def retomar():
            r = self.client.post("/importar/", {"archivo": SimpleUploadedFile(ruta.name, ruta.read_bytes())})
            return r.context["revision"]
        segunda = retomar()
        self.assertEqual(segunda["resumen"]["Nueva"], 1)
        self.assertEqual(segunda["filas"][0]["estado"], "Ya importada")
        self.client.post("/importar/", {"token": segunda["token"], "fila": [15]})
        ultima = retomar()
        self.assertEqual(ultima["resumen"]["Ya importada"], 2)
        self.assertFalse(ultima["nuevas"])
        self.client.post("/importar/", {"token": ultima["token"], "cancelar": "1"})
        self.assertEqual(UnidadDescripcion.objects.filter(titulo="Omitido").count(), 1)
        self.assertFalse(UnidadDescripcion.objects.filter(titulo="Oficio de educación").exists())

    def test_fecha_final_anterior_a_la_inicial(self):
        ruta = self.tmp / "fechas.xlsx"
        llenar_plantilla(ruta, "MISCELÁNEO", [
            {"TÍTULO": "Acta", "CAJA": 1, "LEGAJO": 1, "FECHA INICIAL": "1910", "FECHA FINAL": "1901"}])
        revision = importar_matriz(ruta, reemplazar=False, vista_previa=True)
        self.assertEqual(revision[0]["estado"], "Error")
        self.assertIn("anterior", revision[0]["detalle"])

    def test_manipulacion_y_fallo_antes_de_confirmar(self):
        lotes = LoteImportacion.objects.count()
        token = self._revision()
        self.client.post("/importar/", {"token": token + "x", "fila": [11]})
        self.client.post("/importar/", {"token": token, "fila": [12]})
        with patch("acervo.views.respaldo.crear_respaldo", side_effect=OSError("Sin espacio")):
            self.client.post("/importar/", {"token": self._revision(), "fila": [11]})
        self.assertEqual(LoteImportacion.objects.count(), lotes)

    def test_error_al_aplicar_tca_revierte_toda_la_carga(self):
        token = self._revision()
        with patch("acervo.services.importador.tca_srv.aplicar", side_effect=ValueError("fallo de acceso")):
            self.client.post("/importar/", {"token": token, "fila": [11]})
        self.assertFalse(UnidadDescripcion.objects.filter(titulo="Oficio de educación").exists())

    def test_reemplazo_requiere_confirmacion_y_revision_solo_administrador(self):
        url = reverse("acervo:revision_banter")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.admin)
        ruta_informe = self.tmp / "informe.json"
        with patch("acervo.vistas_instrumentos.RUTA_REVISION", ruta_informe):
            self.assertContains(self.client.get(url), "no contiene una comparación válida")
            ruta_informe.write_text(json.dumps({"rutas": [[1, "SERIE DE PRUEBA", "Pendiente"]],
                                               "acceso": [[2, "Acceso de prueba", "Revisar"]]}), encoding="utf-8")
            respuesta = self.client.get(url)
            self.assertContains(respuesta, "SERIE DE PRUEBA")
            self.assertContains(respuesta, "Acceso de prueba")
            ruta_informe.write_text('{"rutas": [[]]}', encoding="utf-8")
            self.assertContains(self.client.get(url), "no contiene una comparación válida")
        ruta = self.tmp / "matriz_fondo_alcaldia.xlsx"
        crear_matriz_minima(ruta)
        r = self.client.post("/importar/", {"archivo": SimpleUploadedFile(ruta.name, ruta.read_bytes()),
                                           "reemplazar": "on"})
        self.assertContains(r, "Confirmar reemplazo")
        lotes = LoteImportacion.objects.count()
        token = r.context["revision"]["token"]
        self.client.post("/importar/", {"token": token})
        self.assertEqual(LoteImportacion.objects.count(), lotes)
        self.client.post("/importar/", {"token": token, "confirmacion": "REEMPLAZAR"})
        self.assertEqual(LoteImportacion.objects.count(), lotes + 1)

    def test_cambio_entre_revision_y_confirmacion(self):
        token = self._revision()
        self.u.titulo = "Oficio de educación"
        self.u.fecha_inicial_iso = self.u.fecha_final_iso = "1910"
        self.u.folio_inicial = self.u.folio_final = None
        self.u.folios_rango = ""
        self.u.save()
        r = self.client.post("/importar/", {"token": token, "fila": [11]})
        self.assertContains(r, "coincidencias")
        self.assertEqual(UnidadDescripcion.objects.filter(titulo=self.u.titulo).count(), 1)
