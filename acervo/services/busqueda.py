"""Motor de búsqueda local.

Busca sobre un campo normalizado (minúsculas, sin tildes) con coincidencia por
subcadena de cada término (AND) y ordena por relevancia en Python. Con el volumen
del acervo (miles de registros) responde en milisegundos en el servidor del ICPA
y en una Raspberry Pi; funciona igual en SQLite y en PostgreSQL (CiviData).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from django.db.models import Q

from ..models import Nivel, NivelAcceso, UnidadDescripcion
from .normalizar import normalizar, tokens

LIMITE_CANDIDATOS = 3000


@dataclass
class Filtros:
    fondo_id: int | None = None
    anio_desde: int | None = None
    anio_hasta: int | None = None
    niveles: list[str] = field(default_factory=list)
    estado: str | None = None
    solo_publicos: bool = False


@dataclass
class Resultado:
    unidad: UnidadDescripcion
    puntaje: float


def _puntaje(u: UnidadDescripcion, terminos: list[str], frase: str) -> float:
    titulo = normalizar(u.titulo)
    temas = normalizar(u.temas)
    nombres_lugares = normalizar(f"{u.nombres} {u.lugares}")
    p = 0.0
    for t in terminos:
        if t in titulo:
            p += 3.0
            if titulo.startswith(t):
                p += 1.0
        if t in temas:
            p += 2.0
        if t in nombres_lugares:
            p += 1.5
        p += 0.5  # coincide en algún campo (garantizado por el filtro)
    if frase and len(terminos) > 1 and frase in u.texto_busqueda:
        p += 4.0
    if u.nivel in (Nivel.SERIE, Nivel.SUBSERIE):
        p += 1.0
    return p


def buscar(consulta: str, filtros: Filtros | None = None, limite: int = 50) -> tuple[list[Resultado], int, list[str]]:
    """Devuelve (resultados ordenados, total de coincidencias, términos usados)."""
    filtros = filtros or Filtros()
    terminos = tokens(consulta)
    qs = UnidadDescripcion.objects.select_related("caja__estante__deposito", "padre", "fondo")

    for t in terminos:
        qs = qs.filter(texto_busqueda__contains=t)
    if filtros.fondo_id:
        qs = qs.filter(Q(fondo_id=filtros.fondo_id) | Q(pk=filtros.fondo_id))
    if filtros.anio_desde:
        qs = qs.filter(Q(anio_final__gte=filtros.anio_desde) | Q(anio_final__isnull=True, anio_inicial__gte=filtros.anio_desde))
    if filtros.anio_hasta:
        qs = qs.filter(anio_inicial__lte=filtros.anio_hasta)
    if filtros.anio_desde or filtros.anio_hasta:
        qs = qs.exclude(anio_inicial__isnull=True)
    if filtros.niveles:
        qs = qs.filter(nivel__in=filtros.niveles)
    if filtros.estado:
        qs = qs.filter(estado=filtros.estado)
    if filtros.solo_publicos:
        qs = qs.filter(nivel_acceso=NivelAcceso.PUBLICO)

    total = qs.count()
    if not terminos:
        lista = list(qs.order_by("anio_inicial", "id")[:limite])
        return [Resultado(u, 0.0) for u in lista], total, terminos

    frase = " ".join(normalizar(consulta).split())
    candidatos = list(qs[:LIMITE_CANDIDATOS])
    puntuados = [Resultado(u, _puntaje(u, terminos, frase)) for u in candidatos]
    puntuados.sort(key=lambda r: (-r.puntaje, r.unidad.anio_inicial or 9999, r.unidad.pk))
    return puntuados[:limite], total, terminos


def cajas_de(resultados: list[Resultado], maximo: int) -> list[dict]:
    """Agrupa resultados por caja física, en orden de relevancia."""
    vistas: dict[int, dict] = {}
    for r in resultados:
        caja = r.unidad.caja
        if caja is None:
            continue
        if caja.pk not in vistas:
            vistas[caja.pk] = {"caja": caja, "unidades": [], "puntaje": r.puntaje, "estados": set()}
        vistas[caja.pk]["unidades"].append(r.unidad)
        vistas[caja.pk]["estados"].add(r.unidad.estado)
        if r.unidad.es_restringida:
            vistas[caja.pk]["estados"].add("restringido")
    grupos = sorted(vistas.values(), key=lambda g: (-g["puntaje"], -len(g["unidades"])))
    return grupos[:maximo]
