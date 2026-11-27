"""Perfiles del sistema (pregunta 8.6, decisión de Daniel del 25 de noviembre de 2026).

* Administrador (superusuario): todo, incluidos importación, exportación,
  respaldos, bitácora, configuración, luces, IA, estantería y usuarios.
* Descriptor (grupo «Descriptor»): una cuenta por persona del equipo. Crea y
  edita descripciones, cambia su estado, registra consultas y objetos digitales,
  revisa la calidad de datos, marca datos sensibles y valida la clasificación.
  Así la bitácora muestra quién hizo cada cambio.
* Consulta pública: anónima y de solo lectura, si está activa en Configuración.
"""
from __future__ import annotations

import functools

from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse

GRUPO_DESCRIPTOR = "Descriptor"


def es_admin(usuario) -> bool:
    return bool(usuario and usuario.is_authenticated and usuario.is_active and usuario.is_superuser)


def es_descriptor(usuario) -> bool:
    if not (usuario and usuario.is_authenticated and usuario.is_active):
        return False
    cache = getattr(usuario, "_es_descriptor", None)
    if cache is None:
        cache = usuario.groups.filter(name=GRUPO_DESCRIPTOR).exists()
        usuario._es_descriptor = cache
    return cache


def puede_describir(usuario) -> bool:
    return es_admin(usuario) or es_descriptor(usuario)


def puede_ingresar(usuario) -> bool:
    return puede_describir(usuario)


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
                messages.info(request, aviso)
                return redirect(f"{reverse('acervo:ingresar')}?next={request.get_full_path()}")
            return vista(request, *a, **kw)

        return envoltura

    return decorador


requiere_admin = _exigir(es_admin, "Esta sección requiere iniciar sesión como administrador.")
requiere_descriptor = _exigir(puede_describir, "Esta sección requiere iniciar sesión con una cuenta del equipo.")
