from django.core.management.base import BaseCommand

from acervo.services import plano


class Command(BaseCommand):
    help = ("Recalcula la ubicación de las cajas con la estantería que está en el sistema (decisión 8.2). "
            "Las cajas verificadas en sitio no se mueven; las demás se ubican con la UBICACIÓN del equipo o con la "
            "lectura de la matriz, y cada caja conserva su ubicación original. El LED inicial de cada cuerpo se "
            "recalcula. Lo mismo ocurre al importar o al ajustar un estante en Estantería → Verificación en sitio. "
            "Se puede ejecutar varias veces sin efectos repetidos.")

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
