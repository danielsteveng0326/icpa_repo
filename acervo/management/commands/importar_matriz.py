from django.core.management.base import BaseCommand, CommandError

from acervo.models import Configuracion
from acervo.services import respaldo

from acervo.services.importador import importar_matriz


class Command(BaseCommand):
    help = ("Importa una matriz de descripción o la plantilla única de carga a su subsección (decisión 8.7) "
            "y muestra el informe de calidad.")

    def add_arguments(self, parser):
        parser.add_argument("archivo")
        parser.add_argument("--subseccion", choices=["alcaldia", "juzgado", "tesoreria", "mis", "jud", "tes"],
                            help="Subsección de destino (por defecto se detecta del archivo)")
        modo = parser.add_mutually_exclusive_group()
        modo.add_argument("--conservar", action="store_true", help="Confirmar todas las filas nuevas de la revisión")
        modo.add_argument("--filas", nargs="+", type=int, help="Confirmar solo los números de fila indicados")
        modo.add_argument("--reemplazar", choices=["REEMPLAZAR"], help="Confirmar la sustitución de un corte completo")
        parser.add_argument("--forzar-reemplazo", action="store_true",
                            help="Solo con --reemplazar REEMPLAZAR. Se perderán las ediciones de esas subsecciones.")

    def handle(self, *args, **o):
        sustituir = bool(o["reemplazar"])
        if o["forzar_reemplazo"] and not sustituir:
            raise CommandError("Para sustituir un corte se requiere --reemplazar REEMPLAZAR.")
        opciones = dict(usuario="consola", reemplazar=sustituir, subseccion_clave=o.get("subseccion"),
                        forzar_reemplazo=o["forzar_reemplazo"])
        try:
            revision = importar_matriz(o["archivo"], vista_previa=True, **opciones)
            for fila in revision:
                self.stdout.write(f"Fila {fila['fila']} · {fila['estado']} · {fila.get('titulo', '')} {fila['detalle']}")
            nuevas = {f["fila"] for f in revision if f["estado"] == "Nueva"}
            if not (o["filas"] or o["conservar"] or sustituir):
                self.stdout.write(f"Solo revisión. {len(nuevas)} filas nuevas. Confirme con --filas o --conservar.")
                return
            seleccion = set(o["filas"] or nuevas)
            if not sustituir and (not seleccion or not seleccion <= nuevas):
                raise CommandError("Seleccione únicamente filas nuevas de la revisión.")
            copia = respaldo.crear_respaldo(Configuracion.actual(), usuario="consola")
            if not respaldo.verificar(copia)["ok"]:
                raise CommandError("Falló la verificación del respaldo. Se canceló la carga.")
            inf = importar_matriz(o["archivo"], seleccion=seleccion, **opciones)
        except (OSError, ValueError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS(f"{inf.creados} unidades importadas en {inf.fondo} › {inf.subseccion}"))
        for h in inf.hallazgos:
            cant = f" ({h['cantidad']})" if h.get("cantidad") else ""
            self.stdout.write(f"  [{h['nivel']}] {h['titulo']}{cant}")
