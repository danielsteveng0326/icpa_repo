"""Rutas del sistema y carga de dependencias empaquetadas.

Todo el sistema vive en una sola carpeta portable:

    sgd-acervo/
      vendor/      dependencias Python puras (Django, waitress, openpyxl...)
      instancia/   datos vivos: base SQLite, archivos, respaldos, registros
                   (se puede mover a otro disco con la variable SGD_DATOS)

No se instala nada con pip en el equipo de destino.
"""
import os
import socket
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
VENDOR_DIR = BASE_DIR / "vendor"
INSTANCIA_DIR = Path(os.environ.get("SGD_DATOS", BASE_DIR / "instancia")).resolve()


def preparar_rutas() -> None:
    """Pone vendor/ y la raíz del proyecto al frente de sys.path."""
    for ruta in (str(BASE_DIR), str(VENDOR_DIR)):
        if ruta not in sys.path:
            sys.path.insert(0, ruta)
    for sub in ("", "media", "respaldos", "registros", "exportes", "tmp", "static_publicado", "fotografias"):
        (INSTANCIA_DIR / sub).mkdir(parents=True, exist_ok=True)


def ip_local() -> str:
    """Dirección de este equipo en la red local (no envía nada: solo elige la interfaz)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"
