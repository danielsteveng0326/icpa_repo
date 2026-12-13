"""Instrumentos archivísticos del equipo: registro con versiones (Acuerdo AGN 001 de 2024).

Cada instrumento (instructivo, cuadro, TCA, BANTER, FUID, plan, política…) guarda sus
versiones con el archivo, la huella SHA-256, la fecha y los cambios. Nada se borra: una
versión nueva deja la anterior en el historial y un instrumento se deroga o se archiva.

Con el BANTER (INS.03) y la TCA (INS.05), una versión nueva del documento actualiza el
sistema («Actualizar desde esta versión»): el árbol del BANTER y la clasificación
propuesta, o el acceso de cada serie y la versión pública de lo clasificado.

`sembrar` carga los instrumentos de `datos/instrumentos/catalogo.json` en una
instalación nueva.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.db import transaction

from ..models import Instrumento, VersionInstrumento
from . import auditoria

RUTA_DATOS = Path(settings.BASE_DIR) / "datos" / "instrumentos"
RUTA_CATALOGO = RUTA_DATOS / "catalogo.json"
MODULOS_ACTUALIZABLES = (Instrumento.Modulo.BANTER, Instrumento.Modulo.TCA)


def huella(archivo) -> str:
    h = hashlib.sha256()
    archivo.seek(0)
    for bloque in iter(lambda: archivo.read(1 << 16), b""):
        h.update(bloque)
    archivo.seek(0)
    return h.hexdigest()


def nueva_version(instrumento: Instrumento, archivo, numero: str, fecha_documento=None, cambios: str = "",
                  usuario="", vigente: bool = True) -> VersionInstrumento:
    """Guarda una versión con su archivo. Si es la vigente, las anteriores pasan al historial."""
    nombre = Path(getattr(archivo, "name", "") or "documento").name
    with transaction.atomic():
        v = VersionInstrumento(
            instrumento=instrumento, numero=str(numero).strip()[:20], nombre_original=nombre[:255],
            sha256=huella(archivo), fecha_documento=fecha_documento, cambios=cambios,
            cargado_por=str(getattr(usuario, "username", usuario) or "")[:150], vigente=vigente)
        extension = Path(nombre).suffix.lower()
        v.archivo.save(f"{instrumento.codigo}_v{v.numero}{extension}".replace(" ", "_"), archivo, save=False)
        v.save()
        if vigente:
            instrumento.versiones.exclude(pk=v.pk).update(vigente=False)
        auditoria.registrar(
            "instrumentos", f"{instrumento.codigo}: versión {v.numero} cargada" + (" (vigente)" if vigente else ""),
            usuario=usuario, objeto=v, datos={"archivo": nombre, "sha256": v.sha256, "cambios": cambios})
    return v


def sembrar(usuario="", ruta: Path | None = None) -> dict:
    """Crea los instrumentos del catálogo que faltan, con sus versiones. No toca los que ya existen."""
    ruta = ruta or RUTA_CATALOGO
    if not ruta.exists():
        return {"creados": 0, "versiones": 0}
    catalogo = json.loads(ruta.read_text(encoding="utf-8"))
    creados = versiones = 0
    for e in catalogo.get("instrumentos", []):
        ins, nuevo = Instrumento.objects.get_or_create(codigo=e["codigo"], defaults={
            "nombre": e["nombre"], "tipo": e.get("tipo", Instrumento.Tipo.INSTRUCTIVO), "objetivo": e.get("objetivo", ""),
            "normativa": e.get("normativa", ""), "modulo": e.get("modulo", ""), "responsable": e.get("responsable", ""),
            "estado": e.get("estado", Instrumento.Estado.VIGENTE), "publico": bool(e.get("publico", False)),
        })
        creados += nuevo
        for v in e.get("versiones", []):
            archivo = ruta.parent / v["archivo"]
            if ins.versiones.filter(numero=str(v["numero"])).exists() or not archivo.exists():
                continue
            fecha = dt.date.fromisoformat(v["fecha_documento"]) if v.get("fecha_documento") else None
            with archivo.open("rb") as fh:
                nueva_version(ins, File(fh, name=archivo.name), v["numero"], fecha, v.get("cambios", ""), usuario)
            versiones += 1
        if nuevo and ins.estado == Instrumento.Estado.VIGENTE and not ins.fecha_aprobacion:
            vig = ins.vigente
            if vig and vig.fecha_documento:
                ins.fecha_aprobacion = vig.fecha_documento
                ins.save(update_fields=["fecha_aprobacion"])
    if creados or versiones:
        auditoria.registrar("instrumentos", f"Instrumentos del equipo cargados: {creados} nuevos, {versiones} versiones",
                            usuario=usuario, datos={"catalogo": str(ruta.name)})
    return {"creados": creados, "versiones": versiones}


def actualizar_modulo(version: VersionInstrumento, usuario="") -> dict:
    """«Actualizar desde esta versión»: BANTER (árbol, clasificación propuesta y TCA) o TCA."""
    from . import banter, ccd, tca

    modulo = version.instrumento.modulo
    if modulo == Instrumento.Modulo.BANTER:
        resumen = banter.cargar_del_instructivo(version, usuario=usuario)
        resumen["reclasificacion"] = ccd.reclasificar(usuario=usuario)
        resumen["tca"] = tca.aplicar(usuario=usuario)
        return resumen
    if modulo == Instrumento.Modulo.TCA:
        return tca.cargar_del_instructivo(version, usuario=usuario)
    raise ValueError("Solo el BANTER y la TCA actualizan el sistema desde el documento.")


def cargar_vigentes(usuario="") -> dict:
    """Actualiza BANTER y TCA desde sus versiones vigentes (instalación nueva o actualización del corte)."""
    salida = {}
    for modulo in MODULOS_ACTUALIZABLES:
        ins = (Instrumento.objects.filter(modulo=modulo, activo=True).exclude(estado=Instrumento.Estado.DEROGADO)
               .order_by("codigo").first())
        v = ins.vigente if ins else None
        if v is not None and v.archivo and Path(v.archivo.path).suffix.lower() == ".docx":
            salida[modulo] = actualizar_modulo(v, usuario=usuario)
    return salida
