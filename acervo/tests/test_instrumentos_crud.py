"""Instrumentos archivísticos: alta con su documento, una carpeta por instrumento, versiones, anulación, consulta
pública, paquete de instalación y actualización del BANTER y la TCA."""
import json
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from acervo import permisos
from acervo.models import EventoAuditoria, Instrumento, Termino, UnidadDescripcion, VersionInstrumento
from acervo.services import instrumentos

PDF = b"%PDF-1.4\n% prueba\n"
DATOS = Path(settings.BASE_DIR) / "datos" / "instrumentos"


class ConInstrumentos(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        self.media = self.settings(MEDIA_ROOT=self.tmp / "media")
        self.media.enable()
        User = get_user_model()
        self.dev = User.objects.create_superuser("desarrollador", "", "Clave-de-prueba-2026")
        self.admin = User.objects.create_user("archivista", "", "Clave-de-prueba-2026")
        permisos.asignar_rol(self.admin, permisos.ADMINISTRADOR)
        self.desc = User.objects.create_user("pfranco", "", "Clave-de-prueba-2026")
        permisos.asignar_rol(self.desc, permisos.DESCRIPTOR)

    def tearDown(self):
        self.media.disable()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _nuevo(self, archivo=None, **extra):
        datos = {"codigo": "INS.06", "nombre": "Instructivo de préstamo documental", "tipo": "instructivo",
                 "objetivo": "Regular el préstamo.", "normativa": "Acuerdo AGN 001 de 2024", "modulo": "",
                 "responsable": "Equipo de archivo", "estado": "vigente", "publico": "on", "numero": "1",
                 "fecha_documento": "2026-12-10", "cambios": "Primera versión.",
                 "archivo": archivo or SimpleUploadedFile("prestamo.pdf", PDF, content_type="application/pdf"),
                 **extra}
        return self.client.post(reverse("acervo:instrumento_nuevo"), {k: v for k, v in datos.items() if v is not None})

    def _version(self, ins, numero, nombre="prestamo.pdf", **extra):
        return self.client.post(reverse("acervo:instrumento_version", args=[ins.pk]), {
            "numero": numero, "archivo": SimpleUploadedFile(nombre, PDF, content_type="application/pdf"),
            "fecha_documento": "2026-12-11", "cambios": f"Versión {numero}", "vigente": "on", **extra})


class AltaConDocumentoTests(ConInstrumentos):
    def test_se_crea_con_su_documento_en_su_carpeta(self):
        self.client.force_login(self.admin)
        r = self._nuevo()
        ins = Instrumento.objects.get(codigo="INS.06")
        self.assertRedirects(r, reverse("acervo:instrumento", args=[ins.pk]), fetch_redirect_response=False)
        v = ins.vigente
        self.assertEqual((v.numero, v.archivo.name), ("1", "instrumentos/INS.06/INS.06_v1.pdf"))
        self.assertTrue((self.tmp / "media" / "instrumentos" / "INS.06" / "INS.06_v1.pdf").exists())
        self.assertEqual(len(v.sha256), 64)
        self.assertTrue(EventoAuditoria.objects.filter(descripcion__startswith="Registró el instrumento INS.06").exists())
        ficha = self.client.get(reverse("acervo:instrumento", args=[ins.pk]))
        self.assertContains(ficha, "Carpeta en el servidor")
        self.assertContains(ficha, str(Path("instrumentos") / "INS.06"))

    def test_el_documento_es_obligatorio_y_el_codigo_se_sugiere(self):
        self.client.force_login(self.admin)
        instrumentos.sembrar()
        r = self.client.get(reverse("acervo:instrumento_nuevo"))
        self.assertContains(r, 'value="INS.06"', msg_prefix="con INS.03 e INS.05 se sugiere INS.06")
        self.assertContains(r, "2. Documento")
        r = self.client.post(reverse("acervo:instrumento_nuevo"), {"codigo": "INS.06", "nombre": "Sin documento",
                                                                   "tipo": "instructivo", "estado": "vigente"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Instrumento.objects.filter(codigo="INS.06").exists())
        r = self._nuevo(codigo="INS 06")
        self.assertEqual(r.status_code, 200, "el código nombra la carpeta: sin espacios ni tildes")
        self.assertFalse(Instrumento.objects.filter(nombre="Instructivo de préstamo documental").exists())

    def test_el_encabezado_del_docx_completa_los_datos(self):
        self.client.force_login(self.admin)
        docx = SimpleUploadedFile("BANTER.docx", (DATOS / "INS.03_BANTER_v1.docx").read_bytes())
        self._nuevo(archivo=docx, codigo="", nombre="", numero="", tipo="banter")
        ins = Instrumento.objects.get(codigo="INS.03")
        self.assertIn("BANCO TERMINOL", ins.nombre)
        self.assertEqual(ins.vigente.archivo.name, "instrumentos/INS.03/INS.03_v1.docx")
        otro = SimpleUploadedFile("TCA.docx", (DATOS / "INS.05_TCA_v1.docx").read_bytes())
        r = self._nuevo(archivo=otro, codigo="INS.09", nombre="Otro", follow=None)
        r = self.client.get(reverse("acervo:instrumento", args=[Instrumento.objects.get(codigo="INS.09").pk]))
        self.assertContains(r, "El encabezado del documento dice «INS.05»")

    def test_el_codigo_no_cambia_al_editar(self):
        self.client.force_login(self.admin)
        self._nuevo()
        ins = Instrumento.objects.get(codigo="INS.06")
        self.client.post(reverse("acervo:instrumento_editar", args=[ins.pk]), {
            "codigo": "OTRO", "nombre": "Préstamo y consulta", "tipo": "instructivo", "estado": "vigente"})
        ins.refresh_from_db()
        self.assertEqual((ins.codigo, ins.nombre), ("INS.06", "Préstamo y consulta"))


class VersionesTests(ConInstrumentos):
    def test_version_nueva_vigente_y_anular(self):
        self.client.force_login(self.admin)
        self._nuevo()
        ins = Instrumento.objects.get(codigo="INS.06")
        self._version(ins, "")  # vacío: la siguiente
        v1, v2 = ins.versiones.get(numero="1"), ins.versiones.get(numero="2")
        self.assertEqual((v1.vigente, v2.vigente), (False, True))
        self.assertEqual(v2.archivo.name, "instrumentos/INS.06/INS.06_v2.pdf")
        self.assertEqual(self._version(ins, "2").status_code, 302)
        self.assertEqual(ins.versiones.count(), 2, "no se repite el número de versión")
        url = reverse("acervo:version_anular", args=[ins.pk, v2.pk])
        self.client.post(url, {"motivo": ""})
        self.assertFalse(VersionInstrumento.objects.get(pk=v2.pk).anulada, "sin motivo no se anula")
        self.client.post(url, {"motivo": "Se cargó el documento equivocado"})
        v1.refresh_from_db()
        v2.refresh_from_db()
        self.assertEqual((v2.anulada, v2.vigente, v1.vigente), (True, False, True))
        self.assertEqual(v2.motivo_anulacion, "Se cargó el documento equivocado")
        self.assertTrue(Path(v2.archivo.path).exists(), "anular no borra el archivo")
        self.assertEqual(ins.vigente, v1)
        r = self.client.post(reverse("acervo:instrumento_vigente", args=[ins.pk, v2.pk]), follow=True)
        self.assertContains(r, "no puede ser la vigente")
        # La consulta libre no descarga una versión anulada ni una anterior.
        self.client.logout()
        self.assertEqual(self.client.get(reverse("acervo:version_descargar", args=[v2.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("acervo:version_descargar", args=[v1.pk])).status_code, 200)

    def test_consulta_libre_solo_lo_publico_y_vigente(self):
        self.client.force_login(self.admin)
        self._nuevo()
        self._nuevo(codigo="INS.07", nombre="Plan interno", publico="")
        ins6, ins7 = Instrumento.objects.get(codigo="INS.06"), Instrumento.objects.get(codigo="INS.07")
        self._version(ins6, "2")
        self.client.logout()
        r = self.client.get(reverse("acervo:instrumentos"))
        self.assertContains(r, "INS.06")
        self.assertNotContains(r, "INS.07")
        self.assertEqual(self.client.get(reverse("acervo:instrumento", args=[ins7.pk])).status_code, 404)
        vigente, anterior = ins6.versiones.get(numero="2"), ins6.versiones.get(numero="1")
        self.assertEqual(self.client.get(reverse("acervo:version_descargar", args=[vigente.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("acervo:version_descargar", args=[anterior.pk])).status_code, 404)
        self.client.force_login(self.admin)
        self.client.post(reverse("acervo:instrumento_estado", args=[ins6.pk]), {"accion": "derogar"})
        self.client.logout()
        self.assertNotContains(self.client.get(reverse("acervo:instrumentos")), "INS.06")
        self.client.force_login(self.desc)
        self.assertContains(self.client.get(reverse("acervo:instrumentos")), "INS.06")

    def test_filtros_de_la_lista(self):
        self.client.force_login(self.admin)
        self._nuevo()
        self._nuevo(codigo="PGD-2026", nombre="Programa de gestión documental", tipo="plan")
        fila = '<td class="codigo">{}</td>'
        r = self.client.get(reverse("acervo:instrumentos"), {"tipo": "plan"})
        self.assertContains(r, fila.format("PGD-2026"), html=False)
        self.assertNotContains(r, fila.format("INS.06"), html=False)
        r = self.client.get(reverse("acervo:instrumentos"), {"q": "préstamo"})
        self.assertContains(r, fila.format("INS.06"), html=False)
        self.assertNotContains(r, fila.format("PGD-2026"), html=False)

    def test_archivar_no_borra(self):
        self.client.force_login(self.admin)
        self._nuevo()
        ins = Instrumento.objects.get(codigo="INS.06")
        self.client.post(reverse("acervo:instrumento_estado", args=[ins.pk]), {"accion": "archivar"})
        fila = '<td class="codigo">INS.06</td>'
        self.assertNotContains(self.client.get(reverse("acervo:instrumentos")), fila, html=False)
        self.assertContains(self.client.get(reverse("acervo:instrumentos") + "?ver=archivados"), fila, html=False)
        self.client.post(reverse("acervo:instrumento_estado", args=[ins.pk]), {"accion": "reactivar"})
        self.assertTrue(Instrumento.objects.get(pk=ins.pk).activo)

    def test_el_descriptor_consulta_pero_no_edita(self):
        self.client.force_login(self.desc)
        self.assertEqual(self._nuevo().status_code, 302)
        self.assertFalse(Instrumento.objects.exists())
        self.assertEqual(self.client.get(reverse("acervo:instrumentos")).status_code, 200)

    def test_relacion_con_el_cuadro(self):
        fondo = UnidadDescripcion.objects.create(nivel="fondo", titulo="Alcaldía")
        serie = UnidadDescripcion.objects.create(nivel="serie", titulo="ACTAS", padre=fondo)
        self.client.force_login(self.admin)
        self._nuevo(nodos=[fondo.pk])
        self._nuevo(codigo="INS.07", nombre="Plan interno", publico="", nodos=[serie.pk])
        r = self.client.get(reverse("acervo:unidad", args=[serie.pk]))
        self.assertContains(r, "INS.06 · Instructivo de préstamo documental", msg_prefix="se hereda del fondo")
        self.assertContains(r, "INS.07 · Plan interno")
        self.client.logout()
        r = self.client.get(reverse("acervo:unidad", args=[serie.pk]))
        self.assertContains(r, "INS.06 ·")
        self.assertNotContains(r, "INS.07 ·", msg_prefix="lo que no es público no se muestra")


class ModulosYPaqueteTests(ConInstrumentos):
    def test_un_modulo_por_instrumento_vigente(self):
        instrumentos.sembrar()
        self.client.force_login(self.admin)
        r = self._nuevo(codigo="INS.09", modulo="banter")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "ya está relacionado con INS.03")

    def test_catalogo_y_actualizacion_desde_la_pagina(self):
        self.assertEqual(instrumentos.sembrar(), {"creados": 2, "versiones": 2})
        self.assertEqual(instrumentos.sembrar(), {"creados": 0, "versiones": 0}, "no duplica")
        banter = Instrumento.objects.get(codigo="INS.03")
        tca = Instrumento.objects.get(codigo="INS.05")
        self.assertEqual(banter.vigente.archivo.name, "instrumentos/INS.03/INS.03_v1.docx")
        self.client.force_login(self.admin)
        r = self.client.post(reverse("acervo:instrumento_actualizar", args=[tca.pk, tca.vigente.pk]), follow=True)
        self.assertContains(r, "Cargue primero el BANTER")
        r = self.client.post(reverse("acervo:instrumento_actualizar", args=[banter.pk, banter.vigente.pk]), follow=True)
        self.assertContains(r, "BANTER actualizado desde INS.03 v1: 82 términos nuevos")
        r = self.client.post(reverse("acervo:instrumento_actualizar", args=[tca.pk, tca.vigente.pk]), follow=True)
        self.assertContains(r, "TCA actualizada desde INS.05 v1: 60 categorías clasificadas")
        self.assertEqual(Termino.objects.filter(acceso="clasificada").count(), 6)
        ficha = self.client.get(reverse("acervo:instrumento", args=[tca.pk]))
        self.assertContains(ficha, "Actualizar el sistema desde esta versión")
        self.assertContains(ficha, "6 categorías clasificadas")

    def test_version_nueva_de_la_tca_actualiza_al_cargarla(self):
        from acervo.tests.test_corte_equipo import tca_modificada

        instrumentos.sembrar()
        instrumentos.cargar_vigentes()
        tca = Instrumento.objects.get(codigo="INS.05")
        self.client.force_login(self.admin)
        r = self.client.post(reverse("acervo:instrumento_version", args=[tca.pk]), {
            "numero": "", "cambios": "Querellas públicas", "vigente": "on", "actualizar_sistema": "on",
            "archivo": SimpleUploadedFile("INS.05_TCA_v2.docx", tca_modificada({"QUERELLAS": "Pública"}))}, follow=True)
        self.assertContains(r, "TCA actualizada desde INS.05 v2")
        self.assertEqual(Termino.objects.get(termino="QUERELLAS").acceso, "publico")
        self.assertEqual(tca.vigente.archivo.name, "instrumentos/INS.05/INS.05_v2.docx")

    def test_paquete_de_instalacion_en_modo_desarrollador(self):
        catalogo = self.tmp / "datos" / "instrumentos" / "catalogo.json"
        catalogo.parent.mkdir(parents=True)
        shutil.copy2(DATOS / "catalogo.json", catalogo)
        with mock.patch("acervo.services.instrumentos.RUTA_CATALOGO", catalogo):
            self.client.force_login(self.admin)
            self._nuevo()
            ins = Instrumento.objects.get(codigo="INS.06")
            r = self.client.post(reverse("acervo:instrumento_paquete", args=[ins.pk]), {"accion": "incluir"})
            self.assertEqual(r.status_code, 302)
            self.assertFalse(instrumentos.en_paquete(ins), "el administrador no toca el paquete")
            self.assertNotContains(self.client.get(reverse("acervo:instrumento_nuevo")), "Paquete de instalación")
            self.client.force_login(self.dev)
            self.assertContains(self.client.get(reverse("acervo:instrumento_nuevo")), "Paquete de instalación")
            self.client.post(reverse("acervo:instrumento_paquete", args=[ins.pk]), {"accion": "incluir"})
            datos = json.loads(catalogo.read_text(encoding="utf-8"))
            entrada = next(e for e in datos["instrumentos"] if e["codigo"] == "INS.06")
            self.assertEqual([v["archivo"] for v in entrada["versiones"]], ["INS.06_v1.pdf"])
            self.assertTrue((catalogo.parent / "INS.06_v1.pdf").exists())
            self.assertEqual([e["codigo"] for e in datos["instrumentos"]][:2], ["INS.03", "INS.05"], "no toca los demás")
            # Alta con la casilla del paquete marcada.
            self._nuevo(codigo="INS.07", nombre="Plan interno", incluir_en_paquete="on")
            self.assertTrue(instrumentos.en_paquete(Instrumento.objects.get(codigo="INS.07")))
            self.client.post(reverse("acervo:instrumento_paquete", args=[ins.pk]), {"accion": "quitar"})
            self.assertFalse(instrumentos.en_paquete(ins))
            self.assertFalse((catalogo.parent / "INS.06_v1.pdf").exists())


class ReorganizacionTests(ConInstrumentos):
    def test_la_migracion_pasa_los_documentos_a_su_carpeta(self):
        import importlib

        from django.apps import apps

        migracion = importlib.import_module("acervo.migrations.0009_instrumentos_por_carpeta")
        ins = Instrumento.objects.create(codigo="INS.07", nombre="Viejo")
        viejo = self.tmp / "media" / "instrumentos" / "INS.07_v1.pdf"
        viejo.parent.mkdir(parents=True, exist_ok=True)
        viejo.write_bytes(PDF)
        v = VersionInstrumento.objects.create(instrumento=ins, numero="1", archivo="instrumentos/INS.07_v1.pdf")
        with self.captureOnCommitCallbacks(execute=True):
            migracion.organizar(apps, None)
        v.refresh_from_db()
        self.assertEqual(v.archivo.name, "instrumentos/INS.07/INS.07_v1.pdf")
        self.assertTrue((self.tmp / "media" / "instrumentos" / "INS.07" / "INS.07_v1.pdf").exists())
        self.assertFalse(viejo.exists())
