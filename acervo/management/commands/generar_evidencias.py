import re

from django.core.management.base import BaseCommand, CommandError

from acervo.services import evidencias


class Command(BaseCommand):
    help = ("Genera las evidencias del protocolo PRO-SEG-01 y el acta de entrega (RNF-06, 16.1) en "
            "instancia/exportes/evidencias/<fecha>/, con los nombres de datos/evidencias.json y un índice con huellas.")

    def add_arguments(self, parser):
        parser.add_argument("--fecha", help="Fecha AAAA-MM-DD que llevan los nombres (por defecto, hoy)")
        parser.add_argument("--version-documento", help="Versión del documento: V01, V02… (por defecto, la de evidencias.json)")
        parser.add_argument("--con-pruebas", action="store_true",
                            help="Ejecuta las pruebas automáticas y guarda su salida como evidencia (tarda unos minutos)")

    def handle(self, *args, **o):
        if o.get("fecha") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", o["fecha"]):
            raise CommandError("La fecha va en formato AAAA-MM-DD.")
        if o.get("con_pruebas"):
            self.stdout.write("Ejecutando las pruebas automáticas…")
        r = evidencias.generar(fecha=o.get("fecha"), version=o.get("version_documento"),
                               con_pruebas=o.get("con_pruebas", False), usuario="consola")
        self.stdout.write(self.style.SUCCESS(f"Evidencias en {r['carpeta']}"))
        for a in r["archivos"]:
            self.stdout.write(f"  {a['ruta'].name}")
        resumen = r["resumen"]
        if resumen["pruebas"]:
            estilo = self.style.SUCCESS if resumen["pruebas"]["ok"] else self.style.ERROR
            self.stdout.write(estilo(f"Pruebas: {resumen['pruebas']['resumen']}"))
        for ronda, informe in resumen["rondas"].items():
            if informe is None:
                self.stdout.write(self.style.WARNING(
                    f"Falta la prueba de restauración de la ronda {ronda}: python manage.py prueba_restauracion --ronda {ronda}"))
        if resumen["pruebas"] and not resumen["pruebas"]["ok"]:
            raise CommandError("Las pruebas automáticas tienen fallas; revise la evidencia REG.")
