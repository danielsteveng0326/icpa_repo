#!/usr/bin/env python3
"""Comprueba que el paquete del SGD Acervo llegó completo y sin alteraciones.

Solo usa la biblioteca estándar de Python: funciona antes de instalar nada.

    python\\python.exe scripts\\verificar_paquete.py        (Windows, con el Python portable)
    python3 scripts/verificar_paquete.py                   (Linux / Raspberry Pi)
    python3 scripts/verificar_paquete.py /ruta/al/paquete  (otra carpeta)

Lee SHA256SUMS.txt en la raíz del paquete, recalcula la huella SHA-256 de cada archivo
y avisa si alguno falta o cambió. Termina con código 0 si todo está bien y 1 si no.
"""
import hashlib
import sys
from pathlib import Path


def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()


def verificar(raiz: Path) -> tuple[int, list[str], list[str]]:
    sumas = raiz / "SHA256SUMS.txt"
    if not sumas.exists():
        return 0, ["No se encontró SHA256SUMS.txt: este no es un paquete de instalación del SGD Acervo."], []
    faltan, distintos, total = [], [], 0
    for linea in sumas.read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        esperado, rel = linea.split("  ", 1)
        total += 1
        archivo = raiz / rel
        if not archivo.exists():
            faltan.append(rel)
        elif sha256(archivo) != esperado:
            distintos.append(rel)
    return total, faltan, distintos


def main() -> int:
    raiz = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    total, faltan, distintos = verificar(raiz)
    if total == 0 and faltan:
        print(faltan[0])
        return 1
    for rel in faltan:
        print(f"FALTA     {rel}")
    for rel in distintos:
        print(f"ALTERADO  {rel}")
    if faltan or distintos:
        print(f"Paquete con problemas: {len(faltan)} archivos faltan y {len(distintos)} cambiaron, de {total}.")
        return 1
    print(f"Paquete íntegro: {total} archivos verificados con SHA-256.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
