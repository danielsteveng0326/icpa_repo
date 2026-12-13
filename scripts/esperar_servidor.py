#!/usr/bin/env python3
"""Espera a que el SGD Acervo responda (lo usa INSTALAR.bat). Solo biblioteca estándar.

    python scripts/esperar_servidor.py [puerto] [ruta] [segundos]

Termina con 0 cuando la página responde (aunque redirija) y con 1 si no responde a tiempo.
"""
import sys
import time
import urllib.error
import urllib.request


def main() -> int:
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    ruta = sys.argv[2] if len(sys.argv) > 2 else "/"
    limite = time.monotonic() + float(sys.argv[3] if len(sys.argv) > 3 else 90)
    url = f"http://127.0.0.1:{puerto}{ruta}"
    while time.monotonic() < limite:
        try:
            with urllib.request.urlopen(url, timeout=10) as r:
                print(f"  {url} responde (HTTP {r.status}).")
                return 0
        except urllib.error.HTTPError as e:
            print(f"  {url} responde (HTTP {e.code}).")
            return 0 if e.code < 500 else 1
        except (urllib.error.URLError, OSError):
            time.sleep(1)
    print(f"  {url} no respondió a tiempo.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
