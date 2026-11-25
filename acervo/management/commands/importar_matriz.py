from django.core.management.base import BaseCommand

from acervo.services.importador import importar_matriz


class Command(BaseCommand):
    help = "Importa una matriz de descripción ISAD(G) en Excel y muestra el informe de calidad."

    def add_arguments(self, parser):
        parser.add_argument("archivo")
        parser.add_argument("--fondo", choices=["alcaldia", "juzgado", "tesoreria"])
        parser.add_argument("--conservar", action="store_true", help="No reemplazar la descripción existente del fondo")

    def handle(self, *args, **o):
        inf = importar_matriz(o["archivo"], usuario="consola", reemplazar=not o["conservar"], fondo_clave=o.get("fondo"))
        self.stdout.write(self.style.SUCCESS(f"{inf.creados} unidades importadas en {inf.fondo}"))
        for h in inf.hallazgos:
            cant = f" ({h['cantidad']})" if h.get("cantidad") else ""
            self.stdout.write(f"  [{h['nivel']}] {h['titulo']}{cant}")
