"""Plano del depósito: la estantería tal como se ve en la sala.

El plano (datos/plano_deposito.json) se tomó de la fotografía de la sala: cinco
estantes metálicos de cinco entrepaños y cuatro cajas por entrepaño. La matriz
del Fondo Alcaldía, en cambio, ubica cajas hasta el entrepaño 8 del estante 2.

Al aplicar el plano:
  * se crean o ajustan los estantes con la geometría de la foto;
  * una caja que la matriz pone en un entrepaño que el estante no tiene sigue en
    el estante siguiente, en orden de lectura (de arriba abajo, de izquierda a
    derecha). Por ejemplo, estante 2, entrepaño 6, posición 1 → estante 3,
    entrepaño 1, posición 1;
  * la caja conserva en sus notas la ubicación original de la matriz y queda
    marcada para verificar en sitio. Nada se borra.

Es idempotente: aplicarlo dos veces no mueve nada la segunda vez.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.db import transaction

RUTA_PLANO = Path(settings.BASE_DIR) / "datos" / "plano_deposito.json"
MARCA_NOTA = "Reubicada al aplicar el plano del depósito"


@lru_cache(maxsize=1)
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


def aplicar(plano: dict | None = None, usuario="") -> dict:
    from ..models import Caja, Deposito, Estante
    from . import auditoria

    plano = plano if plano is not None else cargar()
    informe = {"estantes_creados": 0, "estantes_ajustados": 0, "reubicadas": [], "sin_lugar": []}
    if not plano:
        return informe

    with transaction.atomic():
        for dep in plano.get("depositos", []):
            deposito, _ = Deposito.objects.get_or_create(
                codigo=str(dep["codigo"]), defaults={"nombre": dep.get("nombre") or f"Depósito {dep['codigo']}"})
            orden: list[tuple] = []
            led = 0
            for i, e in enumerate(dep.get("estantes", []), start=1):
                est, creado = Estante.objects.get_or_create(
                    deposito=deposito, numero=int(e["numero"]), cara=str(e.get("cara", "A")),
                    defaults={"entrepanos": int(e["entrepanos"]), "cajas_por_entrepano": int(e["cajas_por_entrepano"])},
                )
                informe["estantes_creados"] += int(creado)
                # Una sola tira recorre la pared: cada estante empieza donde terminó el anterior.
                if est.orden_mapa != i or est.led_inicio != led:
                    est.orden_mapa, est.led_inicio = i, led
                    est.save(update_fields=["orden_mapa", "led_inicio"])
                orden.append((est, int(e["entrepanos"]), int(e["cajas_por_entrepano"])))
                led += int(e["entrepanos"]) * int(e["cajas_por_entrepano"]) * est.leds_por_caja

            capacidad = [ent * cpe for _, ent, cpe in orden]
            ocupadas = {
                (c.estante_id, c.entrepano, c.posicion)
                for c in Caja.objects.filter(estante__in=[o[0] for o in orden])
            }
            for k, (est, ent_max, cpe) in enumerate(orden):
                cpe_actual = est.cajas_por_entrepano
                for caja in list(est.cajas.order_by("entrepano", "posicion")):
                    if caja.entrepano <= ent_max and caja.posicion <= cpe:
                        continue
                    idx = (caja.entrepano - 1) * cpe_actual + (caja.posicion - 1)
                    j = k
                    while j < len(orden) and idx >= capacidad[j]:
                        idx -= capacidad[j]
                        j += 1
                    destino = None
                    while j < len(orden) and destino is None:
                        dest, _, cpe_d = orden[j]
                        while idx < capacidad[j]:
                            lugar = (dest.pk, idx // cpe_d + 1, idx % cpe_d + 1)
                            if lugar not in ocupadas:
                                destino = (dest, lugar[1], lugar[2])
                                break
                            idx += 1
                        if destino is None:
                            j, idx = j + 1, 0
                    antes = f"estante {est.numero} cara {est.cara}, entrepaño {caja.entrepano}, posición {caja.posicion}"
                    if destino is None:
                        informe["sin_lugar"].append({"caja": caja.numero, "matriz": antes})
                        continue
                    dest, ent, pos = destino
                    ocupadas.discard((caja.estante_id, caja.entrepano, caja.posicion))
                    ocupadas.add((dest.pk, ent, pos))
                    despues = f"estante {dest.numero} cara {dest.cara}, entrepaño {ent}, posición {pos}"
                    nota = (f"Ubicación según la matriz: {antes}. {MARCA_NOTA} (fotografía de la sala): "
                            f"{despues}. Verificar en sitio.")
                    caja.notas = (caja.notas + "\n" + nota).strip() if caja.notas else nota
                    caja.estante, caja.entrepano, caja.posicion = dest, ent, pos
                    caja.save(update_fields=["estante", "entrepano", "posicion", "notas"])
                    informe["reubicadas"].append({"caja": caja.numero, "matriz": antes, "plano": despues})

            for est, ent_max, cpe in orden:
                if (est.entrepanos, est.cajas_por_entrepano) != (ent_max, cpe):
                    est.entrepanos, est.cajas_por_entrepano = ent_max, cpe
                    est.save(update_fields=["entrepanos", "cajas_por_entrepano"])
                    informe["estantes_ajustados"] += 1

        if informe["estantes_creados"] or informe["estantes_ajustados"] or informe["reubicadas"]:
            auditoria.registrar(
                "plano_deposito",
                f"Plano del depósito aplicado: {informe['estantes_creados']} estantes creados, "
                f"{informe['estantes_ajustados']} ajustados, {len(informe['reubicadas'])} cajas reubicadas",
                usuario=usuario, datos=informe,
            )
    return informe
