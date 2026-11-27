"""Verificación de la estantería en sitio, hecha desde el sistema (requisitos v2, 4.3).

El equipo recorre la sala con la página *Estantería → Verificación en sitio*:
  * ajusta el número de cada estante, cómo lo nombran los códigos viejos de la matriz y
    si el cuerpo 1 está a la izquierda o a la derecha;
  * en cada lugar (cuerpo, entrepaño, posición) elige la caja que encontró, o «vacío»;
  * marca los cuerpos que revisó.

Al guardar, las cajas que cambiaron de lugar y las confirmadas quedan «verificadas»: el
plano ya no las mueve al volver a importar la matriz. Las que estaban en un lugar revisado
y no aparecieron quedan «sin ubicar» hasta que alguien las ubique. Todo queda en la
bitácora con la signatura anterior y la nueva; la caja conserva su ubicación de la matriz.
"""
from __future__ import annotations

from collections import Counter, defaultdict

from django.db import transaction
from django.db.models import Count, Max, Q
from django.utils import timezone

from . import auditoria, plano


def etiqueta(caja) -> str:
    return f"{caja.sigla} {caja.numero}" if caja.sigla else f"Caja {caja.numero}"


def mapa() -> list[dict]:
    """Estantes con sus cuerpos en el orden en que se ven en la sala, y la caja de cada lugar."""
    from ..models import Caja, Estante

    conteos = dict(Caja.objects.annotate(n=Count("unidades")).values_list("pk", "n"))
    salida = []
    for est in Estante.objects.select_related("deposito").prefetch_related("cuerpos__cajas__subseccion"):
        cuerpos = sorted(est.cuerpos.all(), key=lambda c: c.numero, reverse=est.sentido == Estante.Sentido.DER_IZQ)
        bloques = []
        for cu in cuerpos:
            cajas = {(c.entrepano, c.posicion): c for c in cu.cajas.all()}
            orden = range(1, cu.entrepanos + 1) if cu.entrepano_1_arriba else range(cu.entrepanos, 0, -1)
            filas = [{"entrepano": e, "celdas": [
                {"posicion": p, "caja": cajas.get((e, p)), "n": conteos.get(cajas[(e, p)].pk, 0) if (e, p) in cajas else 0}
                for p in range(1, cu.cajas_por_entrepano + 1)]} for e in orden]
            bloques.append({"cuerpo": cu, "filas": filas, "cajas": len([k for k in cajas if k[0] <= cu.entrepanos])})
        salida.append({"estante": est, "cuerpos": bloques})
    return salida


def opciones() -> list[tuple[str, list[tuple[int, str]]]]:
    """Todas las cajas, agrupadas por subsección, para los selectores de la verificación."""
    from ..models import Caja

    grupos = defaultdict(list)
    for c in Caja.objects.select_related("subseccion").order_by("subseccion__orden", "numero"):
        grupos[c.subseccion.titulo if c.subseccion_id else "Sin subsección"].append((c.pk, etiqueta(c)))
    return list(grupos.items())


def sin_ubicar():
    from ..models import Caja

    return (Caja.objects.select_related("subseccion", "cuerpo__estante")
            .filter(Q(ubicacion_estado=Caja.EstadoUbicacion.SIN_UBICAR) | Q(entrepano__gte=plano.TEMPORAL))
            .order_by("subseccion__orden", "numero"))


def historial(limite: int = 10) -> list:
    from ..models import EventoAuditoria

    return list(EventoAuditoria.objects.filter(accion="verificacion_en_sitio").order_by("-id")[:limite])


def _nombre(usuario) -> str:
    return getattr(usuario, "get_full_name", lambda: "")() or getattr(usuario, "username", "") or str(usuario or "")


def configurar_estante(est, numero: int, numero_matriz: int | None, sentido: str, nombre: str, usuario="") -> list[str]:
    """Ajusta el estante desde la verificación en sitio. Devuelve la lista de cambios (vacía si no hubo)."""
    from ..models import Estante

    if numero < 1:
        raise ValueError("El número del estante debe ser 1 o mayor.")
    if Estante.objects.filter(deposito=est.deposito, numero=numero, cara=est.cara).exclude(pk=est.pk).exists():
        raise ValueError(f"Ya hay otro estante {numero} en el depósito {est.deposito.codigo}.")
    if sentido not in Estante.Sentido.values:
        raise ValueError("Elija si el cuerpo 1 está a la izquierda o a la derecha.")
    antes = {"signatura": est.signatura, "numero_matriz": est.numero_matriz, "sentido": est.get_sentido_display(),
             "nombre": est.nombre}
    est.numero, est.numero_matriz, est.sentido = numero, numero_matriz, sentido
    est.nombre = nombre.strip()[:80]
    despues = {"signatura": est.signatura, "numero_matriz": est.numero_matriz, "sentido": est.get_sentido_display(),
               "nombre": est.nombre}
    cambios = [f"{k}: {antes[k] or '—'} → {despues[k] or '—'}" for k in antes if antes[k] != despues[k]]
    if not cambios:
        return []
    with transaction.atomic():
        est.save()
        auditoria.registrar("estanteria", f"Estante ajustado en la verificación en sitio: {'; '.join(cambios)}",
                            usuario=usuario, objeto=est, datos={"antes": antes, "despues": despues})
    return cambios


def guardar(lugares: dict[tuple[int, int, int], int | None], revisados: set[int], usuario="") -> dict:
    """Registra lo encontrado en sitio.

    `lugares`: {(pk del cuerpo, entrepaño, posición): pk de la caja o None si está vacío} para cada lugar de la
    página. `revisados`: pk de los cuerpos que el equipo revisó completos.
    """
    from ..models import Caja, Cuerpo

    cuenta = Counter(pk for pk in lugares.values() if pk)
    cajas = {c.pk: c for c in Caja.objects.select_related("cuerpo__estante", "subseccion")}
    repetidas = [etiqueta(cajas[pk]) for pk, n in cuenta.items() if n > 1 and pk in cajas]
    if repetidas:
        raise ValueError("Una caja no puede estar en dos lugares: " + ", ".join(sorted(repetidas)) + ".")
    desconocidas = [pk for pk in cuenta if pk not in cajas]
    if desconocidas:
        raise ValueError("Se eligió una caja que ya no existe; recargue la página.")
    cuerpos = {cu.pk: cu for cu in Cuerpo.objects.select_related("estante").filter(
        pk__in={k[0] for k in lugares} | set(revisados))}
    for (cu_pk, ent, pos) in lugares:
        cu = cuerpos.get(cu_pk)
        if cu is None or not (1 <= ent <= cu.entrepanos and 1 <= pos <= cu.cajas_por_entrepano):
            raise ValueError("La página no coincide con la estantería actual; recárguela.")

    destino = {pk: (cuerpos[cu_pk], ent, pos) for (cu_pk, ent, pos), pk in lugares.items() if pk}
    en_la_pagina = {c.pk for c in cajas.values() if (c.cuerpo_id, c.entrepano, c.posicion) in lugares}
    retiradas = sorted(en_la_pagina - set(destino), key=lambda pk: (cajas[pk].sigla, cajas[pk].numero))
    movidas = [(cajas[pk], cu, ent, pos) for pk, (cu, ent, pos) in destino.items()
               if (cajas[pk].cuerpo_id, cajas[pk].entrepano, cajas[pk].posicion) != (cu.pk, ent, pos)]
    confirmadas = [cajas[pk] for pk, (cu, _, _) in destino.items()
                   if cu.pk in revisados and pk not in {c.pk for c, *_ in movidas}]
    informe = {
        "movidas": [{"caja": etiqueta(c), "antes": f"{c.signatura} posición {c.posicion}",
                     "despues": f"{cu.signatura}-EN{ent} posición {pos}"} for c, cu, ent, pos in movidas],
        "confirmadas": [f"{etiqueta(c)} en {c.signatura}" for c in confirmadas],
        "sin_ubicar": [f"{etiqueta(cajas[pk])} (estaba en {cajas[pk].signatura})" for pk in retiradas],
        "cuerpos_revisados": sorted(cuerpos[pk].signatura for pk in revisados if pk in cuerpos),
    }
    if not (movidas or confirmadas or retiradas):
        return informe

    hoy, quien = timezone.localdate(), _nombre(usuario)
    with transaction.atomic():
        base = max(plano.TEMPORAL - 1, Caja.objects.aggregate(m=Max("entrepano"))["m"] or 0) + 1
        traslados = list(movidas)
        # Las que no aparecieron quedan en un entrepaño de paso de su cuerpo, sin ubicar.
        for k, pk in enumerate(retiradas):
            c = cajas[pk]
            traslados.append((c, c.cuerpo, base + len(movidas) + len(retiradas) + k, 1))
        plano.mover(traslados, paso=base)
        verificadas = [c.pk for c, *_ in movidas] + [c.pk for c in confirmadas]
        Caja.objects.filter(pk__in=verificadas).update(
            ubicacion_estado=Caja.EstadoUbicacion.VERIFICADA, verificada_el=hoy, verificada_por=quien[:150])
        Caja.objects.filter(pk__in=retiradas).update(
            ubicacion_estado=Caja.EstadoUbicacion.SIN_UBICAR, verificada_el=hoy, verificada_por=quien[:150])
        partes = []
        if movidas:
            partes.append(f"{len(movidas)} cajas cambiaron de lugar")
        if confirmadas:
            partes.append(f"{len(confirmadas)} confirmadas")
        if retiradas:
            partes.append(f"{len(retiradas)} sin ubicar")
        auditoria.registrar("verificacion_en_sitio", "Verificación en sitio: " + ", ".join(partes),
                            usuario=usuario, datos=informe)
    return informe
