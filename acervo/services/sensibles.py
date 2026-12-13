"""Datos sensibles (requisitos v2, 4.6; P29).

Todo es público salvo los casos con datos sensibles y lo que la TCA del equipo
clasifica (INS.05). La marca la pone el archivista o la TCA (`services/tca.py`);
el sistema solo SUGIERE casos por palabras clave (datos/reglas_sensibles.json) y
deja una alerta en Calidad de datos. Marcar y desmarcar quedan en la bitácora.

Origen de la marca (`origen_sensible`): «archivista», «tca» o «excepcion». Quitar
una marca que la TCA pone (o que la TCA pondría) es una excepción a la TCA: lleva
motivo y la TCA la respeta en adelante.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from django.conf import settings

from .normalizar import normalizar

RUTA_REGLAS = Path(settings.BASE_DIR) / "datos" / "reglas_sensibles.json"
TIPO_ALERTA = "posible_dato_sensible"


@lru_cache(maxsize=2)
def _patrones(mtime: float) -> list[tuple[str, str, re.Pattern]]:
    datos = json.loads(RUTA_REGLAS.read_text(encoding="utf-8"))
    salida = []
    for grupo, terminos in datos.get("grupos", {}).items():
        for t in terminos:
            n = normalizar(t)
            if n:
                salida.append((grupo, t, re.compile(r"\b" + re.escape(n))))
    return salida


def patrones() -> list[tuple[str, str, re.Pattern]]:
    if not RUTA_REGLAS.exists():
        return []
    return _patrones(RUTA_REGLAS.stat().st_mtime)


def coincidencias(*textos) -> list[dict]:
    """[{grupo, termino}] de las palabras clave que aparecen en los textos."""
    texto = normalizar(" ".join(str(t) for t in textos if t))
    vistos, salida = set(), []
    for grupo, termino, patron in patrones():
        if patron.search(texto) and termino not in vistos:
            vistos.add(termino)
            salida.append({"grupo": grupo, "termino": termino})
    return salida


def alerta_para(*textos) -> dict | None:
    """Alerta de calidad que sugiere revisar la unidad, o None."""
    c = coincidencias(*textos)
    if not c:
        return None
    grupos = sorted({x["grupo"] for x in c})
    terminos = ", ".join(x["termino"] for x in c)
    return {
        "tipo": TIPO_ALERTA,
        "texto": f"Posibles datos sensibles ({'; '.join(grupos)}: {terminos}). El archivista decide si la marca; "
                 "el sistema no la pone solo.",
        "terminos": [x["termino"] for x in c],
    }


def sugerir(queryset=None) -> int:
    """Agrega la alerta a las unidades sin marca que coincidan. Devuelve cuántas se sugirieron."""
    from ..models import Nivel, UnidadDescripcion

    qs = queryset if queryset is not None else UnidadDescripcion.objects.filter(
        nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE])
    n = 0
    for u in qs.filter(datos_sensibles=False).exclude(origen_sensible="excepcion"):
        if any(a.get("tipo") == TIPO_ALERTA for a in u.alertas_calidad):
            continue
        alerta = alerta_para(u.titulo, u.alcance_contenido, u.temas)
        if alerta:
            u.alertas_calidad = [*u.alertas_calidad, alerta]
            u.save(update_fields=["alertas_calidad"])
            n += 1
    return n


def la_tca_restringe(unidad) -> bool:
    """True si la TCA del equipo clasifica (o reserva) la serie, subserie o unidad documental de la unidad."""
    from . import tca

    t = tca.termino_de(unidad)
    return t is not None and t.acceso in tca.RESTRINGE


def es_excepcion(unidad, sensible: bool) -> bool:
    """Quitar la marca de una unidad que la TCA marca (o marcaría) es una excepción a la TCA."""
    return not sensible and (unidad.origen_sensible == "tca" or la_tca_restringe(unidad))


def marcar(unidad, sensible: bool, motivo: str = "", usuario="", antes: bool | None = None) -> None:
    """`antes` es la marca previa cuando la unidad ya se guardó con la nueva (formulario de edición).

    Marcar deja el origen «archivista». Quitar una marca de la TCA deja una «excepcion» con su motivo
    (obligatorio: lo exige la vista o el formulario), que la TCA ya no vuelve a poner.
    """
    from . import auditoria

    antes = unidad.datos_sensibles if antes is None else antes
    origen_antes = unidad.origen_sensible
    motivo = (motivo or "").strip()
    excepcion = es_excepcion(unidad, sensible)
    unidad.datos_sensibles = sensible
    unidad.origen_sensible = "archivista" if sensible else ("excepcion" if excepcion else "")
    unidad.motivo_sensible = motivo[:255] if (sensible or excepcion) else ""
    unidad.alertas_calidad = [a for a in unidad.alertas_calidad if a.get("tipo") != TIPO_ALERTA]
    unidad.save(update_fields=["datos_sensibles", "origen_sensible", "motivo_sensible", "alertas_calidad", "modificado"])
    if sensible:
        accion = "Marcó datos sensibles"
    elif excepcion:
        accion = "Excepción a la TCA (quitó la versión pública)"
    else:
        accion = "Quitó la marca de datos sensibles"
    auditoria.registrar(
        "datos_sensibles", f"{accion}: {unidad.codigo_referencia or unidad.titulo[:80]}",
        usuario=usuario, objeto=unidad, datos={"antes": antes, "despues": sensible, "motivo": unidad.motivo_sensible,
                                               "origen_antes": origen_antes, "origen": unidad.origen_sensible},
    )
