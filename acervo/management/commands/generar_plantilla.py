from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from acervo.services import plantilla


class Command(BaseCommand):
    help = "Genera la plantilla única de carga (P33) en datos/plantilla_carga.xlsx."

    def add_arguments(self, parser):
        parser.add_argument("--salida", default=str(Path(settings.BASE_DIR) / "datos" / "plantilla_carga.xlsx"))

    def handle(self, *args, **o):
        ruta = Path(o["salida"])
        ruta.write_bytes(plantilla.generar())
        self.stdout.write(self.style.SUCCESS(f"Plantilla generada: {ruta}"))
