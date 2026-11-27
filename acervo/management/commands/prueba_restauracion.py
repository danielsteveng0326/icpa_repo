from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from acervo.services import respaldo


class Command(BaseCommand):
    help = ("Prueba formal de restauración (RNF-04, RF-11): crea o toma un respaldo, lo restaura en una carpeta "
            "temporal aparte sin tocar los datos en uso, lo comprueba y deja un informe como evidencia.")

    def add_arguments(self, parser):
        parser.add_argument("--respaldo", help="Respaldo .zip a probar (por defecto se crea uno nuevo en el destino configurado)")
        parser.add_argument("--ronda", type=int, choices=[1, 2], help="1 = durante la ejecución, 2 = al cierre")

    def handle(self, *args, **o):
        ruta = Path(o["respaldo"]) if o.get("respaldo") else None
        if ruta is not None and not ruta.exists():
            raise CommandError(f"No existe el respaldo {ruta}")
        informe = respaldo.probar_restauracion(ruta, usuario="consola", ronda=o.get("ronda"))
        for c in informe["comprobaciones"]:
            marca = self.style.SUCCESS("OK ") if c["ok"] else self.style.ERROR("ERR")
            self.stdout.write(f"{marca} {c['nombre']}: {c['detalle']}")
        self.stdout.write(f"Informe: {informe['informe_html']}")
        if not informe["ok"]:
            raise CommandError("La prueba de restauración encontró errores.")
