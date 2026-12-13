"""Diagnóstico del equipo donde corre el sistema (instalación y modo desarrollador).

Revisa lo que el sistema necesita en el servidor del Instituto (HP ProLiant ML110 Gen9,
Windows Server 2012 R2, 8 GB) o en cualquier otro equipo, sin instalar nada y sin
internet: versión del sistema operativo, procesador y memoria, espacio libre, Python y
SQLite, el componente de Windows que necesita el Python portable (Universal C Runtime,
actualización KB2999226), los navegadores instalados y el puerto.

`escribir` deja el resultado en `instancia/registros/diagnostico_AAAA-MM-DD.txt` (para
leerlo o imprimirlo) y en un .json que muestra el panel del desarrollador.
"""
from __future__ import annotations

import ctypes
import json
import os
import platform
import re
import shutil
import socket
import sqlite3
import sys
from pathlib import Path

from django.conf import settings
from django.utils import timezone

GB = 1024 ** 3


def _memoria_bytes() -> int | None:
    if sys.platform == "win32":
        class Estado(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        estado = Estado()
        estado.dwLength = ctypes.sizeof(Estado)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(estado)):
            return int(estado.ullTotalPhys)
        return None
    try:
        texto = Path("/proc/meminfo").read_text(encoding="ascii")
        m = re.search(r"MemTotal:\s+(\d+)\s+kB", texto)
        return int(m.group(1)) * 1024 if m else None
    except OSError:
        return None


def _procesador() -> str:
    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                return re.sub(r"\s+", " ", winreg.QueryValueEx(k, "ProcessorNameString")[0]).strip()
        except OSError:
            pass
    try:
        texto = Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace")
        m = re.search(r"model name\s*:\s*(.+)", texto) or re.search(r"Model\s*:\s*(.+)", texto)
        if m:
            return m.group(1).strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def _windows() -> str:
    if sys.platform != "win32":
        return ""
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as k:
            nombre = winreg.QueryValueEx(k, "ProductName")[0]
            try:
                compilacion = winreg.QueryValueEx(k, "CurrentBuild")[0]
            except OSError:
                compilacion = ""
            if nombre.startswith("Windows 10") and compilacion.isdigit() and int(compilacion) >= 22000:
                nombre = "Windows 11" + nombre[len("Windows 10"):]  # el registro de Windows 11 sigue diciendo «10»
            return f"{nombre} (compilación {compilacion})" if compilacion else nombre
    except OSError:
        return " ".join(platform.win32_ver()[:2])


def _version_en_carpeta(carpeta: Path) -> str:
    """Chrome y Edge guardan cada versión en una subcarpeta «109.0.5414.120»."""
    try:
        versiones = [d.name for d in carpeta.iterdir() if d.is_dir() and re.fullmatch(r"\d+(\.\d+){2,3}", d.name)]
    except OSError:
        return ""
    return max(versiones, key=lambda v: [int(x) for x in v.split(".")], default="")


def _version_firefox(carpeta: Path) -> str:
    try:
        texto = (carpeta / "application.ini").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    m = re.search(r"^Version=(.+)$", texto, re.M)
    return m.group(1).strip() if m else ""


def navegadores() -> list[dict]:
    """Navegadores encontrados: [{nombre, ruta, version, apto}]. Apto: Chrome/Edge 109+ o Firefox 115+."""
    if sys.platform != "win32":
        encontrados = []
        for nombre, ejecutable in (("Firefox", "firefox"), ("Chromium", "chromium"), ("Chromium", "chromium-browser"),
                                   ("Chrome", "google-chrome")):
            ruta = shutil.which(ejecutable)
            if ruta:
                encontrados.append({"nombre": nombre, "ruta": ruta, "version": "", "apto": True})
        return encontrados
    bases = [os.environ.get(v) for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
    candidatos = []
    for base in filter(None, bases):
        b = Path(base)
        candidatos += [("Chrome", b / "Google" / "Chrome" / "Application", "chrome.exe"),
                       ("Edge", b / "Microsoft" / "Edge" / "Application", "msedge.exe"),
                       ("Firefox", b / "Mozilla Firefox", "firefox.exe")]
    salida, vistos = [], set()
    for nombre, carpeta, exe in candidatos:
        ruta = carpeta / exe
        if not ruta.exists() or str(ruta).lower() in vistos:
            continue
        vistos.add(str(ruta).lower())
        version = _version_firefox(carpeta) if nombre == "Firefox" else _version_en_carpeta(carpeta)
        mayor = int(version.split(".")[0]) if version[:1].isdigit() else 0
        apto = mayor >= (115 if nombre == "Firefox" else 109) or not version
        salida.append({"nombre": nombre, "ruta": str(ruta), "version": version, "apto": apto})
    return salida


def _puerto(puerto: int) -> str:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        if s.connect_ex(("127.0.0.1", puerto)) == 0:
            return "en uso (el sistema u otro programa ya responde en ese puerto)"
    return "libre"


def generar(puerto: int = 8000) -> dict:
    from nucleo.rutas import INSTANCIA_DIR

    memoria = _memoria_bytes()
    disco = shutil.disk_usage(INSTANCIA_DIR)
    ucrt = None
    if sys.platform == "win32":
        sistema32 = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
        ucrt = (sistema32 / "ucrtbase.dll").exists()
    navs = navegadores()
    datos = {
        "fecha": timezone.localtime().strftime("%Y-%m-%d %H:%M"),
        "sistema": settings.NOMBRE_PRODUCTO, "version": settings.VERSION,
        "equipo": platform.node(),
        "sistema_operativo": _windows() or platform.platform(),
        "arquitectura": platform.machine(),
        "procesador": _procesador(), "nucleos": os.cpu_count(),
        "memoria_gb": round(memoria / GB, 1) if memoria else None,
        "carpeta_datos": str(INSTANCIA_DIR),
        "disco_libre_gb": round(disco.free / GB, 1), "disco_total_gb": round(disco.total / GB, 1),
        "python": platform.python_version(), "python_ruta": sys.executable,
        "sqlite": sqlite3.sqlite_version,
        "ucrt": ucrt, "navegadores": navs, "puerto": puerto, "estado_puerto": _puerto(puerto),
    }
    datos["observaciones"] = observaciones(datos)
    return datos


def observaciones(d: dict) -> list[str]:
    salida = []
    if d["memoria_gb"] is not None:
        salida.append(f"Memoria: {d['memoria_gb']} GB. " + (
            "Suficiente (el sistema usa menos de 300 MB)." if d["memoria_gb"] >= 2 else
            "Poca memoria: cierre otros programas mientras se usa el sistema."))
    salida.append(f"Espacio libre: {d['disco_libre_gb']} GB. " + (
        "Suficiente para la base, los respaldos y los objetos digitales." if d["disco_libre_gb"] >= 10 else
        "Poco espacio: los respaldos y los objetos digitales lo necesitan. Libere espacio o use otro disco."))
    if d["ucrt"] is False:
        salida.append("Falta el componente de Windows que necesita Python (Universal C Runtime, actualización "
                      "KB2999226). Instálelo desde la carpeta «instaladores» de la USB o con Windows Update.")
    aptos = [n for n in d["navegadores"] if n["apto"]]
    if aptos:
        salida.append("Navegador para el sistema: " + ", ".join(f"{n['nombre']} {n['version']}".strip() for n in aptos) + ".")
    else:
        salida.append("No hay un navegador actual (Chrome o Edge 109+, Firefox 115+). Internet Explorer no sirve: "
                      "instale Firefox ESR 115 desde la carpeta «instaladores» de la USB.")
    if not d["python"].startswith(("3.11", "3.12", "3.13")):
        salida.append(f"Python {d['python']}: el sistema está probado con Python 3.11 a 3.13.")
    return salida


def texto(d: dict) -> str:
    lineas = [
        f"DIAGNÓSTICO DEL EQUIPO · {d['sistema']} {d['version']}",
        f"Fecha: {d['fecha']}",
        "",
        f"Equipo ............. {d['equipo']}",
        f"Sistema operativo .. {d['sistema_operativo']} ({d['arquitectura']})",
        f"Procesador ......... {d['procesador']} · {d['nucleos']} núcleos lógicos",
        f"Memoria ............ {d['memoria_gb']} GB" if d["memoria_gb"] else "Memoria ............ no se pudo leer",
        f"Carpeta de datos ... {d['carpeta_datos']}",
        f"Disco .............. {d['disco_libre_gb']} GB libres de {d['disco_total_gb']} GB",
        f"Python ............. {d['python']} ({d['python_ruta']})",
        f"SQLite ............. {d['sqlite']}",
    ]
    if d["ucrt"] is not None:
        lineas.append(f"Universal C Runtime  {'presente' if d['ucrt'] else 'NO ENCONTRADO'} (ucrtbase.dll)")
    lineas.append(f"Puerto {d['puerto']} ......... {d['estado_puerto']}")
    lineas.append("Navegadores ........ " + ("; ".join(
        f"{n['nombre']} {n['version'] or ''}".strip() + ("" if n["apto"] else " (antiguo)") for n in d["navegadores"])
        or "ninguno actual (solo Internet Explorer)"))
    lineas += ["", "OBSERVACIONES"] + [f"- {o}" for o in d["observaciones"]]
    return "\n".join(lineas) + "\n"


def escribir(d: dict) -> Path:
    from nucleo.rutas import INSTANCIA_DIR

    carpeta = Path(INSTANCIA_DIR) / "registros"
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / f"diagnostico_{d['fecha'][:10]}.txt"
    ruta.write_text(texto(d), encoding="utf-8")
    (carpeta / "diagnostico_ultimo.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return ruta


def ultimo() -> dict | None:
    from nucleo.rutas import INSTANCIA_DIR

    ruta = Path(INSTANCIA_DIR) / "registros" / "diagnostico_ultimo.json"
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
