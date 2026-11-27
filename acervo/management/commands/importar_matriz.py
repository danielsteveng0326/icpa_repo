from django.core.management.base import BaseCommand

from acervo.services.importador import importar_matriz


class Command(BaseCommand):
    help = ("Importa una matriz de descripción o la plantilla única de carga a su subsección (decisión 8.7) "
            "y muestra el informe de calidad.")

    def add_arguments(self, parser):
        parser.add_argument("archivo")
        parser.add_argument("--subseccion", choices=["alcaldia", "juzgado", "tesoreria", "mis", "jud", "tes"],
                            help="Subsección de destino (por defecto se detecta del archivo)")
        parser.add_argument("--conservar", action="store_true", help="No reemplazar la descripción existente de la subsección")

    def handle(self, *args, **o):
        inf = importar_matriz(o["archivo"], usuario="consola", reemplazar=not o["conservar"],
                              subseccion_clave=o.get("subseccion"))
        self.stdout.write(self.style.SUCCESS(f"{inf.creados} unidades importadas en {inf.fondo} › {inf.subseccion}"))
        for h in inf.hallazgos:
            cant = f" ({h['cantidad']})" if h.get("cantidad") else ""
            self.stdout.write(f"  [{h['nivel']}] {h['titulo']}{cant}")
