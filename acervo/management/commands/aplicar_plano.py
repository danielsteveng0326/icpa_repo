from django.core.management.base import BaseCommand

from acervo.services import plano


class Command(BaseCommand):
    help = ("Ajusta estantes, cuerpos y cajas al plano del depósito (datos/plano_deposito.json; decisión 8.2). "
            "Cada caja se ubica con la lectura de la matriz o con la excepción registrada tras la verificación en "
            "sitio, y conserva su ubicación original. Se puede ejecutar varias veces sin efectos repetidos.")

    def handle(self, *args, **opts):
        res = plano.aplicar(usuario="comando aplicar_plano")
        self.stdout.write(f"Estantes creados: {res['estantes_creados']} · cuerpos creados: {res['cuerpos_creados']} "
                          f"· cuerpos ajustados: {res['cuerpos_ajustados']}")
        for r in res["reubicadas"]:
            self.stdout.write(f"  Caja {r['caja']} {r['subseccion']}: {r['antes']} → {r['despues']} ({r['regla']})")
        for r in res["choques"]:
            self.stdout.write(self.style.WARNING(f"  Caja {r['caja']} {r['subseccion']}: pedía {r['deseado']}, quedó en {r['asignado']}"))
        for r in res["sin_lugar"]:
            self.stdout.write(self.style.WARNING(f"  Caja {r['caja']} {r['subseccion']} sin lugar en el plano ({r['matriz']})"))
        for r in res["retirados"]:
            self.stdout.write(f"  {r}")
        if not (res["reubicadas"] or res["estantes_creados"] or res["cuerpos_creados"] or res["cuerpos_ajustados"]
                or res["retirados"]):
            self.stdout.write("La estantería ya coincide con el plano.")
