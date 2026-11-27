"""Paquete de instalación sin internet (RNF-03: instalar desde una memoria en menos de 10 minutos).

Arma un .zip con el sistema listo para copiar al servidor: código, dependencias de
vendor/, datos de arranque y documentación. Si se le da el paquete *embeddable* de
Python para Windows, lo incluye ya ajustado (lo mismo que hace
scripts/preparar_python_portable.bat). Cada archivo lleva su huella en SHA256SUMS.txt,
que se comprueba en el destino con scripts/verificar_paquete.py.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import zipfile
from datetime import datetime
from pathlib import Path

from django.conf import settings

EXCLUIR_CARPETAS = {".git", ".github", "instancia", "python", "__pycache__", "respaldos", "media", ".claude", ".venv",
                    "venv", "node_modules", "propuestas", ".idea", ".vscode"}
EXCLUIR_ARCHIVOS = {"CLAUDE.md", "requisitos_sistema_v2.md", ".DS_Store", "Thumbs.db", ".gitattributes", ".gitignore"}
EXCLUIR_EXTENSIONES = {".pyc", ".pyo", ".log", ".sqlite3", ".sqlite3-wal", ".sqlite3-shm", ".parcial"}

LEEME = """SGD Acervo {version} · paquete de instalación sin internet
Archivo Histórico de El Carmen de Viboral · {fecha}

Windows Server 2012 R2 (o Windows 10/11), unos 10 minutos:
  1. Copie la carpeta «{carpeta}» a D:\\ y cámbiele el nombre a D:\\SGD-Acervo
     (los datos quedarán en D:\\SGD-Acervo\\instancia).
  2. Compruebe que el paquete llegó completo:
       {python_cmd} scripts\\verificar_paquete.py
     Debe terminar con «Paquete íntegro».
  3. {paso_python}
  4. Doble clic en iniciar.bat y abra http://127.0.0.1:8000 en el navegador del servidor.
     El asistente crea la cuenta de administrador y ofrece cargar la matriz del Fondo Alcaldía.
  5. Como Administrador, ejecute scripts\\inicio_automatico_windows.bat (arranque con Windows y
     respaldo diario a las 6:00 p. m.) y abra el puerto 8000 en el firewall (ver docs\\05-instalacion.md).

Raspberry Pi / Linux (Python 3.11 a 3.13):
  python3 scripts/verificar_paquete.py && python3 servidor.py

Actualizar una instalación existente: detenga el sistema, reemplace todo EXCEPTO la carpeta
«instancia» y vuelva a arrancar; las migraciones se aplican solas y conservan los datos.

Si Python no arranca con un error sobre «api-ms-win-crt-runtime», instale la actualización
KB2999226 de Windows Server 2012 R2 (Universal C Runtime).
"""


def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()


def archivos_proyecto(raiz: Path | None = None) -> list[Path]:
    raiz = Path(raiz or settings.BASE_DIR)
    salida = []
    for p in sorted(raiz.rglob("*")):
        rel = p.relative_to(raiz)
        if any(parte in EXCLUIR_CARPETAS for parte in rel.parts):
            continue
        if p.is_dir() or p.name in EXCLUIR_ARCHIVOS or p.suffix in EXCLUIR_EXTENSIONES:
            continue
        if p.name.startswith("SGD-Acervo_") and p.suffix == ".zip":
            continue
        salida.append(p)
    return salida


def commit_git(raiz: Path | None = None) -> str:
    raiz = Path(raiz or settings.BASE_DIR)
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=raiz, capture_output=True, text=True, timeout=10)
        if commit.returncode != 0:
            return ""
        cambios = subprocess.run(["git", "status", "--porcelain"], cwd=raiz, capture_output=True, text=True, timeout=10)
        return commit.stdout.strip() + (" (con cambios sin guardar en git)" if cambios.stdout.strip() else "")
    except (OSError, subprocess.SubprocessError):
        return ""


def _ajustar_pth(contenido: str) -> str:
    """Agrega la raíz del sistema y vendor/ al ._pth del Python embeddable."""
    lineas = contenido.splitlines()
    for extra in ("..", "..\\vendor"):
        if extra not in lineas:
            lineas.append(extra)
    return "\r\n".join(lineas) + "\r\n"


def empaquetar(salida: Path, python_zip: Path | None = None, raiz: Path | None = None) -> dict:
    raiz = Path(raiz or settings.BASE_DIR)
    fecha = datetime.now().strftime("%Y-%m-%d")
    carpeta = f"SGD-Acervo_{settings.VERSION}_{fecha}"
    salida = Path(salida)
    salida.mkdir(parents=True, exist_ok=True)
    destino = salida / f"{carpeta}.zip"
    huellas: dict[str, str] = {}
    version_python = ""
    parcial = destino.with_suffix(".zip.parcial")
    with zipfile.ZipFile(parcial, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in archivos_proyecto(raiz):
            rel = p.relative_to(raiz).as_posix()
            z.write(p, f"{carpeta}/{rel}")
            huellas[rel] = sha256(p)
        if python_zip:
            with zipfile.ZipFile(python_zip) as py:
                for info in py.infolist():
                    if info.is_dir():
                        continue
                    datos = py.read(info.filename)
                    if info.filename.endswith("._pth"):
                        datos = _ajustar_pth(datos.decode("utf-8")).encode("utf-8")
                        version_python = info.filename.replace("._pth", "")
                    rel = f"python/{info.filename}"
                    z.writestr(f"{carpeta}/{rel}", datos)
                    huellas[rel] = hashlib.sha256(datos).hexdigest()
        sumas = "".join(f"{h}  {rel}\n" for rel, h in sorted(huellas.items()))
        z.writestr(f"{carpeta}/SHA256SUMS.txt", sumas)
        manifiesto = {
            "producto": settings.NOMBRE_PRODUCTO, "version": settings.VERSION, "fecha": fecha,
            "commit": commit_git(raiz), "archivos": len(huellas), "python_incluido": version_python,
            "sha256_de_SHA256SUMS": hashlib.sha256(sumas.encode("utf-8")).hexdigest(),
        }
        z.writestr(f"{carpeta}/MANIFIESTO.json", json.dumps(manifiesto, indent=2, ensure_ascii=False))
        z.writestr(f"{carpeta}/LEEME_INSTALACION.txt", LEEME.format(
            version=settings.VERSION, fecha=fecha, carpeta=carpeta,
            python_cmd="python\\python.exe" if version_python else "python",
            paso_python=("El Python portable ya viene en la carpeta python\\ y listo para usar."
                         if version_python else
                         "Descomprima el paquete «Windows embeddable package (64-bit)» de Python 3.12 o 3.13 en "
                         "D:\\SGD-Acervo\\python y ejecute scripts\\preparar_python_portable.bat."),
        ).replace("\n", "\r\n"))
    parcial.replace(destino)
    manifiesto["ruta"] = str(destino)
    manifiesto["sha256"] = sha256(destino)
    manifiesto["tamano"] = destino.stat().st_size
    return manifiesto
