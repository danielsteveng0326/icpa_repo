#!/usr/bin/env python3
"""Utilidad de administración (migraciones, pruebas, comandos del acervo)."""
import os
import sys

# Python portable (embeddable) y modo aislado no agregan la carpeta del script a sys.path.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from nucleo.rutas import preparar_rutas


def main():
    preparar_rutas()
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "nucleo.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
