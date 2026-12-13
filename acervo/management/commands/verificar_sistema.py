import re
import sqlite3
from collections import Counter

from django.conf import settings
from django.core.management.base import BaseCommand

from acervo.models import Caja, Configuracion, Nivel, UnidadDescripcion
from acervo.services import auditoria

RE_CAJA_DEL_CODIGO = re.compile(r"-C(\d+)-\d+-\d+$")


class Command(BaseCommand):
    help = ("Comprueba la integridad de la base, de la bitácora, del mapa de LED por cuerpo y de los códigos de "
            "referencia (evidencia de control de calidad).")

    def handle(self, *args, **o):
        con = sqlite3.connect(settings.DATABASES["default"]["NAME"])
        integ = con.execute("PRAGMA integrity_check").fetchone()[0]
        fk = con.execute("PRAGMA foreign_key_check").fetchall()
        con.close()
        cadena = auditoria.verificar_cadena()
        todas = list(Caja.objects.select_related("cuerpo__estante", "subseccion"))
        # Las cajas sin ubicar (no encontradas en sitio o sin lugar) se reportan aparte: no son un error de la base.
        sin_ubicar = [f"{c.numero} {c.sigla}".strip() for c in todas if c.ubicacion_estado == Caja.EstadoUbicacion.SIN_UBICAR]
        verificadas = sum(1 for c in todas if c.ubicacion_estado == Caja.EstadoUbicacion.VERIFICADA)
        cajas = [c for c in todas if c.ubicacion_estado != Caja.EstadoUbicacion.SIN_UBICAR]
        sin_led = [f"{c.numero}{c.sigla and ' ' + c.sigla}" for c in cajas if not c.indices_led()]
        indices, choques = {}, []
        for c in cajas:
            for i in c.indices_led():
                clave = (c.cuerpo.led_canal, i)
                if clave in indices and indices[clave] != c.pk:
                    choques.append(i)
                indices[clave] = c.pk
        fuera = [f"{c.numero} {c.sigla}" for c in cajas
                 if not (1 <= c.entrepano <= c.cuerpo.entrepanos and 1 <= c.posicion <= c.cuerpo.cajas_por_entrepano)]
        huerfanas = UnidadDescripcion.objects.exclude(nivel="fondo").filter(padre__isnull=True).count()
        codigos = Counter(UnidadDescripcion.objects.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE])
                          .exclude(codigo_referencia="").values_list("codigo_referencia", flat=True))
        repetidos = [k for k, n in codigos.items() if n > 1]
        # Código al día con el número de su caja: al renumerar una caja cambian los de sus documentos (P12).
        desfasados = []
        for cod, numero in (UnidadDescripcion.objects.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE])
                            .exclude(codigo_referencia="").values_list("codigo_referencia", "caja__numero")):
            m = RE_CAJA_DEL_CODIGO.search(cod)
            if m and int(m.group(1)) != (numero or 0):
                desfasados.append(cod)
        # Versión pública (4.6): el texto de la consulta libre no lleva lo que la ficha oculta.
        en_version_publica = list(UnidadDescripcion.objects.filter(datos_sensibles=True))
        texto_viejo = [u.codigo_referencia or str(u.pk) for u in en_version_publica
                       if u.texto_publico != u.construir_texto_busqueda(publico=True)]
        brillo = Configuracion.actual().led_brillo
        filas = [
            ("Integridad SQLite", integ == "ok", integ),
            ("Integridad referencial", not fk, f"{len(fk)} problemas"),
            ("Cadena de auditoría", cadena["integra"], f"{cadena['total']} evento(s) verificados"),
            ("Cajas con LED asignado", not sin_led, f"sin LED: {sin_led}" if sin_led else "todas"),
            ("LED sin superposición", not choques, f"{len(set(choques))} índices repetidos" if choques else "ok"),
            ("Cajas dentro de su cuerpo", not fuera, f"fuera: {fuera}" if fuera else "todas"),
            ("Verificación en sitio", True, f"{verificadas} de {len(todas)} cajas verificadas"
             + (f"; sin ubicar: {', '.join(sin_ubicar)} (Estantería → Verificación en sitio)" if sin_ubicar else "")),
            ("Brillo de la tira (máx. 20 %)", brillo <= 51, f"{brillo} de 255"),
            ("Códigos de referencia únicos", not repetidos,
             f"{len(codigos)} códigos" + (f"; repetidos: {repetidos[:5]}" if repetidos else "")),
            ("Códigos al día con su caja", not desfasados,
             f"{len(codigos)} códigos" + (f"; no coinciden con el número de su caja: {desfasados[:5]}"
                                          if desfasados else "")),
            ("Versión pública fuera de la búsqueda libre", not texto_viejo,
             f"{len(en_version_publica)} unidades en versión pública"
             + (f"; con nombres o contenido en el texto de la consulta libre: {texto_viejo[:5]}" if texto_viejo else "")),
            ("Descripciones sin padre", huerfanas == 0, str(huerfanas)),
        ]
        for nombre, ok, detalle in filas:
            marca = self.style.SUCCESS("OK ") if ok else self.style.ERROR("ERR")
            self.stdout.write(f"{marca} {nombre}: {detalle}")
