from django.core.management.base import BaseCommand

from acervo.services import plano


class Command(BaseCommand):
    help = ("Ajusta los estantes al plano del depósito (datos/plano_deposito.json, tomado de la fotografía de la sala). "
            "Las cajas que la matriz ubica fuera del estante siguen en el estante siguiente y guardan su ubicación "
            "original en las notas. Se puede ejecutar varias veces sin efectos repetidos.")

    def handle(self, *args, **opts):
        res = plano.aplicar(usuario="comando aplicar_plano")
        self.stdout.write(f"Estantes creados: {res['estantes_creados']} · ajustados: {res['estantes_ajustados']}")
        for r in res["reubicadas"]:
            self.stdout.write(f"  Caja {r['caja']}: {r['matriz']} → {r['plano']}")
        for r in res["sin_lugar"]:
            self.stdout.write(self.style.WARNING(f"  Caja {r['caja']} sin lugar en el plano ({r['matriz']})"))
        if not (res["reubicadas"] or res["estantes_creados"] or res["estantes_ajustados"]):
            self.stdout.write("La estantería ya coincide con el plano.")
