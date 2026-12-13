"""Instrumentos archivísticos: registro con versiones, derogar y archivar, consulta pública y BANTER/TCA."""
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from acervo import permisos
from acervo.models import EventoAuditoria, Instrumento, Termino, UnidadDescripcion
from acervo.services import instrumentos

PDF = b"%PDF-1.4\n% prueba\n"


class InstrumentosCrudTests(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=settings.INSTANCIA_DIR / "tmp"))
        self.media = self.settings(MEDIA_ROOT=self.tmp / "media")
        self.media.enable()
        User = get_user_model()
        User.objects.create_superuser("desarrollador", "", "Clave-de-prueba-2026")  # instalación hecha
        self.admin = User.objects.create_user("archivista", "", "Clave-de-prueba-2026")
        permisos.asignar_rol(self.admin, permisos.ADMINISTRADOR)
        self.desc = User.objects.create_user("pfranco", "", "Clave-de-prueba-2026")
        permisos.asignar_rol(self.desc, permisos.DESCRIPTOR)

    def tearDown(self):
        self.media.disable()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _nuevo(self, **extra):
        datos = {"codigo": "ins.06", "nombre": "Instructivo de préstamo documental", "tipo": "instructivo",
                 "objetivo": "Regular el préstamo.", "normativa": "Acuerdo AGN 001 de 2024", "modulo": "",
                 "responsable": "Equipo de archivo", "estado": "vigente", "publico": "on", **extra}
        return self.client.post(reverse("acervo:instrumento_nuevo"), datos)

    def _version(self, ins, numero, nombre="prestamo.pdf"):
        return self.client.post(reverse("acervo:instrumento_version", args=[ins.pk]), {
            "numero": numero, "archivo": SimpleUploadedFile(nombre, PDF, content_type="application/pdf"),
            "fecha_documento": "2026-12-10", "cambios": f"Versión {numero}", "vigente": "on"})

    def test_crear_versionar_y_descargar(self):
        self.client.force_login(self.admin)
        self.assertEqual(self._nuevo().status_code, 302)
        ins = Instrumento.objects.get(codigo="INS.06")
        self._version(ins, "1")
        self._version(ins, "2")
        v1, v2 = ins.versiones.get(numero="1"), ins.versiones.get(numero="2")
        self.assertEqual((v1.vigente, v2.vigente), (False, True))
        self.assertEqual(ins.vigente, v2)
        self.assertEqual(len(v2.sha256), 64)
        r = self.client.get(reverse("acervo:version_descargar", args=[v1.pk]))
        self.assertEqual(r.status_code, 200, "la versión anterior se sigue descargando")
        self.assertIn("INS.06_v1.pdf", r["Content-Disposition"])
        self.assertEqual(self._version(ins, "2").status_code, 302)
        self.assertEqual(ins.versiones.count(), 2, "no se repite el número de versión")
        self.assertEqual(EventoAuditoria.objects.filter(accion="instrumentos").count(), 3)

    def test_consulta_libre_solo_lo_publico_y_vigente(self):
        self.client.force_login(self.admin)
        self._nuevo()
        self._nuevo(codigo="INS.07", nombre="Plan interno", publico="")
        ins6, ins7 = Instrumento.objects.get(codigo="INS.06"), Instrumento.objects.get(codigo="INS.07")
        self._version(ins6, "1")
        self._version(ins6, "2")
        self._version(ins7, "1")
        self.client.logout()
        r = self.client.get(reverse("acervo:instrumentos"))
        self.assertContains(r, "INS.06")
        self.assertNotContains(r, "INS.07")
        self.assertEqual(self.client.get(reverse("acervo:instrumento", args=[ins7.pk])).status_code, 404)
        vigente, anterior = ins6.versiones.get(numero="2"), ins6.versiones.get(numero="1")
        self.assertEqual(self.client.get(reverse("acervo:version_descargar", args=[vigente.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse("acervo:version_descargar", args=[anterior.pk])).status_code, 404)
        # Derogado: sale de la consulta libre, sigue en el historial del equipo.
        self.client.force_login(self.admin)
        self.client.post(reverse("acervo:instrumento_estado", args=[ins6.pk]), {"accion": "derogar"})
        self.client.logout()
        self.assertNotContains(self.client.get(reverse("acervo:instrumentos")), "INS.06")
        self.client.force_login(self.desc)
        self.assertContains(self.client.get(reverse("acervo:instrumentos")), "INS.06")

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
        self.assertFalse(UnidadDescripcion.objects.exists())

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
