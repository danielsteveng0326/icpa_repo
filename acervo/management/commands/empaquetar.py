from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from acervo.services import auditoria, paquete


class Command(BaseCommand):
    help = ("Arma el paquete de instalación sin internet (RNF-03): un .zip con el sistema, sus dependencias, "
            "SHA256SUMS.txt, MANIFIESTO.json y LEEME_INSTALACION.txt. Con --python incluye el Python portable.")

    def add_arguments(self, parser):
        parser.add_argument("--salida", default=str(Path(settings.SGD_EXPORTES_DIR) / "paquetes"),
                            help="Carpeta donde se deja el .zip")
        parser.add_argument("--python", help="Paquete «Windows embeddable package (64-bit)» de Python 3.12 o 3.13 (.zip)")
        parser.add_argument("--navegador", help="Instalador sin conexión de Firefox ESR 115 (.exe) para instaladores/")

    def handle(self, *args, **o):
        python_zip = Path(o["python"]) if o.get("python") else None
        if python_zip is not None and not python_zip.exists():
            raise CommandError(f"No existe {python_zip}")
        navegador = Path(o["navegador"]) if o.get("navegador") else None
        if navegador is not None and not navegador.exists():
            raise CommandError(f"No existe {navegador}")
        m = paquete.empaquetar(Path(o["salida"]), python_zip, navegador=navegador)
        auditoria.registrar("paquete", f"Paquete de instalación {Path(m['ruta']).name}", usuario="consola",
                            datos={k: m[k] for k in ("version", "archivos", "sha256", "commit", "python_incluido")})
        self.stdout.write(self.style.SUCCESS(f"Paquete: {m['ruta']}"))
        self.stdout.write(f"  {m['archivos']} archivos · {m['tamano'] / 1048576:.1f} MB · SHA-256 {m['sha256']}")
        self.stdout.write(f"  Python incluido: {m['python_incluido'] or 'no (se agrega en el destino)'}")
        self.stdout.write(f"  Navegador incluido: {m['navegador_incluido'] or 'no'}")
        if m["commit"]:
            self.stdout.write(f"  Commit: {m['commit']}")
