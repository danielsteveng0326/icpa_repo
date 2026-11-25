from django.core.management.base import BaseCommand

from acervo.models import Configuracion
from acervo.services import respaldo


class Command(BaseCommand):
    help = "Crea un respaldo verificable (para tareas programadas) y rota los antiguos."

    def add_arguments(self, parser):
        parser.add_argument("--destino", help="Carpeta destino (por defecto la configurada en el sistema)")

    def handle(self, *args, **opts):
        cfg = Configuracion.actual()
        if opts.get("destino"):
            cfg.ruta_respaldo = opts["destino"]
        ruta = respaldo.crear_respaldo(cfg, usuario="tarea programada", conservar=cfg.respaldos_a_conservar)
        v = respaldo.verificar(ruta)
        estado = "verificado" if v["ok"] else "CON ERRORES: " + "; ".join(v["errores"])
        self.stdout.write(f"{ruta} ({estado})")
