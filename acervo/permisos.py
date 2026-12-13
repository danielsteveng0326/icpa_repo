"""Roles del sistema (pregunta 8.6; decisión de Daniel del 2026-12-13).

* Desarrollador (superusuario, «modo desarrollador»): todo, incluida la parte técnica:
  apariencia técnica (colores, tema, fondo, código del repositorio, dirección en la red),
  luces de la estantería, IA local, geometría de estantes y cuerpos, y las cuentas de
  desarrollador. Es quien instala y mantiene el sistema.
* Administrador (grupo «Administrador»): el archivista. Maneja el sistema completo
  menos lo técnico: usuarios y accesos, institución y consulta pública, fotografías,
  instrumentos archivísticos, importación, exportes, respaldos y bitácora.
* Descriptor (grupo «Descriptor»): una cuenta por persona del equipo. Describe, edita,
  cambia estados, registra consultas y objetos digitales, revisa la calidad de datos,
  marca datos sensibles, valida la clasificación y hace la verificación en sitio.
* Consulta libre: sin cuenta y de solo lectura, si la consulta pública está activa.

Cada rol incluye lo del rol de abajo. Así la bitácora muestra quién hizo cada cambio.
"""
from __future__ import annotations

import functools

from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse

GRUPO_DESCRIPTOR = "Descriptor"
GRUPO_ADMINISTRADOR = "Administrador"

DESARROLLADOR, ADMINISTRADOR, DESCRIPTOR, PUBLICO = "desarrollador", "administrador", "descriptor", "publico"
NOMBRES_ROL = {
    DESARROLLADOR: "Desarrollador",
    ADMINISTRADOR: "Administrador",
    DESCRIPTOR: "Descriptor",
    PUBLICO: "Consulta libre",
}
# Roles que una cuenta puede tener y quién puede asignarlos.
ROLES_ASIGNABLES = {
    ADMINISTRADOR: (DESCRIPTOR, ADMINISTRADOR),
    DESARROLLADOR: (DESCRIPTOR, ADMINISTRADOR, DESARROLLADOR),
}


def _activo(usuario) -> bool:
    return bool(usuario and getattr(usuario, "is_authenticated", False) and usuario.is_active)


def _grupos(usuario) -> set[str]:
    cache = getattr(usuario, "_grupos_sgd", None)
    if cache is None:
        cache = set(usuario.groups.values_list("name", flat=True))
        usuario._grupos_sgd = cache
    return cache


def es_desarrollador(usuario) -> bool:
    return _activo(usuario) and usuario.is_superuser


def es_administrador(usuario) -> bool:
    return es_desarrollador(usuario) or (_activo(usuario) and GRUPO_ADMINISTRADOR in _grupos(usuario))


es_admin = es_administrador  # nombre anterior, usado en vistas y plantillas


def es_descriptor(usuario) -> bool:
    return _activo(usuario) and GRUPO_DESCRIPTOR in _grupos(usuario)


def puede_describir(usuario) -> bool:
    return es_administrador(usuario) or es_descriptor(usuario)


def puede_ingresar(usuario) -> bool:
    return puede_describir(usuario)


def rol(usuario) -> str:
    if es_desarrollador(usuario):
        return DESARROLLADOR
    if es_administrador(usuario):
        return ADMINISTRADOR
    if es_descriptor(usuario):
        return DESCRIPTOR
    return PUBLICO


def rol_de_cuenta(usuario) -> str:
    """Rol de una cuenta aunque esté desactivada (para la lista de usuarios)."""
    if usuario.is_superuser:
        return DESARROLLADOR
    grupos = set(usuario.groups.values_list("name", flat=True))
    if GRUPO_ADMINISTRADOR in grupos:
        return ADMINISTRADOR
    if GRUPO_DESCRIPTOR in grupos:
        return DESCRIPTOR
    return ""


def nombre_rol(usuario) -> str:
    return NOMBRES_ROL[rol(usuario)]


def asignar_rol(cuenta, nuevo: str) -> None:
    """Deja la cuenta con un solo rol: Descriptor, Administrador o Desarrollador (superusuario)."""
    from django.contrib.auth.models import Group

    descriptor, _ = Group.objects.get_or_create(name=GRUPO_DESCRIPTOR)
    administrador, _ = Group.objects.get_or_create(name=GRUPO_ADMINISTRADOR)
    cuenta.groups.remove(descriptor, administrador)
    cuenta.is_superuser = cuenta.is_staff = nuevo == DESARROLLADOR
    cuenta.save(update_fields=["is_superuser", "is_staff"])
    if nuevo == ADMINISTRADOR:
        cuenta.groups.add(administrador)
    elif nuevo == DESCRIPTOR:
        cuenta.groups.add(descriptor)
    if hasattr(cuenta, "_grupos_sgd"):
        del cuenta._grupos_sgd


def nombre_de(usuario) -> str:
    """Nombre para «Descrito por»: nombre completo y usuario, o solo el usuario."""
    if not usuario or not getattr(usuario, "is_authenticated", False):
        return ""
    completo = usuario.get_full_name().strip()
    return f"{completo} ({usuario.username})" if completo else usuario.username


def _exigir(prueba, aviso: str):
    def decorador(vista):
        @functools.wraps(vista)
        def envoltura(request, *a, **kw):
            if not prueba(request.user):
                if puede_describir(request.user):
                    # Tiene sesión pero no el rol: no se le pide ingresar de nuevo.
                    messages.error(request, aviso)
                    return redirect("acervo:inicio")
                messages.info(request, aviso)
                return redirect(f"{reverse('acervo:ingresar')}?next={request.get_full_path()}")
            return vista(request, *a, **kw)

        return envoltura

    return decorador


requiere_desarrollador = _exigir(es_desarrollador, "Esta sección es del modo desarrollador (parte técnica del sistema).")
requiere_admin = _exigir(es_administrador, "Esta sección es del administrador del sistema.")
requiere_descriptor = _exigir(puede_describir, "Esta sección requiere iniciar sesión con una cuenta del equipo.")
