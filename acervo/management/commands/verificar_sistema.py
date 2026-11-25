import sqlite3

from django.conf import settings
from django.core.management.base import BaseCommand

from acervo.models import Caja, UnidadDescripcion
from acervo.services import auditoria


class Command(BaseCommand):
    help = "Comprueba integridad de la base, de la bitácora y del mapa de LED (evidencia de control de calidad)."

    def handle(self, *args, **o):
        con = sqlite3.connect(settings.DATABASES["default"]["NAME"])
        integ = con.execute("PRAGMA integrity_check").fetchone()[0]
        fk = con.execute("PRAGMA foreign_key_check").fetchall()
        con.close()
        cadena = auditoria.verificar_cadena()
        sin_led = [c.numero for c in Caja.objects.select_related("estante") if not c.indices_led()]
        indices = {}
        choques = []
        for c in Caja.objects.select_related("estante"):
            for i in c.indices_led():
                clave = (c.estante.led_canal, i)
                if clave in indices and indices[clave] != c.pk:
                    choques.append(i)
                indices[clave] = c.pk
        huerfanas = UnidadDescripcion.objects.exclude(nivel="fondo").filter(padre__isnull=True).count()
        filas = [
            ("Integridad SQLite", integ == "ok", integ),
            ("Integridad referencial", not fk, f"{len(fk)} problemas"),
            ("Cadena de auditoría", cadena["integra"], f"{cadena['total']} evento(s) verificados"),
            ("Cajas con LED asignado", not sin_led, f"sin LED: {sin_led}" if sin_led else "todas"),
            ("LED sin superposición", not choques, f"{len(set(choques))} índices repetidos" if choques else "ok"),
            ("Descripciones sin padre", huerfanas == 0, str(huerfanas)),
        ]
        for nombre, ok, detalle in filas:
            marca = self.style.SUCCESS("OK ") if ok else self.style.ERROR("ERR")
            self.stdout.write(f"{marca} {nombre}: {detalle}")
