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
    subseccion_id: int | None = None
    anio_desde: int | None = None
    anio_hasta: int | None = None
    niveles: list[str] = field(default_factory=list)
    estado: str | None = None
    solo_publicos: bool = False


@dataclass
class Resultado:
    unidad: UnidadDescripcion
    puntaje: float


def descendientes_agrupadores(raiz_id: int) -> list[int]:
    """La raíz y sus descendientes que pueden tener unidades colgando (todo menos unidades simples)."""
    ids, frontera = [raiz_id], [raiz_id]
    while frontera:
        frontera = list(UnidadDescripcion.objects.filter(padre_id__in=frontera).exclude(nivel=Nivel.UNIDAD)
                        .values_list("pk", flat=True))
        ids += frontera
    return ids


def _puntaje(u: UnidadDescripcion, terminos: list[str], frase: str, publico: bool = False) -> float:
    titulo = normalizar(u.titulo)
    temas = normalizar(u.temas)
    nombres = "" if (publico and u.datos_sensibles) else u.nombres
    nombres_lugares = normalizar(f"{nombres} {u.lugares}")
    texto = u.texto_publico if publico else u.texto_busqueda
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
    if frase and len(terminos) > 1 and frase in texto:
        p += 4.0
    if u.nivel in (Nivel.SERIE, Nivel.SUBSERIE):
        p += 1.0
    return p


def buscar(consulta: str, filtros: Filtros | None = None, limite: int = 50) -> tuple[list[Resultado], int, list[str]]:
    """Devuelve (resultados ordenados, total de coincidencias, términos usados)."""
    filtros = filtros or Filtros()
    terminos = tokens(consulta)
    qs = UnidadDescripcion.objects.select_related("caja__cuerpo__estante__deposito", "caja__subseccion", "padre", "fondo")

    # La consulta pública busca en el texto sin nombres de las unidades con datos sensibles (4.6).
    campo = "texto_publico" if filtros.solo_publicos else "texto_busqueda"
    for t in terminos:
        qs = qs.filter(**{f"{campo}__contains": t})
    if filtros.fondo_id:
        qs = qs.filter(Q(fondo_id=filtros.fondo_id) | Q(pk=filtros.fondo_id))
    if filtros.subseccion_id:
        ids = descendientes_agrupadores(filtros.subseccion_id)
        qs = qs.filter(Q(padre_id__in=ids) | Q(pk__in=ids))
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
    puntuados = [Resultado(u, _puntaje(u, terminos, frase, filtros.solo_publicos)) for u in candidatos]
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
