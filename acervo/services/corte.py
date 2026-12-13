"""Corte de avance del equipo que viene cargado en una instalación nueva (`datos/corte.json`).

Un corte reúne la matriz de descripción, los instrumentos del equipo (BANTER INS.03 y
TCA INS.05, con sus documentos) y las fotografías. `cargar` los deja en el sistema en
este orden: instrumentos, BANTER y TCA (para que la matriz se clasifique con el BANTER
del equipo y se aplique la TCA), matriz y fotografías.

Es idempotente: si el sistema ya tiene descripciones, no vuelve a importar la matriz a
menos que se pida (`forzar`), para no pisar el trabajo hecho en el sistema. Aun con
`forzar`, una subsección con trabajo hecho en el sistema no se reemplaza: el informe lo
explica y el reemplazo se hace a mano (`importar_matriz --forzar-reemplazo`).
"""
from __future__ import annotations

import json
from pathlib import Path

from django.conf import settings

from ..models import LoteImportacion, Nivel, Termino, UnidadDescripcion
from . import auditoria, fotografias, instrumentos

RUTA = Path(settings.BASE_DIR) / "datos" / "corte.json"


def leer() -> dict:
    try:
        return json.loads(RUTA.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def cargar(usuario="", forzar: bool = False) -> dict:
    from .importador import ReemplazoBloqueado, importar_matriz

    corte = leer()
    salida = {"nombre": corte.get("nombre", "Corte del equipo"), "fecha": corte.get("fecha", ""), "unidades": 0,
              "matrices": [], "instrumentos": instrumentos.sembrar(usuario=usuario)}
    if forzar or not Termino.objects.filter(instrumento__isnull=False).exists():
        modulos = instrumentos.cargar_vigentes(usuario=usuario)
        salida["modulos"] = {k: {"version": v.get("version"), "avisos": v.get("avisos", [])} for k, v in modulos.items()}
    hay = UnidadDescripcion.objects.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE]).exists()
    if forzar or not hay:
        for nombre in corte.get("matrices", []):
            ruta = Path(settings.BASE_DIR) / "datos" / nombre
            if not ruta.exists():
                salida["matrices"].append({"archivo": nombre, "error": "no está en datos/"})
                continue
            try:
                inf = importar_matriz(ruta, usuario=usuario)
            except ReemplazoBloqueado as exc:
                salida["matrices"].append({"archivo": nombre, "error": str(exc)})
                continue
            lote = LoteImportacion.objects.order_by("-pk").first()
            if lote is not None:
                lote.informe = {**lote.informe, "corte": {k: corte.get(k, "") for k in
                                                          ("fecha", "nombre", "descripcion", "archivo_original")}}
                lote.save(update_fields=["informe"])
            salida["matrices"].append({"archivo": nombre, "unidades": inf.creados, "subsecciones": inf.subseccion})
            salida["unidades"] += inf.creados
    salida["fotografias"] = fotografias.sembrar()
    auditoria.registrar("corte", f"{salida['nombre']} preparado: {salida['unidades']} unidades importadas, "
                                 f"{salida['instrumentos']['creados']} instrumentos nuevos, "
                                 f"{salida['fotografias']} fotografías", usuario=usuario, datos=salida)
    return salida


def vigente() -> dict | None:
    """El corte de la última importación, si vino de un corte del equipo; si no, la última importación."""
    lote = LoteImportacion.objects.order_by("-fecha", "-pk").first()
    if lote is None:
        return None
    c = (lote.informe or {}).get("corte")
    if c:
        return {"nombre": c.get("nombre"), "fecha": c.get("fecha"), "descripcion": c.get("descripcion"),
                "archivo": lote.archivo, "importado": lote.fecha}
    return {"nombre": f"Matriz «{lote.archivo}»", "fecha": lote.fecha.date().isoformat(), "descripcion": "",
            "archivo": lote.archivo, "importado": lote.fecha}
