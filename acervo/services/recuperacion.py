"""Restablecer la contraseña del administrador desde el navegador del propio servidor.

Equivale a `manage.py changepassword`, que exige estar en la consola del servidor, y
pide dos pruebas de acceso físico:

1. La petición llega desde el propio equipo (127.0.0.1 o ::1). waitress descarta las
   cabeceras de proxy (`clear_untrusted_proxy_headers`), así que la dirección no se falsifica.
2. Un código de un solo uso que el sistema escribe en `instancia/RECUPERAR_CLAVE.txt`,
   en el disco del servidor. Vence a los 15 minutos y se anula tras 5 intentos fallidos.

La base solo guarda la huella del código. Cada paso queda en la bitácora, nunca la clave.
"""
from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import secrets
from datetime import datetime, timedelta
from pathlib import Path

from django.conf import settings

from . import auditoria

MINUTOS_VIGENCIA = 15
MAX_INTENTOS_CODIGO = 5
ALFABETO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sin 0/O ni 1/I/L, para copiarlo a mano sin errores


def archivo_codigo() -> Path:
    return Path(settings.INSTANCIA_DIR) / "RECUPERAR_CLAVE.txt"


def _archivo_estado() -> Path:
    return Path(settings.INSTANCIA_DIR) / "tmp" / "recuperacion.json"


def es_local(request) -> bool:
    try:
        return ipaddress.ip_address(request.META.get("REMOTE_ADDR", "")).is_loopback
    except ValueError:
        return False


def _normalizar(codigo: str) -> str:
    return "".join(c for c in (codigo or "").upper() if c.isalnum())


def _huella(codigo: str) -> str:
    return hashlib.sha256(_normalizar(codigo).encode("utf-8")).hexdigest()


def _estado() -> dict | None:
    ruta = _archivo_estado()
    if not ruta.exists():
        return None
    try:
        estado = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        anular()
        return None
    if datetime.fromisoformat(estado["vence"]) < datetime.now():
        anular()
        return None
    return estado


def codigo_vigente() -> dict | None:
    """Vencimiento e intentos del código activo, o None si no hay ninguno."""
    return _estado()


def anular():
    for ruta in (archivo_codigo(), _archivo_estado()):
        try:
            ruta.unlink()
        except FileNotFoundError:
            pass


def emitir_codigo(ip: str = "") -> Path:
    """Escribe un código nuevo en el disco del servidor; el anterior deja de servir."""
    codigo = "-".join("".join(secrets.choice(ALFABETO) for _ in range(4)) for _ in range(3))
    vence = datetime.now() + timedelta(minutes=MINUTOS_VIGENCIA)
    estado = _archivo_estado()
    estado.parent.mkdir(parents=True, exist_ok=True)
    estado.write_text(json.dumps({"huella": _huella(codigo), "vence": vence.isoformat(timespec="seconds"),
                                  "intentos": 0}), encoding="utf-8")
    archivo_codigo().write_text(
        f"{settings.NOMBRE_PRODUCTO} · restablecer la contraseña del administrador\r\n\r\n"
        f"Código: {codigo}\r\n"
        f"Vence: {vence:%Y-%m-%d %H:%M}\r\n\r\n"
        "Escríbalo en la página «Restablecer la contraseña del administrador», en el navegador de este servidor.\r\n"
        "Sirve una sola vez. Si usted no lo pidió, borre este archivo y revise la bitácora.\r\n",
        encoding="utf-8")
    auditoria.registrar("recuperacion_clave", "Código para restablecer la contraseña del administrador emitido",
                        datos={"ip": ip, "vence": vence.isoformat(timespec="seconds")})
    return archivo_codigo()


def comprobar_codigo(codigo: str, ip: str = "") -> bool:
    """Compara sin revelar el código. Al quinto intento fallido el código se anula."""
    estado = _estado()
    if estado is None:
        return False
    if hmac.compare_digest(estado["huella"], _huella(codigo)):
        return True
    estado["intentos"] += 1
    auditoria.registrar("recuperacion_clave_fallida", "Código de recuperación incorrecto",
                        datos={"ip": ip, "intento": estado["intentos"]})
    if estado["intentos"] >= MAX_INTENTOS_CODIGO:
        anular()
    else:
        _archivo_estado().write_text(json.dumps(estado), encoding="utf-8")
    return False


def restablecer(usuario, clave_nueva: str, ip: str = ""):
    """Cambia la contraseña, anula el código y deja el evento (sin la clave) en la bitácora."""
    usuario.set_password(clave_nueva)
    usuario.save(update_fields=["password"])
    anular()
    auditoria.registrar("clave_restablecida",
                        f"Contraseña de «{usuario.username}» restablecida con el código del servidor",
                        usuario=usuario, datos={"ip": ip, "usuario": usuario.username})
