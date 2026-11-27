"""Bitácora de auditoría encadenada con SHA-256.

Cada evento guarda el hash del anterior; si alguien altera o borra una fila
directamente en la base de datos, la verificación de la cadena lo detecta.
"""
from __future__ import annotations

import threading

from django.db import transaction

_cerrojo = threading.Lock()
GENESIS = "0" * 64


def registrar(accion: str, descripcion: str, usuario="", objeto=None, datos=None):
    from ..models import EventoAuditoria

    nombre_usuario = getattr(usuario, "username", None) or (usuario if isinstance(usuario, str) else "")
    with _cerrojo, transaction.atomic():
        ultimo = EventoAuditoria.objects.order_by("-id").values_list("hash", flat=True).first()
        ev = EventoAuditoria(
            usuario=nombre_usuario or "",
            accion=accion,
            objeto=objeto.__class__.__name__ if objeto is not None else "",
            objeto_id=str(getattr(objeto, "pk", "") or ""),
            descripcion=descripcion[:500],
            datos=datos or {},
            hash_anterior=ultimo or GENESIS,
        )
        ev.hash = ev.calcular_hash()
        ev.save()
        return ev


def verificar_cadena(using: str = "default") -> dict:
    """Recorre la bitácora desde el inicio y devuelve el primer punto roto, si lo hay.

    `using` permite verificar otra base, por ejemplo una copia restaurada en la prueba de restauración.
    """
    from ..models import EventoAuditoria

    anterior = GENESIS
    total = 0
    for ev in EventoAuditoria.objects.using(using).order_by("id").iterator():
        total += 1
        if ev.hash_anterior != anterior:
            return {"integra": False, "total": total, "evento": ev.pk, "motivo": "Eslabón faltante o reordenado"}
        if ev.calcular_hash() != ev.hash:
            return {"integra": False, "total": total, "evento": ev.pk, "motivo": "Contenido alterado"}
        anterior = ev.hash
    return {"integra": True, "total": total, "evento": None, "motivo": ""}
