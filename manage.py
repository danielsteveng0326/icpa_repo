#!/usr/bin/env python3
"""Utilidad de administración (migraciones, pruebas, comandos del acervo)."""
import os
import sys

# Python portable (embeddable) y modo aislado no agregan la carpeta del script a sys.path.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from nucleo.rutas import preparar_rutas


def main():
    # Con la salida redirigida, Windows usa la página de códigos del sistema (cp1252), que no tiene «→»:
    # se reemplaza el carácter en lugar de fallar.
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(errors="replace")
    preparar_rutas()
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "nucleo.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
