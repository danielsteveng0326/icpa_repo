#!/usr/bin/env python3
"""Arranque del SGD Acervo (Windows o Linux/Raspberry Pi).

    python servidor.py              sirve en el host y puerto de instancia/config.json
    python servidor.py --abrir      además abre el navegador del equipo
    python servidor.py --puerto 8080 --host 127.0.0.1

Usa waitress (servidor WSGI en Python puro, incluido en vendor/). Al iniciar aplica
las migraciones pendientes, de modo que actualizar el sistema es copiar la carpeta
nueva encima y volver a arrancar.
"""
import argparse
import os
import socket
import sys
import threading
import webbrowser

# Python portable (embeddable) y modo aislado no agregan la carpeta del script a sys.path.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from nucleo.rutas import INSTANCIA_DIR, preparar_rutas

preparar_rutas()
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "nucleo.settings")


def ip_local() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))  # no envía nada; solo elige la interfaz
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def main():
    import django
    from django.conf import settings

    django.setup()
    cfg = settings.CONFIG_LOCAL
    p = argparse.ArgumentParser(description="SGD Acervo, servidor local")
    p.add_argument("--host", default=cfg.get("host", "0.0.0.0"))
    p.add_argument("--puerto", type=int, default=int(cfg.get("puerto", 8000)))
    p.add_argument("--hilos", type=int, default=int(cfg.get("hilos", 4)))
    p.add_argument("--abrir", action="store_true", help="abrir el navegador al iniciar")
    args = p.parse_args()

    from django.core.management import call_command

    call_command("migrate", interactive=False, verbosity=0)

    from waitress import serve

    from nucleo.wsgi import application

    url_local = f"http://127.0.0.1:{args.puerto}/"
    print(f"\n  {settings.NOMBRE_PRODUCTO} {settings.VERSION}")
    print(f"  Datos en: {INSTANCIA_DIR}")
    print(f"  En este equipo:     {url_local}")
    if args.host in ("0.0.0.0", "::"):
        print(f"  En la red local:    http://{ip_local()}:{args.puerto}/")
    print("  Para detener: cierre esta ventana o presione Ctrl+C\n")
    if args.abrir:
        threading.Timer(1.5, lambda: webbrowser.open(url_local)).start()
    serve(application, host=args.host, port=args.puerto, threads=args.hilos, ident="SGD-Acervo",
          channel_timeout=120, clear_untrusted_proxy_headers=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
