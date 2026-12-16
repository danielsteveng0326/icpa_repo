"""Formas autorizadas sobre el índice. Los puntos de acceso siguen siendo las transcripciones."""
from collections import defaultdict

from django.db.models import Q

from ..models import EquivalenciaIndice, PuntoAcceso
from .normalizar import normalizar


def mapa(tipo):
    reglas = {}
    for origen, destino, nombre in EquivalenciaIndice.objects.filter(tipo=tipo).values_list(
            "clave", "destino", "autorizada"):
        reglas[origen] = reglas[destino] = (destino, nombre)
    return reglas


def claves(tipo, texto):
    equivalencias = mapa(tipo)
    clave = normalizar(texto)
    if clave not in equivalencias:
        return [clave]
    destino = equivalencias[clave][0]
    return [k for k, valor in equivalencias.items() if valor[0] == destino]


def ampliar(q, valor, publico, campo="todo"):
    """La coincidencia exacta con una variante amplía la búsqueda al grupo aprobado."""
    for tipo, categoria in (("tema", "temas"), ("persona", "personas")):
        if campo not in (categoria, "todo"):
            continue
        grupo = claves(tipo, valor)
        if len(grupo) < 2:
            continue
        puntos = PuntoAcceso.objects.filter(tipo=tipo, clave__in=grupo)
        if publico and tipo == "persona":
            puntos = puntos.filter(unidad__datos_sensibles=False)
        q |= Q(pk__in=puntos.values("unidad_id"))
    return q


def agrupar(puntos, tipo):
    reglas = mapa(tipo)
    grupos = defaultdict(set)
    nombres = {}
    roles = defaultdict(set)
    for clave, nombre, unidad, rol in puntos.values_list("clave", "nombre", "unidad_id", "rol").order_by():
        clave, nombre = reglas.get(clave, (clave, nombre))
        grupos[clave].add(unidad)
        nombres[clave] = min(nombre, nombres.get(clave, nombre))
        if rol:
            roles[clave].add(rol)
    return [{"clave": k, "nombre": nombres[k], "n": len(grupos[k]), "roles": ", ".join(sorted(roles[k])[:6])}
            for k in sorted(grupos)]


def propuestas():
    entidades = {"alcaldia", "junta", "concejo", "consejo", "juzgado", "tesoreria", "comite", "secretaria"}
    for tipo in ("tema", "persona"):
        grupos = defaultdict(dict)
        reglas = mapa(tipo)
        puntos = PuntoAcceso.objects.filter(tipo=tipo).values_list("clave", "nombre").order_by().distinct()
        for clave, nombre in puntos:
            palabras = clave.split()
            if not palabras or (tipo == "persona" and (palabras[0] not in entidades or "," in nombre)):
                continue
            raiz = tuple(p for p in palabras if p not in {"de", "del", "la", "las", "el", "los"})
            if raiz:
                destino, etiqueta = reglas.get(clave, (clave, nombre))
                grupos[raiz][destino] = etiqueta
        for grupo in grupos.values():
            if len(grupo) > 1:
                destino = max(grupo, key=lambda k: (k in reglas, len(k), k))
                for clave in sorted(grupo):
                    if clave != destino and clave not in reglas:
                        yield tipo, grupo[clave], grupo[destino]
