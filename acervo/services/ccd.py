"""Cuadro de clasificación: la serie y la subserie del BANTER del equipo (INS.03) para cada unidad.

La clasificación sale del título con las reglas de `datos/reglas_clasificacion.json`, que
apuntan a las categorías del BANTER del equipo. Las categorías del BANTER que todavía no
tienen regla se reconocen por el inicio del título (p. ej. «Boletas de captura…»). Todo
queda como propuesta hasta que el archivista lo valida (P06 a P08).

Se usa al importar la matriz y al actualizar el BANTER desde una versión nueva del
instructivo (`reclasificar`), que solo mueve las unidades cuya clasificación sigue en
propuesta.
"""
from __future__ import annotations

import re

from django.db import transaction

from ..models import Nivel, Termino, UnidadDescripcion
from . import auditoria
from .normalizar import normalizar, raiz

TIPOS_ALERTA = ("serie_sin_asignar", "serie_sin_subserie")


def _patron_de_nombre(nombre: str) -> re.Pattern | None:
    """«BOLETAS DE CAPTURA» → ^boletas? de capturas?: el título empieza por el nombre, en singular o plural."""
    palabras = normalizar(nombre).split()
    if not palabras:
        return None
    partes = [re.escape(raiz(p)) + r"(e?s)?" if len(p) > 3 else re.escape(p) for p in palabras]
    return re.compile(r"^" + r"\s+".join(partes) + r"\b")


def clasificador():
    """Función título → Clasificacion (reglas del equipo y, de respaldo, los nombres del BANTER sin regla)."""
    from .importador import RE_COPIA, Clasificacion, _clasificador, cargar_reglas

    reglas = cargar_reglas()
    base = _clasificador(reglas)
    cubiertas = {Termino.clave_ruta(r["serie"], r.get("subserie", ""), r.get("unidad", ""))
                 for r in reglas.get("reglas", [])}
    extra = []
    hojas = Termino.objects.filter(activo=True, tipo__in=[Termino.Tipo.SERIE, Termino.Tipo.TIPOLOGIA],
                                   padre__isnull=False, hijos__isnull=True).select_related("padre__padre")
    for t in hojas:
        partes = t.partes
        if t.normalizado in cubiertas or len(partes) < 2:
            continue
        patron = _patron_de_nombre(t.termino)
        if patron is None:
            continue
        serie, sub, unidad = (partes + ["", ""])[:3]
        if normalizar(sub) == normalizar(serie):
            sub = ""
        extra.append((Clasificacion(serie, sub, unidad), patron))

    def clasificar(titulo: str):
        c = base(titulo)
        if c.asignada or not extra:
            return c
        t = RE_COPIA.sub("", normalizar(titulo))
        return next((x for x, patron in extra if patron.search(t)), c)

    return clasificar


def orden_de_serie(nombre: str, asignada: bool = True) -> int:
    """Orden de la serie en el cuadro: el «No» del BANTER del equipo; las que no están, al final."""
    if not asignada:
        return 9999
    t = Termino.objects.filter(tipo=Termino.Tipo.SERIE, normalizado=Termino.clave_ruta(nombre), activo=True).first()
    return t.orden if t and t.orden else 9000


def nodo_para(subseccion: UnidadDescripcion, c, cache: dict, organizacion: str = "") -> UnidadDescripcion:
    """Serie y, si la hay, subserie del equipo bajo la subsección; se reutilizan las que ya existen."""
    clave_serie = (subseccion.pk, normalizar(c.serie))
    serie = cache.get(clave_serie)
    if serie is None:
        serie = next((s for s in subseccion.hijos.filter(nivel=Nivel.SERIE) if normalizar(s.titulo) == clave_serie[1]),
                     None)
        if serie is None:
            serie = UnidadDescripcion.objects.create(
                padre=subseccion, nivel=Nivel.SERIE, titulo=c.serie, productor=subseccion.productor,
                orden=orden_de_serie(c.serie, c.asignada), clasificacion_propuesta=True, organizacion=organizacion)
        cache[clave_serie] = serie
    if not c.subserie:
        return serie
    clave_sub = (serie.pk, normalizar(c.subserie))
    sub = cache.get(clave_sub)
    if sub is None:
        sub = next((s for s in serie.hijos.filter(nivel=Nivel.SUBSERIE) if normalizar(s.titulo) == clave_sub[1]), None)
        if sub is None:
            t = Termino.objects.filter(normalizado=Termino.clave_ruta(c.serie, c.subserie), activo=True).first()
            sub = UnidadDescripcion.objects.create(
                padre=serie, nivel=Nivel.SUBSERIE, titulo=c.subserie, productor=subseccion.productor,
                orden=t.orden if t and t.orden else 9000, clasificacion_propuesta=True, organizacion=organizacion)
        cache[clave_sub] = sub
    return sub


def alerta_de(c) -> dict | None:
    """Alerta de calidad para una clasificación incompleta, o None."""
    if not c.asignada:
        return {"tipo": "serie_sin_asignar", "texto": (
            "El título no corresponde a ninguna categoría del BANTER del equipo (INS.03). Ubíquela en su serie o, si "
            "es un tipo de documento nuevo, pida al equipo ampliar el BANTER.")}
    if c.solo_serie:
        return {"tipo": "serie_sin_subserie", "texto": (
            f"Quedó en la serie {c.serie}: el BANTER del equipo (INS.03) no tiene una subserie para este tipo de "
            "documento. Si corresponde, amplíe el BANTER.")}
    return None


def reclasificar(usuario="") -> dict:
    """Vuelve a proponer serie, subserie y unidad documental de las unidades que siguen en propuesta.

    Solo se mueven las unidades con `clasificacion_propuesta` cuya serie o subserie también es propuesta del
    sistema; lo que el archivista validó no se toca. Las series y subseries propuestas que quedan vacías se
    retiran. Los códigos de referencia no cambian: no dependen de la serie (decisión 8.1).
    """
    clasificar = clasificador()
    cache: dict = {}
    movidas, revisadas = [], 0
    with transaction.atomic():
        unidades = UnidadDescripcion.objects.filter(
            nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE], clasificacion_propuesta=True,
            padre__nivel__in=[Nivel.SERIE, Nivel.SUBSERIE], padre__clasificacion_propuesta=True,
        ).select_related("padre__padre")
        for u in unidades:
            sub = u.obtener_subseccion()
            if sub is None:
                continue
            revisadas += 1
            c = clasificar(u.titulo)
            destino = nodo_para(sub, c, cache, u.padre.organizacion)
            alertas = [a for a in u.alertas_calidad if a.get("tipo") not in TIPOS_ALERTA]
            nueva = alerta_de(c)
            if nueva:
                alertas.append(nueva)
            if destino.pk != u.padre_id or u.tipo_documental != c.unidad[:120] or alertas != u.alertas_calidad:
                antes_id, antes = u.padre_id, u.padre.titulo
                u.padre, u.tipo_documental, u.alertas_calidad = destino, c.unidad[:120], alertas
                u.save(update_fields=["padre", "tipo_documental", "alertas_calidad", "modificado"])
                if antes_id != destino.pk:
                    movidas.append({"codigo": u.codigo_referencia, "de": antes, "a": destino.titulo})
        # Series y subseries propuestas que quedaron vacías (primero las subseries).
        retiradas = []
        for nivel in (Nivel.SUBSERIE, Nivel.SERIE):
            for n in UnidadDescripcion.objects.filter(nivel=nivel, clasificacion_propuesta=True, hijos__isnull=True):
                retiradas.append(f"{n.get_nivel_display()} {n.titulo}")
                n.delete()
        resumen = {"revisadas": revisadas, "movidas": len(movidas), "retiradas": retiradas, "ejemplos": movidas[:20]}
        if movidas or retiradas:
            auditoria.registrar(
                "clasificacion", f"Clasificación propuesta según el BANTER vigente: {len(movidas)} unidades movidas, "
                                 f"{len(retiradas)} series o subseries vacías retiradas",
                usuario=usuario, datos=resumen)
    return resumen
