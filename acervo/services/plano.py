"""Plano del depósito: la estantería tal como está en la sala (requisitos v2, 4.3).

Decisión 8.2: el estante es el tramo completo, el cuerpo es cada módulo vertical y el
entrepaño es cada repisa del cuerpo, de arriba hacia abajo. Desde la matriz del equipo del
2026-11-23 la pared de la sala es el ES1; los códigos viejos de la matriz la llaman
«Estante 2» (`Estante.numero_matriz`) y cuentan los entrepaños seguidos: del 1 al 5 son el
cuerpo 1, del 6 al 10 el cuerpo 2. Así, la caja 29, que la matriz pone en el entrepaño 8,
queda en ES1-CU2-EN3 (P31).

La estantería vive en la base de datos y se ajusta desde el sistema (Estantería →
Verificación en sitio). `datos/plano_deposito.json` es solo el plano inicial: crea la
estructura en una instalación vacía y no se vuelve a leer.

Al aplicar el plano:
  * cada cuerpo recibe su LED inicial: una sola tira recorre los cuerpos en orden de
    número, y cada uno empieza donde terminó el anterior;
  * una caja verificada en sitio se queda donde está;
  * las demás se ubican con la ubicación del equipo (columna UBICACIÓN o plantilla) o con
    la lectura del texto viejo de la matriz;
  * los cambios quedan en la bitácora con la signatura anterior y la nueva. La caja
    conserva su ubicación original de la matriz. Nada se borra.

Es idempotente: aplicarlo dos veces no mueve nada la segunda vez.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.db import transaction

RUTA_PLANO = Path(settings.BASE_DIR) / "datos" / "plano_deposito.json"
TEMPORAL = 1000  # entrepaño de paso para mover cajas sin chocar con la restricción de unicidad
REGLA_VERIFICADA = "verificación en sitio"


@lru_cache(maxsize=4)
def _leer(ruta: str, mtime: float) -> dict | None:
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def cargar(ruta: Path | None = None) -> dict | None:
    """Plano inicial (semilla). Solo lo usa `sembrar` en una instalación sin estantería."""
    ruta = Path(ruta or RUTA_PLANO)
    if not ruta.exists():
        return None
    return _leer(str(ruta), ruta.stat().st_mtime)


def dibujar_sin_registro() -> bool:
    """Si las posiciones sin caja registrada se dibujan como cajas (como en la foto)."""
    from ..models import Configuracion

    return Configuracion.actual().dibujar_sin_registro


# ---------------------------------------------------------------------------
# Estructura: depósito, estantes y cuerpos
# ---------------------------------------------------------------------------
def sembrar(plano: dict | None = None, informe: dict | None = None) -> None:
    """Crea la estantería del plano inicial en los depósitos que todavía no tienen estantes.

    No toca nada que ya exista: lo que se cambie desde el sistema no se pierde.
    """
    from ..models import Cuerpo, Deposito, Estante

    plano = plano if plano is not None else cargar()
    informe = informe if informe is not None else _informe_vacio()
    if not plano:
        return
    led = plano.get("led", {})
    creados = informe["cuerpos_creados"]
    for dep in plano.get("depositos", []):
        deposito, _ = Deposito.objects.get_or_create(
            codigo=str(dep["codigo"]), defaults={"nombre": dep.get("nombre") or f"Depósito {dep['codigo']}"})
        if deposito.estantes.exists():
            continue
        for orden, e in enumerate(dep.get("estantes", []), start=1):
            est = Estante.objects.create(
                deposito=deposito, numero=int(e["numero"]), cara=str(e.get("cara", "")), nombre=e.get("nombre", ""),
                orden_mapa=orden, numero_matriz=e.get("numero_matriz"),
                cuerpo_inicial_matriz=int(e.get("cuerpo_inicial_matriz", 1)),
                sentido=e.get("sentido") or Estante.Sentido.IZQ_DER,
            )
            informe["estantes_creados"] += 1
            for i, c in enumerate(e.get("cuerpos", []), start=1):
                valores = {"entrepanos": int(c.get("entrepanos", 5)),
                           "cajas_por_entrepano": int(c.get("cajas_por_entrepano", 4)), "orden_mapa": i}
                for campo, clave in (("leds_por_caja", "leds_por_caja"), ("leds_entre_entrepanos", "leds_entre_entrepanos"),
                                     ("orden_led", "orden"), ("serpentina", "serpentina")):
                    if clave in c or clave in led:
                        valores[campo] = c.get(clave, led.get(clave))
                Cuerpo.objects.create(estante=est, numero=int(c["numero"]), **valores)
                informe["cuerpos_creados"] += 1
    if informe["cuerpos_creados"] > creados:
        recalcular_led()


asegurar_estructura = sembrar  # nombre anterior, para el importador y las pruebas


def recalcular_led() -> int:
    """LED inicial de cada cuerpo: una tira por depósito, en orden de estante y de número de cuerpo.

    Respeta el mapa de LED (4.3): LED por caja y separación del cuerpo, y la excepción manual de cada caja.
    Devuelve cuántos cuerpos cambiaron.
    """
    from ..models import Cuerpo, Deposito

    cambiados = 0
    for dep in Deposito.objects.all():
        inicio = 0
        for cu in Cuerpo.objects.filter(estante__deposito=dep).select_related("estante").order_by(
                "estante__orden_mapa", "estante__numero", "numero"):
            if cu.led_inicio != inicio:
                Cuerpo.objects.filter(pk=cu.pk).update(led_inicio=inicio)
                cambiados += 1
            inicio += cu.total_leds
    return cambiados


def estante_de(deposito, numero, de_la_signatura: bool):
    """El estante que nombra la matriz.

    `de_la_signatura`: el número viene de la signatura del equipo (UBICACIÓN «ES1-…» o plantilla) y se busca
    primero por `numero`; si viene del texto viejo («ESTANTE 2»), primero por `numero_matriz`.
    """
    from ..models import Estante

    if not numero:
        return None
    candidatos = Estante.objects.select_related("deposito")
    if deposito not in (None, ""):
        en_dep = candidatos.filter(deposito__codigo=str(deposito))
        candidatos = en_dep if en_dep.exists() else candidatos
    orden = (("numero", "numero_matriz") if de_la_signatura else ("numero_matriz", "numero"))
    for campo in orden:
        est = candidatos.filter(**{campo: int(numero)}).order_by("orden_mapa", "pk").first()
        if est is not None:
            return est
    return None


def lugar_deseado(caja, plano: dict | None = None) -> tuple | None:
    """(cuerpo, entrepaño, posición, regla) que corresponde a la caja, o None si no hay datos."""
    from ..models import Caja

    if caja.pk and caja.ubicacion_estado == Caja.EstadoUbicacion.VERIFICADA and caja.cuerpo_id:
        return caja.cuerpo, caja.entrepano, caja.posicion, REGLA_VERIFICADA
    if caja.pk and caja.ubicacion_estado == Caja.EstadoUbicacion.SIN_UBICAR and caja.verificada_el:
        return None  # la verificación en sitio no la encontró: queda sin ubicar hasta que alguien la ubique

    ub = caja.ubicacion_matriz or {}
    if not ub.get("estante") or not ub.get("entrepano"):
        return None
    ent = int(ub["entrepano"])
    if ub.get("cuerpo"):
        est = estante_de(ub.get("deposito"), ub["estante"], de_la_signatura=True)
        cu = est.cuerpos.filter(numero=int(ub["cuerpo"])).first() if est else None
        if cu is None:
            return None
        pos = int(ub.get("posicion") or ((int(caja.numero) - 1) % cu.cajas_por_entrepano + 1))
        regla = "ubicación del equipo (columna UBICACIÓN)" if ub.get("fuente") == "ubicacion" else "ubicación de la plantilla"
        return cu, ent, pos, regla
    est = estante_de(ub.get("deposito"), ub["estante"], de_la_signatura=False)
    if est is None:
        return None
    resto = ent
    for cu in est.cuerpos.filter(numero__gte=est.cuerpo_inicial_matriz).order_by("numero"):
        if resto <= cu.entrepanos:
            pos = int(ub.get("posicion") or ((int(caja.numero) - 1) % cu.cajas_por_entrepano + 1))
            return cu, resto, pos, "lectura de la matriz (entrepaños seguidos)"
        resto -= cu.entrepanos
    return None


# ---------------------------------------------------------------------------
# Aplicar el plano a las cajas
# ---------------------------------------------------------------------------
def _informe_vacio() -> dict:
    return {"estantes_creados": 0, "cuerpos_creados": 0, "cuerpos_ajustados": 0,
            "reubicadas": [], "choques": [], "sin_lugar": [], "retirados": []}


def _siguiente_libre(cuerpos: list, cuerpo, ent: int, pos: int, ocupadas: set) -> tuple | None:
    """Primer lugar libre desde (cuerpo, ent, pos) en orden de lectura."""
    try:
        k = [c.pk for c in cuerpos].index(cuerpo.pk)
    except ValueError:
        return None
    for j in range(k, len(cuerpos)):
        c = cuerpos[j]
        e0 = ent if j == k else 1
        for e in range(e0, c.entrepanos + 1):
            p0 = pos if (j == k and e == ent) else 1
            for p in range(p0, c.cajas_por_entrepano + 1):
                if (c.pk, e, p) not in ocupadas:
                    return c, e, p
    return None


def mover(movimientos: list[tuple], paso: int | None = None) -> None:
    """Mueve cajas en dos pasos (primero a entrepaños de paso), sin chocar con la restricción de unicidad.

    `movimientos`: [(caja, cuerpo, entrepaño, posición), …].
    """
    from ..models import Caja

    if not movimientos:
        return
    if paso is None:
        paso = max([TEMPORAL - 1] + list(Caja.objects.values_list("entrepano", flat=True))) + 1
    for i, (c, *_rest) in enumerate(movimientos):
        Caja.objects.filter(pk=c.pk).update(entrepano=paso + i)
    for c, cu, ent, pos in movimientos:
        Caja.objects.filter(pk=c.pk).update(cuerpo=cu, entrepano=ent, posicion=pos)


PRIORIDAD_REGLA = {REGLA_VERIFICADA: 0, "ubicación del equipo (columna UBICACIÓN)": 1, "ubicación de la plantilla": 2,
                   "lectura de la matriz (entrepaños seguidos)": 3}


def aplicar(plano: dict | None = None, usuario="") -> dict:
    from ..models import Caja
    from . import auditoria

    informe = _informe_vacio()
    with transaction.atomic():
        sembrar(plano, informe)
        informe["cuerpos_ajustados"] += recalcular_led()
        cajas = list(Caja.objects.select_related("cuerpo__estante__deposito", "subseccion").order_by("pk"))
        deseos, fijas, sin_lugar = [], [], []
        for c in cajas:
            d = lugar_deseado(c)
            if d:
                deseos.append((c, d))
            elif c.ubicacion_matriz and c.ubicacion_estado != Caja.EstadoUbicacion.VERIFICADA:
                # La matriz nombra un lugar que no existe (p. ej. un estante que no está en la base): la caja no
                # ocupa un lugar real; queda «sin ubicar» en un entrepaño de paso hasta que alguien la ubique.
                sin_lugar.append(c)
                informe["sin_lugar"].append({"caja": c.numero, "subseccion": c.sigla,
                                             "matriz": c.ubicacion_matriz.get("texto", "")})
            else:
                fijas.append((c, d))
        ocupadas = {(c.cuerpo_id, c.entrepano, c.posicion) for c, _ in fijas}
        # Primero las verificadas en sitio, luego en orden de lectura; si dos cajas piden el mismo lugar, gana la
        # que lo trae de la columna UBICACIÓN del equipo sobre la lectura de la matriz vieja, y después la de menor
        # número.
        deseos.sort(key=lambda x: (x[1][3] != REGLA_VERIFICADA, x[1][0].estante.orden_mapa, x[1][0].estante.numero,
                                   x[1][0].numero, x[1][1], x[1][2], PRIORIDAD_REGLA.get(x[1][3], 9), x[0].numero))
        destino, sin_ubicar = {}, []
        # Entrepaños de paso por encima de cualquiera en uso: no chocan con la restricción de unicidad.
        paso = max([TEMPORAL - 1] + [c.entrepano for c in cajas]) + 1
        for c, (cu, ent, pos, regla) in deseos:
            lugar = (cu, ent, pos)
            if (cu.pk, ent, pos) in ocupadas or not (1 <= ent <= cu.entrepanos and 1 <= pos <= cu.cajas_por_entrepano):
                cuerpos = list(cu.estante.cuerpos.order_by("numero"))
                lugar = _siguiente_libre(cuerpos, cu, max(ent, 1), max(pos, 1), ocupadas)
                informe["choques"].append({"caja": c.numero, "subseccion": c.sigla,
                                           "deseado": f"{cu.signatura}-EN{ent} posición {pos}",
                                           "asignado": f"{lugar[0].signatura}-EN{lugar[1]} posición {lugar[2]}" if lugar else "sin lugar"})
            if lugar is None:
                informe["sin_lugar"].append({"caja": c.numero, "subseccion": c.sigla,
                                             "matriz": (c.ubicacion_matriz or {}).get("texto", "")})
                sin_ubicar.append(c.pk)
                actual = (c.cuerpo_id, c.entrepano, c.posicion)
                if actual in ocupadas:
                    # Su lugar actual ya se le dio a otra caja: queda en un entrepaño de paso, reportada.
                    destino[c.pk] = (c, (c.cuerpo, paso, 1), "sin lugar en el plano (entrepaño de paso)")
                    paso += 1
                else:
                    ocupadas.add(actual)
                continue
            ocupadas.add((lugar[0].pk, lugar[1], lugar[2]))
            destino[c.pk] = (c, lugar, regla)
        for c in sin_lugar:
            sin_ubicar.append(c.pk)
            if c.entrepano < TEMPORAL:
                destino[c.pk] = (c, (c.cuerpo, paso, 1), "sin lugar en el plano (entrepaño de paso)")
                paso += 1

        movimientos = [(c, lugar, regla) for c, lugar, regla in destino.values()
                       if (c.cuerpo_id, c.entrepano, c.posicion) != (lugar[0].pk, lugar[1], lugar[2])]
        antes = {c.pk: f"{c.signatura} posición {c.posicion}" for c, _, _ in movimientos}
        mover([(c, *lugar) for c, lugar, _ in movimientos], paso)
        for c, (cu, ent, pos), regla in movimientos:
            informe["reubicadas"].append({
                "caja": c.numero, "subseccion": c.sigla, "antes": antes[c.pk],
                "despues": f"{cu.signatura}-EN{ent} posición {pos}", "regla": regla,
            })
        # Estado de la ubicación: las que no tienen lugar quedan «sin ubicar»; las que lo recuperan, «según la matriz».
        Caja.objects.filter(pk__in=sin_ubicar).exclude(
            ubicacion_estado=Caja.EstadoUbicacion.VERIFICADA).update(ubicacion_estado=Caja.EstadoUbicacion.SIN_UBICAR)
        Caja.objects.filter(ubicacion_estado=Caja.EstadoUbicacion.SIN_UBICAR, entrepano__lt=TEMPORAL,
                            verificada_el__isnull=True).exclude(
            pk__in=sin_ubicar).update(ubicacion_estado=Caja.EstadoUbicacion.MATRIZ)

        if (informe["estantes_creados"] or informe["cuerpos_creados"] or informe["cuerpos_ajustados"]
                or informe["reubicadas"]):
            auditoria.registrar(
                "plano_deposito",
                f"Plano del depósito aplicado: {informe['cuerpos_creados']} cuerpos creados, "
                f"{informe['cuerpos_ajustados']} ajustados, {len(informe['reubicadas'])} cajas ubicadas",
                usuario=usuario, datos=informe,
            )
    return informe


def lugar_provisional(cuerpo_preferido=None):
    """Un lugar libre para crear una caja antes de aplicar el plano (cuerpo, entrepaño, posición)."""
    from ..models import Caja, Cuerpo

    ocupadas = set(Caja.objects.values_list("cuerpo_id", "entrepano", "posicion"))
    cuerpos = list(Cuerpo.objects.select_related("estante").order_by("estante__orden_mapa", "estante__numero", "numero"))
    if cuerpo_preferido is not None:
        cuerpos.sort(key=lambda c: c.pk != cuerpo_preferido.pk)
    for c in cuerpos:
        for e in range(1, c.entrepanos + 1):
            for p in range(1, c.cajas_por_entrepano + 1):
                if (c.pk, e, p) not in ocupadas:
                    return c, e, p
    # Sin espacio en el plano: un entrepaño de paso que aplicar() reubicará o reportará.
    c = cuerpos[0] if cuerpos else None
    if c is None:
        return None
    n = TEMPORAL + Caja.objects.filter(cuerpo=c, entrepano__gte=TEMPORAL).count()
    return c, n, 1
