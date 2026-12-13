import time

from django.core.management import call_command
from django.core.management.base import BaseCommand

from acervo.services import corte, diagnostico


class Command(BaseCommand):
    help = ("Prepara una instalación: aplica las migraciones, carga el corte del equipo que trae el paquete "
            "(datos/corte.json: matriz, BANTER INS.03, TCA INS.05, instrumentos y fotografías) y escribe el "
            "diagnóstico del equipo en instancia/registros/. Si el sistema ya tiene descripciones no vuelve a importar "
            "la matriz, salvo con --forzar. Lo usa INSTALAR.bat; se puede ejecutar varias veces.")

    def add_arguments(self, parser):
        parser.add_argument("--forzar", action="store_true",
                            help="vuelve a cargar el BANTER, la TCA y la matriz del corte aunque ya haya datos "
                                 "(reemplaza las descripciones de las subsecciones de la matriz)")
        parser.add_argument("--puerto", type=int, default=8000, help="puerto que se revisa en el diagnóstico")
        parser.add_argument("--sin-diagnostico", action="store_true")

    def handle(self, *args, **opts):
        inicio = time.monotonic()
        call_command("migrate", interactive=False, verbosity=0)
        self.stdout.write("Base de datos al día.")
        res = corte.cargar(usuario="instalacion", forzar=opts["forzar"])
        ins = res["instrumentos"]
        self.stdout.write(f"{res['nombre']}: {ins['creados']} instrumentos nuevos, {ins['versiones']} versiones.")
        for modulo, r in (res.get("modulos") or {}).items():
            self.stdout.write(f"  {modulo.upper()} cargado desde {r['version']}")
            for aviso in r["avisos"]:
                self.stdout.write(self.style.WARNING(f"    {aviso}"))
        for m in res["matrices"]:
            if m.get("error"):
                self.stdout.write(self.style.ERROR(f"  {m['archivo']}: {m['error']}"))
            else:
                self.stdout.write(f"  {m['archivo']}: {m['unidades']} unidades ({m['subsecciones']})")
        if not res["matrices"]:
            self.stdout.write("  El sistema ya tenía descripciones: la matriz no se volvió a importar (use --forzar).")
        self.stdout.write(f"  Fotografías copiadas a la carpeta: {res['fotografias']}")
        if not opts["sin_diagnostico"]:
            d = diagnostico.generar(opts["puerto"])
            ruta = diagnostico.escribir(d)
            self.stdout.write(f"Diagnóstico del equipo: {ruta}")
            for o in d["observaciones"]:
                self.stdout.write(f"  - {o}")
        self.stdout.write(self.style.SUCCESS(f"Instalación preparada en {time.monotonic() - inicio:.0f} s."))
