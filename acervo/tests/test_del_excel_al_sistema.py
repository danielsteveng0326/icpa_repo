"""Del Excel al sistema (2.0.4): lo que antes se hacía fila por fila en la matriz, hecho en el sistema.

Registrar documentos (uno o varios seguidos), cambiarlos de caja o de legajo, renumerar una caja, importar
sin perder lo hecho en el sistema y la versión pública de la TCA en todo lo anterior (4.6, P12, 8.1, 8.7).
"""
import datetime as dt
import io
from importlib import import_module

from django.apps import apps as registro
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from acervo.models import Caja, EventoAuditoria, Nivel, UnidadDescripcion
from acervo.services import busqueda, exportador, tca
from acervo.services.importador import ReemplazoBloqueado, importar_matriz, trabajo_en_sistema
from acervo.tests.test_corte_equipo import ConInstrumentos
from acervo.tests.test_plantilla_y_migracion import llenar_plantilla

BASE_FORMULARIO = {"nivel": "unidad", "lengua_escritura": "Español", "reglas_normas": "ISAD(G)", "estado": "disponible",
                   "nivel_acceso": "publico", "disposicion_final": "CT", "soporte": "Papel", "conservacion": ""}


def datos_de(u, **cambios) -> dict:
    """Lo que el formulario de edición envía para una unidad que ya existe, con los cambios indicados."""
    datos = dict(BASE_FORMULARIO)
    datos.update({f: getattr(u, f) or "" for f in ("titulo", "nivel", "lengua_escritura", "reglas_normas", "estado",
                                                   "nivel_acceso", "disposicion_final", "soporte", "legajo",
                                                   "fecha_inicial_iso", "fecha_final_iso", "tipo_documental")})
    datos.update(padre=u.padre_id, caja=u.caja_id or "")
    if u.datos_sensibles:
        datos.update(datos_sensibles="on", motivo_sensible=u.motivo_sensible)
    datos.update(cambios)
    return datos


class DelExcelAlSistema(ConInstrumentos):
    def setUp(self):
        super().setUp()
        self.ruta = self.tmp / "matriz_fondo_alcaldia.xlsx"
        self.sumario = UnidadDescripcion.objects.get(nivel=Nivel.UNIDAD, titulo__startswith="Sumario")
        self.decreto = UnidadDescripcion.objects.get(nivel=Nivel.UNIDAD, titulo__startswith="Decreto")
        self.acta = UnidadDescripcion.objects.get(nivel=Nivel.UNIDAD, titulo__startswith="Acta")
        self.caja1, self.caja5 = Caja.objects.get(numero=1), Caja.objects.get(numero=5)
        self.querellas = self.querella.padre
        self.mis = UnidadDescripcion.objects.get(nivel=Nivel.SUBSECCION, sigla="MIS")
        self.jud = UnidadDescripcion.objects.get(nivel=Nivel.SUBSECCION, sigla="JUD")

    def caja_judicial(self) -> Caja:
        return Caja.objects.create(cuerpo=self.caja1.cuerpo, entrepano=3, posicion=1, numero=3, subseccion=self.jud,
                                   fondo=self.caja1.fondo)


class VersionPublicaTests(DelExcelAlSistema):
    def test_lo_que_marca_la_tca_no_se_encuentra_por_el_nombre(self):
        q = self.querella
        UnidadDescripcion.objects.filter(pk=q.pk).update(datos_sensibles=False, origen_sensible="", motivo_sensible="")
        q.refresh_from_db()
        q.nombres = "Zuluaga Pérez, Hernán (Querellante)"
        q.save()
        self.assertIn("zuluaga", q.texto_publico, "antes de la TCA la unidad es pública con su nombre")
        tca.aplicar(usuario="prueba")
        q.refresh_from_db()
        self.assertEqual((q.datos_sensibles, q.origen_sensible), (True, "tca"))
        self.assertNotIn("zuluaga", q.texto_publico)
        r = busqueda.ejecutar(busqueda.Consulta(q="Zuluaga Pérez"), publico=True)
        self.assertNotIn(q.pk, [x.unidad.pk for x in r.resultados])
        self.assertNotIn("zuluaga", exportador.catalogo_html().decode("utf-8").lower())
        # Con sesión del equipo sí se encuentra.
        r = busqueda.ejecutar(busqueda.Consulta(q="Zuluaga Pérez"), publico=False)
        self.assertIn(q.pk, [x.unidad.pk for x in r.resultados])

    def test_la_migracion_repara_el_texto_viejo(self):
        q = self.querella
        q.nombres = "Zuluaga Pérez, Hernán (Querellante)"
        q.save()
        UnidadDescripcion.objects.filter(pk=q.pk).update(texto_publico="querella zuluaga perez hernan")
        migracion = import_module("acervo.migrations.0010_texto_publico_version_publica")
        migracion.recalcular(registro, None)
        q.refresh_from_db()
        self.assertEqual(q.texto_publico, q.construir_texto_busqueda(publico=True))
        self.assertNotIn("zuluaga", q.texto_publico)

    def test_unidad_nueva_en_serie_clasificada_queda_en_version_publica(self):
        self.client.force_login(self.descriptor)
        r = self.client.post(reverse("acervo:unidad_nueva"), {
            **BASE_FORMULARIO, "padre": self.querellas.pk, "titulo": "Querella por linderos", "caja": self.caja1.pk,
            "legajo": "1", "fecha_inicial_iso": "1925"})
        self.assertEqual(r.status_code, 302)
        nueva = UnidadDescripcion.objects.get(titulo="Querella por linderos")
        self.assertEqual((nueva.datos_sensibles, nueva.origen_sensible), (True, "tca"))
        self.assertEqual(nueva.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-003")
        self.assertTrue(EventoAuditoria.objects.filter(accion="tca", usuario="pfranco").exists())

    def test_pasarla_a_una_serie_publica_la_saca_de_la_version_publica(self):
        self.client.force_login(self.descriptor)
        q, decretos = self.querella, self.decreto.padre
        codigo = q.codigo_referencia
        r = self.client.post(reverse("acervo:unidad_editar", args=[q.pk]), datos_de(q, padre=decretos.pk))
        self.assertEqual(r.status_code, 302)
        q.refresh_from_db()
        self.assertEqual(q.padre_id, decretos.pk)
        self.assertFalse(q.datos_sensibles)
        self.assertEqual(q.codigo_referencia, codigo, "en la misma subsección y la misma caja el código no cambia")


class RegistrarTests(DelExcelAlSistema):
    def test_bajo_una_serie_o_subserie_se_propone_la_unidad_simple(self):
        self.client.force_login(self.descriptor)
        r = self.client.get(reverse("acervo:unidad_nueva"), {"padre": self.querellas.pk})
        self.assertEqual(r.context["form"].initial["nivel"], Nivel.UNIDAD)
        r = self.client.get(reverse("acervo:unidad_nueva"), {"padre": self.mis.pk})
        self.assertEqual(r.context["form"].initial["nivel"], Nivel.SERIE)
        r = self.client.get(reverse("acervo:unidad", args=[self.querellas.pk]))
        self.assertContains(r, "Agregar documento a esta subserie")

    def test_la_unidad_superior_dice_su_subseccion(self):
        self.client.force_login(self.descriptor)
        r = self.client.get(reverse("acervo:unidad_nueva"))
        self.assertContains(r, "Subserie · QUERELLAS (MIS › PROCESOS POLICIVOS)")
        self.assertContains(r, "Serie · SUMARIOS (MIS)")

    def test_registrar_otro_como_este_trae_lo_que_se_repite(self):
        self.client.force_login(self.descriptor)
        self.assertContains(self.client.get(reverse("acervo:unidad", args=[self.decreto.pk])), "Registrar otro como este")
        r = self.client.get(reverse("acervo:unidad_nueva"), {"desde": self.decreto.pk})
        inicial = r.context["form"].initial
        self.assertEqual((inicial["padre"], inicial["caja"], inicial["legajo"]),
                         (self.decreto.padre, self.decreto.caja, self.decreto.legajo))
        self.assertNotIn("titulo", inicial)
        self.assertNotIn("fecha_inicial_iso", inicial)
        self.assertContains(r, "Este formulario trae la serie, la caja, el legajo")

    def test_agregar_documento_a_una_caja(self):
        self.client.force_login(self.descriptor)
        self.assertContains(self.client.get(reverse("acervo:caja", args=[self.caja5.pk])), "Agregar documento a esta caja")
        r = self.client.get(reverse("acervo:unidad_nueva"), {"caja": self.caja5.pk})
        # El último documento de la caja 5 por legajo y consecutivo es el acta.
        self.assertEqual(r.context["form"].initial["padre"], self.acta.padre)
        vacia = Caja.objects.create(cuerpo=self.caja1.cuerpo, entrepano=4, posicion=1, numero=7, subseccion=self.mis,
                                    fondo=self.caja1.fondo)
        r = self.client.get(reverse("acervo:unidad_nueva"), {"caja": vacia.pk})
        self.assertEqual((r.context["form"].initial["caja"], r.context["form"].initial["nivel"]), (vacia, Nivel.UNIDAD))
        self.assertContains(r, "Documento nuevo para la caja 7")

    def test_guardar_y_registrar_otro(self):
        self.client.force_login(self.descriptor)
        r = self.client.post(reverse("acervo:unidad_nueva"), {
            **BASE_FORMULARIO, "padre": self.decreto.padre_id, "titulo": "Decreto # 08", "caja": self.caja5.pk,
            "legajo": "2", "fecha_inicial_iso": "1939-02", "siguiente": "1"})
        nuevo = UnidadDescripcion.objects.get(titulo="Decreto # 08")
        self.assertRedirects(r, f"{reverse('acervo:unidad_nueva')}?desde={nuevo.pk}", fetch_redirect_response=False)
        self.assertEqual(nuevo.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-MIS-C0005-0002-003")
        self.assertEqual(nuevo.descrito_por, "pfranco")

    def test_la_bitacora_guarda_los_valores_anteriores(self):
        """No hay botón de deshacer: la bitácora muestra lo que había y se vuelve a escribir."""
        titulo = self.decreto.titulo
        self.client.force_login(self.descriptor)
        self.client.post(reverse("acervo:unidad_editar", args=[self.decreto.pk]),
                         datos_de(self.decreto, titulo="Decreto corregido"))
        self.client.force_login(self.dev)
        r = self.client.get(reverse("acervo:auditoria"), {"accion": "edicion"})
        self.assertContains(r, "Valores anteriores")
        self.assertContains(r, titulo)

    def test_no_se_acepta_una_caja_de_otra_subseccion(self):
        judicial = self.caja_judicial()
        self.client.force_login(self.descriptor)
        r = self.client.post(reverse("acervo:unidad_editar", args=[self.decreto.pk]),
                             datos_de(self.decreto, caja=judicial.pk))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "La caja 3 es de Judicial")
        self.decreto.refresh_from_db()
        self.assertEqual(self.decreto.caja_id, self.caja5.pk)


class MoverDeCajaTests(DelExcelAlSistema):
    def test_mover_varios_documentos(self):
        self.client.force_login(self.descriptor)
        pagina = self.client.get(reverse("acervo:caja", args=[self.caja1.pk]))
        self.assertContains(pagina, "Mover los documentos marcados")
        anteriores = {u.pk: u.codigo_referencia for u in (self.querella, self.sumario)}
        r = self.client.post(reverse("acervo:caja_mover", args=[self.caja1.pk]),
                             {"unidad": [self.querella.pk, self.sumario.pk], "destino": self.caja5.pk, "legajo": ""})
        self.assertRedirects(r, reverse("acervo:caja", args=[self.caja5.pk]), fetch_redirect_response=False)
        self.querella.refresh_from_db()
        self.sumario.refresh_from_db()
        # En su orden dentro de la caja: el legajo 1 de la caja 5 estaba vacío.
        self.assertEqual(self.querella.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-MIS-C0005-0001-001")
        self.assertEqual(self.sumario.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-MIS-C0005-0001-002")
        self.assertEqual(self.querella.codigo_anterior, anteriores[self.querella.pk])
        self.assertEqual(self.querella.actualizado_por, "pfranco")
        self.assertEqual(EventoAuditoria.objects.filter(accion="edicion", descripcion__startswith="Movió a la caja 5").count(), 2)
        self.assertEqual(EventoAuditoria.objects.filter(accion="recodificacion", objeto_id__in=[
            str(self.querella.pk), str(self.sumario.pk)]).count(), 2)

    def test_cambiar_de_legajo_en_la_misma_caja(self):
        self.client.force_login(self.descriptor)
        self.client.post(reverse("acervo:caja_mover", args=[self.caja5.pk]),
                         {"unidad": [self.acta.pk], "destino": self.caja5.pk, "legajo": "3"})
        self.acta.refresh_from_db()
        self.assertEqual((self.acta.legajo, self.acta.codigo_referencia), ("3", "CO170-AN-AHCV-ALCALDIA-MIS-C0005-0003-001"))

    def test_no_se_mueve_a_una_caja_de_otra_subseccion(self):
        judicial = self.caja_judicial()
        self.client.force_login(self.descriptor)
        r = self.client.post(reverse("acervo:caja_mover", args=[self.caja1.pk]),
                             {"unidad": [self.querella.pk], "destino": judicial.pk}, follow=True)
        self.assertContains(r, "La caja de destino debe ser de Misceláneo")
        self.querella.refresh_from_db()
        self.assertEqual(self.querella.caja_id, self.caja1.pk)

    def test_la_consulta_libre_no_mueve(self):
        r = self.client.post(reverse("acervo:caja_mover", args=[self.caja1.pk]),
                             {"unidad": [self.querella.pk], "destino": self.caja5.pk})
        self.assertEqual(r.status_code, 302)
        self.querella.refresh_from_db()
        self.assertEqual(self.querella.caja_id, self.caja1.pk)
        self.assertNotContains(self.client.get(reverse("acervo:caja", args=[self.caja1.pk])), "Mover los documentos marcados")


class RenumerarCajaTests(DelExcelAlSistema):
    def datos_caja(self, c: Caja, **cambios) -> dict:
        datos = {"cuerpo": c.cuerpo_id, "entrepano": c.entrepano, "posicion": c.posicion, "numero": c.numero,
                 "subseccion": c.subseccion_id or "", "fondo": c.fondo_id or "", "rotulo": c.rotulo,
                 "led_inicio_manual": "" if c.led_inicio_manual is None else c.led_inicio_manual, "notas": c.notas}
        datos.update(cambios)
        return datos

    def test_renumerar_una_caja_actualiza_los_codigos(self):
        self.client.force_login(self.dev)
        anterior = self.querella.codigo_referencia
        r = self.client.post(reverse("acervo:caja_editar", args=[self.caja1.pk]), self.datos_caja(self.caja1, numero=11))
        self.assertEqual(r.status_code, 302)
        self.querella.refresh_from_db()
        self.sumario.refresh_from_db()
        self.assertEqual(self.querella.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-MIS-C0011-0001-001")
        self.assertEqual(self.sumario.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-MIS-C0011-0001-002")
        self.assertEqual((self.querella.codigo_anterior, self.querella.consecutivo), (anterior, 1))
        self.assertTrue(EventoAuditoria.objects.filter(accion="recodificacion",
                                                       descripcion__contains="la caja 1 pasó a ser la caja 11").exists())
        out = io.StringIO()
        call_command("verificar_sistema", stdout=out)
        self.assertIn("OK  Códigos al día con su caja", out.getvalue())
        self.assertIn("OK  Versión pública fuera de la búsqueda libre", out.getvalue())

    def test_no_se_cambia_la_subseccion_de_una_caja_con_documentos(self):
        self.client.force_login(self.dev)
        r = self.client.post(reverse("acervo:caja_editar", args=[self.caja1.pk]),
                             self.datos_caja(self.caja1, subseccion=self.jud.pk))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "La caja tiene 2 documentos de Misceláneo")
        self.caja1.refresh_from_db()
        self.assertEqual(self.caja1.subseccion_id, self.mis.pk)


class ImportarSinPerderTrabajoTests(DelExcelAlSistema):
    def test_reemplazar_se_detiene_si_hay_trabajo_en_el_sistema(self):
        UnidadDescripcion.objects.filter(pk=self.decreto.pk).update(actualizado_por="pfranco")
        antes = UnidadDescripcion.objects.filter(nivel=Nivel.UNIDAD).count()
        with self.assertRaises(ReemplazoBloqueado) as error:
            importar_matriz(self.ruta, usuario="prueba")
        self.assertIn("Misceláneo: 1 unidad (1 editadas en el sistema", str(error.exception))
        self.assertIn("desmarque «Reemplazar»", str(error.exception))
        self.assertTrue(UnidadDescripcion.objects.filter(pk=self.decreto.pk).exists(), "no se borró nada")
        self.assertEqual(UnidadDescripcion.objects.filter(nivel=Nivel.UNIDAD).count(), antes)
        # Forzado: se reemplaza y la bitácora guarda lo reemplazado.
        importar_matriz(self.ruta, usuario="prueba", forzar_reemplazo=True)
        self.assertFalse(UnidadDescripcion.objects.filter(pk=self.decreto.pk).exists())
        evento = EventoAuditoria.objects.filter(accion="importacion").order_by("-fecha").first()
        self.assertEqual(evento.datos["trabajo_reemplazado"]["MIS"]["total"], 1)

    def test_lo_agregado_con_la_plantilla_tambien_cuenta(self):
        plantilla = self.tmp / "plantilla_mis.xlsx"
        llenar_plantilla(plantilla, "MISCELÁNEO", [{
            "TÍTULO": "Oficio del alcalde sobre caminos", "FECHA INICIAL": "1941", "NIVEL DE DESCRIPCIÓN":
            "Unidad documental simple", "SOPORTE": "Papel", "LEGAJO": 1, "FOLIO INICIAL": "7", "FOLIO FINAL": "8",
            "NOMBRE DEL PRODUCTOR": "Municipio de El Carmen de Viboral, Alcaldía Municipal", "DEPÓSITO": 3,
            "ESTANTE": 1, "CUERPO": 1, "ENTREPAÑO": 1, "POSICIÓN": 1, "CAJA": 1}])
        inf = importar_matriz(plantilla, usuario="prueba", reemplazar=False, subseccion_clave="alcaldia")
        self.assertEqual(inf.creados, 1)
        oficio = UnidadDescripcion.objects.get(titulo__startswith="Oficio del alcalde")
        self.assertEqual(oficio.codigo_referencia, "CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-003")
        # Sin depender del reloj: el oficio se registró después de la última carga completa.
        UnidadDescripcion.objects.filter(pk=oficio.pk).update(creado=timezone.now() + dt.timedelta(minutes=1))
        self.assertEqual(trabajo_en_sistema(self.mis)["motivos"], {"agregadas": 1})
        with self.assertRaises(ReemplazoBloqueado):
            importar_matriz(self.ruta, usuario="prueba")
        # El mismo archivo no se agrega dos veces.
        with self.assertRaisesMessage(ValueError, "duplicaría sus registros"):
            importar_matriz(plantilla, usuario="prueba", reemplazar=False, subseccion_clave="alcaldia")

    def test_la_pantalla_de_importar_lo_explica(self):
        UnidadDescripcion.objects.filter(pk=self.decreto.pk).update(actualizado_por="pfranco")
        self.client.force_login(self.dev)
        archivo = SimpleUploadedFile("matriz_fondo_alcaldia.xlsx", self.ruta.read_bytes())
        r = self.client.post(reverse("acervo:importar"), {"archivo": archivo, "subseccion": "", "reemplazar": "on"})
        self.assertContains(r, "No se importó: Reemplazar borraría lo que el equipo ya hizo en el sistema")
        self.assertTrue(UnidadDescripcion.objects.filter(pk=self.decreto.pk).exists())
