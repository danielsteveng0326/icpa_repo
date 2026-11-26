"""Plano del depósito: la estantería tal como está en la sala (requisitos v2, 4.3).

Decisión 8.2: el estante es el tramo completo (la pared de la foto es el Estante 2
de la matriz), el cuerpo es cada módulo vertical, numerado de izquierda a
derecha, y el entrepaño es cada repisa del cuerpo, de arriba hacia abajo.

La matriz cuenta los entrepaños seguidos a lo largo del estante: los
entrepaños 1 a 5 son el cuerpo 1 y los 6 a 10 el cuerpo 2. Así, la caja 29,
que la matriz pone en el entrepaño 8, queda en ES2-CU2-EN3 (P31).

Al aplicar el plano (datos/plano_deposito.json):
  * se crean o ajustan el estante y sus cuerpos con la geometría de la sala;
  * cada cuerpo recibe su LED inicial: una sola tira recorre los cuerpos en
    orden, y cada uno empieza donde terminó el anterior;
  * cada caja con ubicación de la matriz se ubica con la regla de lectura, o
    con la excepción que haya en el plano después de la verificación en sitio;
  * los cambios quedan en la bitácora con la signatura anterior y la nueva.
    La caja conserva su ubicación original de la matriz. Nada se borra.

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


@lru_cache(maxsize=4)
def _leer(ruta: str, mtime: float) -> dict | None:
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def cargar(ruta: Path | None = None) -> dict | None:
    ruta = Path(ruta or RUTA_PLANO)
    if not ruta.exists():
        return None
    return _leer(str(ruta), ruta.stat().st_mtime)


def dibujar_sin_registro() -> bool:
    """Si las posiciones sin caja registrada se dibujan como cajas (como en la foto)."""
    plano = cargar()
    return bool(plano and plano.get("dibujar_posiciones_sin_registro_como_caja"))


# ---------------------------------------------------------------------------
# Estructura: depósito, estantes y cuerpos
# ---------------------------------------------------------------------------
def asegurar_estructura(plano: dict | None = None, informe: dict | None = None) -> None:
    """Crea o ajusta estantes y cuerpos según el plano, con el LED inicial de cada cuerpo."""
    from ..models import Cuerpo, Deposito, Estante

    plano = plano if plano is not None else cargar()
    informe = informe if informe is not None else _informe_vacio()
    if not plano:
        return
    led = plano.get("led", {})
    for dep in plano.get("depositos", []):
        deposito, _ = Deposito.objects.get_or_create(
            codigo=str(dep["codigo"]), defaults={"nombre": dep.get("nombre") or f"Depósito {dep['codigo']}"})
        inicio = 0
        orden = 0
        for e in dep.get("estantes", []):
            orden += 1
            est, creado = Estante.objects.get_or_create(
                deposito=deposito, numero=int(e["numero"]), cara=str(e.get("cara", "")),
                defaults={"nombre": e.get("nombre", ""), "orden_mapa": orden},
            )
            informe["estantes_creados"] += int(creado)
            cambios = {}
            if est.orden_mapa != orden:
                cambios["orden_mapa"] = orden
            if e.get("nombre") and est.nombre != e["nombre"]:
                cambios["nombre"] = e["nombre"]
            if cambios:
                for k, v in cambios.items():
                    setattr(est, k, v)
                est.save(update_fields=list(cambios))
            for i, c in enumerate(e.get("cuerpos", []), start=1):
                valores = {
                    "entrepanos": int(c.get("entrepanos", 5)),
                    "cajas_por_entrepano": int(c.get("cajas_por_entrepano", 4)),
                    "orden_mapa": i,
                    "led_inicio": inicio,
                }
                for campo, clave in (("leds_por_caja", "leds_por_caja"), ("leds_entre_entrepanos", "leds_entre_entrepanos"),
                                     ("orden_led", "orden"), ("serpentina", "serpentina")):
                    if clave in c or clave in led:
                        valores[campo] = c.get(clave, led.get(clave))
                cuerpo, creado = Cuerpo.objects.get_or_create(estante=est, numero=int(c["numero"]), defaults=valores)
                if creado:
                    informe["cuerpos_creados"] += 1
                else:
                    distintos = {k: v for k, v in valores.items() if getattr(cuerpo, k) != v}
                    if distintos:
                        for k, v in distintos.items():
                            setattr(cuerpo, k, v)
                        cuerpo.save(update_fields=list(distintos))
                        informe["cuerpos_ajustados"] += 1
                inicio += cuerpo.total_leds


def _estante_del_plano(plano: dict, deposito: str, numero: int) -> dict | None:
    for dep in (plano or {}).get("depositos", []):
        if str(dep["codigo"]) == str(deposito):
            for e in dep.get("estantes", []):
                if int(e["numero"]) == int(numero):
                    return e
    return None


def _cuerpos_de(deposito: str, estante: int):
    from ..models import Cuerpo

    return list(Cuerpo.objects.filter(estante__deposito__codigo=str(deposito), estante__numero=estante)
                .select_related("estante").order_by("numero"))


def lugar_deseado(caja, plano: dict | None = None) -> tuple | None:
    """(cuerpo, entrepaño, posición, regla) que corresponde a la caja, o None si no hay datos."""
    plano = plano if plano is not None else cargar()
    exc = _excepcion(caja, plano)
    ub = caja.ubicacion_matriz or {}
    deps = (plano or {}).get("depositos", [])
    dep = str((exc or {}).get("deposito") or ub.get("deposito") or (deps[0]["codigo"] if deps else ""))
    est = (exc or {}).get("estante") or ub.get("estante")
    if exc and not est:
        estantes = deps[0].get("estantes", []) if deps else []
        est = estantes[0]["numero"] if estantes else None
    if not dep or not est:
        return None
    cuerpos = _cuerpos_de(dep, int(est))
    if exc:
        cu = next((c for c in cuerpos if c.numero == int(exc["cuerpo"])), None)
        if cu is None:
            return None
        return cu, int(exc["entrepano"]), int(exc.get("posicion") or 1), "excepción del plano"
    if not cuerpos or not ub.get("entrepano"):
        return None
    ent_matriz = int(ub["entrepano"])
    if ub.get("cuerpo"):
        cu = next((c for c in cuerpos if c.numero == int(ub["cuerpo"])), None)
        if cu is None:
            return None
        pos = int(ub.get("posicion") or ((int(caja.numero) - 1) % cu.cajas_por_entrepano + 1))
        return cu, ent_matriz, pos, "ubicación de la plantilla"
    e_plano = _estante_del_plano(plano, dep, int(est)) or {}
    cu_inicial = int(e_plano.get("cuerpo_inicial_matriz", 1))
    resto = ent_matriz
    lista = [c for c in cuerpos if c.numero >= cu_inicial]
    for cu in lista:
        if resto <= cu.entrepanos:
            pos = int(ub.get("posicion") or ((int(caja.numero) - 1) % cu.cajas_por_entrepano + 1))
            return cu, resto, pos, "lectura de la matriz (entrepaños seguidos)"
        resto -= cu.entrepanos
    return None


def _excepcion(caja, plano: dict | None) -> dict | None:
    sigla = caja.sigla
    for e in (plano or {}).get("excepciones", []):
        if int(e.get("caja", -1)) == int(caja.numero) and str(e.get("subseccion", "")).upper() == sigla.upper():
            return e
    return None


# ---------------------------------------------------------------------------
# Aplicar el plano a las cajas
# ---------------------------------------------------------------------------
def _informe_vacio() -> dict:
    return {"estantes_creados": 0, "cuerpos_creados": 0, "cuerpos_ajustados": 0,
            "reubicadas": [], "choques": [], "sin_lugar": [], "retirados": []}


def _retirar_vacios(plano: dict, informe: dict) -> None:
    """Retira los cuerpos y estantes vacíos que no están en el plano (p. ej. los de la versión 1.1).

    Solo en depósitos que el plano describe y solo si no tienen cajas; queda en la bitácora.
    """
    from ..models import Cuerpo, Estante

    deps = {str(d["codigo"]) for d in plano.get("depositos", [])}
    cuerpos_plano = {(str(d["codigo"]), int(e["numero"]), str(e.get("cara", "")), int(c["numero"]))
                     for d in plano.get("depositos", []) for e in d.get("estantes", []) for c in e.get("cuerpos", [])}
    for cu in Cuerpo.objects.select_related("estante__deposito").filter(estante__deposito__codigo__in=deps):
        clave = (cu.estante.deposito.codigo, cu.estante.numero, cu.estante.cara, cu.numero)
        if clave not in cuerpos_plano and not cu.cajas.exists():
            informe["retirados"].append(f"Cuerpo vacío fuera del plano: {cu.signatura}")
            cu.delete()
    estantes_plano = {(c[0], c[1], c[2]) for c in cuerpos_plano}
    for e in Estante.objects.select_related("deposito").filter(deposito__codigo__in=deps, cuerpos__isnull=True):
        if (e.deposito.codigo, e.numero, e.cara) in estantes_plano:
            continue
        informe["retirados"].append(f"Estante vacío fuera del plano: {e.signatura}")
        e.delete()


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


def aplicar(plano: dict | None = None, usuario="") -> dict:
    from ..models import Caja
    from . import auditoria

    plano = plano if plano is not None else cargar()
    informe = _informe_vacio()
    if not plano:
        return informe

    with transaction.atomic():
        asegurar_estructura(plano, informe)
        cajas = list(Caja.objects.select_related("cuerpo__estante__deposito", "subseccion").order_by("pk"))
        deseos, fijas = [], []
        for c in cajas:
            d = lugar_deseado(c, plano)
            (deseos if d else fijas).append((c, d))
            if d is None and c.ubicacion_matriz:
                informe["sin_lugar"].append({"caja": c.numero, "subseccion": c.sigla,
                                             "matriz": c.ubicacion_matriz.get("texto", "")})
        ocupadas = {(c.cuerpo_id, c.entrepano, c.posicion) for c, _ in fijas}
        # Primero las excepciones, luego en orden de lectura y por número de caja.
        deseos.sort(key=lambda x: (x[1][3] != "excepción del plano", x[1][0].estante.numero, x[1][0].numero,
                                   x[1][1], x[1][2], x[0].numero))
        destino = {}
        # Entrepaños de paso por encima de cualquiera en uso: no chocan con la restricción de unicidad.
        paso = max([TEMPORAL - 1] + [c.entrepano for c in cajas]) + 1
        for c, (cu, ent, pos, regla) in deseos:
            cuerpos = [x for x in _cuerpos_de(cu.estante.deposito.codigo, cu.estante.numero)]
            lugar = (cu, ent, pos)
            if (cu.pk, ent, pos) in ocupadas or not (1 <= ent <= cu.entrepanos and 1 <= pos <= cu.cajas_por_entrepano):
                lugar = _siguiente_libre(cuerpos, cu, max(ent, 1), max(pos, 1), ocupadas)
                informe["choques"].append({"caja": c.numero, "subseccion": c.sigla,
                                           "deseado": f"{cu.signatura}-EN{ent} posición {pos}",
                                           "asignado": f"{lugar[0].signatura}-EN{lugar[1]} posición {lugar[2]}" if lugar else "sin lugar"})
            if lugar is None:
                informe["sin_lugar"].append({"caja": c.numero, "subseccion": c.sigla,
                                             "matriz": (c.ubicacion_matriz or {}).get("texto", "")})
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

        mover = [(c, lugar, regla) for c, lugar, regla in destino.values()
                 if (c.cuerpo_id, c.entrepano, c.posicion) != (lugar[0].pk, lugar[1], lugar[2])]
        # Dos pasos: primero a un lugar de paso, luego al definitivo (evita choques de unicidad).
        for i, (c, _, _) in enumerate(mover):
            Caja.objects.filter(pk=c.pk).update(entrepano=paso + i)
        for c, (cu, ent, pos), regla in mover:
            antes = f"{c.signatura} posición {c.posicion}"
            Caja.objects.filter(pk=c.pk).update(cuerpo=cu, entrepano=ent, posicion=pos)
            informe["reubicadas"].append({
                "caja": c.numero, "subseccion": c.sigla, "antes": antes,
                "despues": f"{cu.signatura}-EN{ent} posición {pos}", "regla": regla,
            })

        _retirar_vacios(plano, informe)

        if (informe["estantes_creados"] or informe["cuerpos_creados"] or informe["cuerpos_ajustados"]
                or informe["reubicadas"] or informe["retirados"]):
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
