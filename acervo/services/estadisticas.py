"""Indicadores del acervo (tablero e informe de análisis)."""
from __future__ import annotations

from collections import Counter

from django.db.models import Count, Max, Min, Q, Sum

from ..models import Caja, Estado, LoteImportacion, Nivel, UnidadDescripcion


def resumen() -> dict:
    unidades = UnidadDescripcion.objects.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE])
    agg = unidades.aggregate(min=Min("anio_inicial"), max=Max("anio_final"), folios=Sum("folios"))
    return {
        "fondos": UnidadDescripcion.objects.filter(nivel=Nivel.FONDO).count(),
        "series": UnidadDescripcion.objects.filter(nivel__in=[Nivel.SERIE, Nivel.SUBSERIE]).count(),
        "unidades": unidades.count(),
        "cajas": Caja.objects.count(),
        "folios": agg["folios"] or 0,
        "anio_min": agg["min"],
        "anio_max": agg["max"],
        "con_alertas": unidades.exclude(alertas_calidad=[]).count(),
        "propuestas": UnidadDescripcion.objects.filter(clasificacion_propuesta=True).count(),
        "en_consulta": unidades.filter(estado=Estado.EN_CONSULTA).count(),
        "restringidas": unidades.exclude(nivel_acceso="publico").count(),
    }


def por_decada() -> list[tuple[str, int]]:
    c = Counter()
    for a in UnidadDescripcion.objects.filter(nivel=Nivel.UNIDAD, anio_inicial__isnull=False).values_list("anio_inicial", flat=True):
        c[a // 10 * 10] += 1
    return [(f"{k}s", v) for k, v in sorted(c.items())]


def por_serie(limite: int = 30) -> list[dict]:
    return list(
        UnidadDescripcion.objects.filter(nivel=Nivel.SERIE)
        .annotate(n=Count("hijos"))
        .order_by("-n")
        .values("id", "titulo", "codigo_ccd", "n", "anio_inicial", "anio_final", "padre__titulo")[:limite]
    )


def alertas_por_tipo() -> Counter:
    c = Counter()
    for lista in UnidadDescripcion.objects.exclude(alertas_calidad=[]).values_list("alertas_calidad", flat=True):
        for a in lista or []:
            c[a.get("tipo", "otro")] += 1
    return c


def top_terminos(campo: str, limite: int = 15) -> list[tuple[str, int]]:
    c = Counter()
    seps = {"lugares": ";", "temas": ",", "nombres": "/"}
    for v in UnidadDescripcion.objects.filter(nivel=Nivel.UNIDAD).exclude(**{campo: ""}).values_list(campo, flat=True):
        for p in v.replace("-", seps[campo]).split(seps[campo]):
            p = p.strip(" .;,")
            if len(p) > 2:
                c[p[:1].upper() + p[1:]] += 1
    return c.most_common(limite)


def ocupacion_cajas() -> list[dict]:
    return list(
        Caja.objects.select_related("estante")
        .annotate(n=Count("unidades"), folios=Sum("unidades__folios"),
                  amin=Min("unidades__anio_inicial"), amax=Max("unidades__anio_final"),
                  consulta=Count("unidades", filter=Q(unidades__estado=Estado.EN_CONSULTA)))
        .order_by("estante", "numero")
    )


def ultimo_informe() -> dict | None:
    lote = LoteImportacion.objects.first()
    return lote.informe if lote else None
