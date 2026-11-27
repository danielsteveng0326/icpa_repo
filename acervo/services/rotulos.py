"""Rótulos de caja con QR (RF-20; actividad 5.3).

Un rótulo de media carta por caja, dos por hoja (decisión de Daniel), con los datos
de rotulación del Acuerdo AGN 001 de 2024, art. 4.3.1.8, num. 6 (fondo, sección,
serie, fechas extremas, caja y carpeta) y la ubicación ES-CU-EN. El QR lleva el
enlace a la página de la caja en la red local; se usa el identificador interno,
que no cambia aunque la caja se reubique. El QR se genera con segno (Python puro,
incluido en vendor/), sin conexión a internet.
"""
from __future__ import annotations

import io
import re
from collections import Counter

from django.urls import reverse

from ..models import Configuracion, Nivel

UNIDADES = (Nivel.UNIDAD, Nivel.EXPEDIENTE)
LOCALES = ("127.0.0.1", "localhost", "::1", "testserver")


def rango(texto: str) -> list[int]:
    """«1-10, 12» → [1, ..., 10, 12]."""
    numeros = set()
    for parte in re.split(r"[,;\s]+", texto or ""):
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", parte)
        if m:
            a, b = int(m.group(1)), int(m.group(2) or m.group(1))
            numeros.update(range(min(a, b), min(max(a, b), min(a, b) + 500) + 1))
    return sorted(numeros)


def direccion_base(request) -> tuple[str, bool]:
    """(dirección del sistema, si está fijada en Configuración). Sin fijar se deduce de la red."""
    cfg = Configuracion.actual()
    if cfg.direccion_red.strip():
        return cfg.direccion_red.strip().rstrip("/"), True
    host = request.get_host().split(":")[0]
    if host not in LOCALES:
        return f"{request.scheme}://{request.get_host()}", False
    from nucleo.rutas import ip_local

    return f"http://{ip_local()}:{request.get_port()}", False


def qr_svg(texto: str) -> str:
    import segno

    salida = io.BytesIO()
    segno.make(texto, error="m").save(salida, kind="svg", scale=5, border=2, xmldecl=False, svgns=True, nl=False,
                                      title="Código QR de la caja")
    return salida.getvalue().decode("utf-8")


def compactar(numeros) -> str:
    """[1, 2, 3, 5, 7, 8] → «1–3, 5, 7–8»."""
    numeros = sorted(set(numeros))
    if not numeros:
        return ""
    tramos, inicio, anterior = [], numeros[0], numeros[0]
    for n in numeros[1:] + [None]:
        if n is not None and n == anterior + 1:
            anterior = n
            continue
        tramos.append(str(inicio) if inicio == anterior else f"{inicio}–{anterior}")
        if n is not None:
            inicio = anterior = n
    return ", ".join(tramos)


def datos_rotulo(caja, base: str) -> dict:
    from .codigos import numero_legajo

    cfg = Configuracion.actual()
    unidades = list(caja.unidades.filter(nivel__in=UNIDADES).select_related("padre").values(
        "anio_inicial", "anio_final", "legajo", "folios", "padre__titulo", "padre__nivel"))
    anios = [a for u in unidades for a in (u["anio_inicial"], u["anio_final"]) if a]
    legajos = [numero_legajo(u["legajo"]) for u in unidades if u["legajo"]]
    series = Counter(u["padre__titulo"] for u in unidades if u["padre__nivel"] in (Nivel.SERIE, Nivel.SUBSERIE))
    sub = caja.subseccion
    fondo = caja.fondo or (sub.fondo if sub else None)
    seccion = sub.padre if sub and sub.padre_id else None
    repo = cfg.codigo_repositorio or "CO170-AN-AHCV"
    codigo = "-".join(x for x in (repo, fondo.sigla if fondo else "", sub.sigla if sub else "", f"C{caja.numero:04d}") if x)
    url = f"{base}{reverse('acervo:caja', args=[caja.pk])}"
    return {
        "caja": caja, "institucion": cfg.nombre_institucion, "repositorio": repo.split("-")[-1],
        "fondo": fondo.titulo if fondo else "", "seccion": seccion.titulo if seccion else "",
        "subseccion": sub.titulo if sub else "", "provisional": bool(sub and sub.provisional),
        "codigo_caja": codigo, "signatura": caja.signatura, "posicion": caja.posicion,
        "fechas": (f"{min(anios)}–{max(anios)}" if min(anios) != max(anios) else str(min(anios))) if anios else "s. f.",
        "legajos": compactar(legajos), "unidades": len(unidades), "folios": sum(u["folios"] or 0 for u in unidades),
        "series": [(s, n) for s, n in series.most_common(4)], "mas_series": max(0, len(series) - 4),
        "url": url, "qr": qr_svg(url),
    }
