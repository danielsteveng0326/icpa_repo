"""Instrumentos archivísticos del equipo: registro con versiones (Acuerdo AGN 001 de 2024).

Cada instrumento (instructivo, cuadro, TCA, BANTER, FUID, plan, política…) guarda sus
versiones con el archivo, la huella SHA-256, la fecha y los cambios. Nada se borra: una
versión nueva deja la anterior en el historial y un instrumento se deroga o se archiva.

Con el BANTER (INS.03) y la TCA (INS.05), una versión nueva del documento actualiza el
sistema («Actualizar desde esta versión»): el árbol del BANTER y la clasificación
propuesta, o el acceso de cada serie y la versión pública de lo clasificado.

Dónde quedan los documentos: en `instancia/media/instrumentos/<código>/`, una carpeta
por instrumento con todas sus versiones (`INS.06/INS.06_v1.pdf`, `INS.06_v2.pdf`…). Esa
carpeta entra en los respaldos y no se toca al actualizar el sistema.

`datos/instrumentos/` es otra cosa: la semilla que trae el paquete de instalación
(`catalogo.json` y sus documentos). `sembrar` la carga en una instalación nueva, y en modo
desarrollador `incluir_en_paquete` agrega ahí un instrumento del sistema para que la
próxima instalación desde la USB lo traiga cargado.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import shutil
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.db import transaction
from django.utils import timezone

from ..models import Instrumento, VersionInstrumento
from . import auditoria

RUTA_DATOS = Path(settings.BASE_DIR) / "datos" / "instrumentos"
RUTA_CATALOGO = RUTA_DATOS / "catalogo.json"
MODULOS_ACTUALIZABLES = (Instrumento.Modulo.BANTER, Instrumento.Modulo.TCA)


MODULOS_ARCHIVO = ("banter", "trd", "ccd", "tvd", "pinar", "fuid", "tca")
MODULOS_DOCUMENTOS = ("valoracion", "historia", "diagnostico", "sic")


def publicados(modulos):
    return Instrumento.objects.filter(modulo__in=modulos, publico=True, activo=True,
        estado=Instrumento.Estado.VIGENTE, versiones__vigente=True, versiones__anulada=False).distinct()


def agregar_original(version, archivo, fecha_copia, usuario=""):
    from ..models import ArchivoVersion

    nombre = Path(archivo.name).name
    digest = huella(archivo)
    if version.anulada or digest == version.sha256 or version.originales.filter(sha256=digest).exists():
        raise ValueError("La versión está anulada o ya contiene este archivo.")
    adicional = ArchivoVersion(version=version, nombre_original=nombre, fecha_copia=fecha_copia,
                               cargado_por=_quien(usuario), sha256=digest)
    base = Path(version.archivo.name)
    ruta = base.with_name(f"{base.stem}_{digest[:16]}{Path(nombre).suffix.lower()}")
    with transaction.atomic():
        adicional.archivo.save(ruta.as_posix(), archivo, save=False)
        adicional.save()
        auditoria.registrar("instrumentos", f"Original adicional de {version}", usuario=usuario, objeto=version,
                            datos={"archivo": nombre, "sha256": digest, "fecha_copia": fecha_copia.isoformat()})
    return adicional


def huella(archivo) -> str:
    h = hashlib.sha256()
    archivo.seek(0)
    for bloque in iter(lambda: archivo.read(1 << 16), b""):
        h.update(bloque)
    archivo.seek(0)
    return h.hexdigest()


def _quien(usuario) -> str:
    return str(getattr(usuario, "username", usuario) or "")[:150]


def siguiente_codigo(prefijo: str = "INS.") -> str:
    """Código que sigue en la serie del equipo: con INS.03 e INS.05 propone INS.06."""
    numeros = [int(c[len(prefijo):]) for c in Instrumento.objects.filter(codigo__startswith=prefijo)
               .values_list("codigo", flat=True) if c[len(prefijo):].isdigit()]
    return f"{prefijo}{(max(numeros) + 1 if numeros else 1):02d}"


def siguiente_numero(instrumento: Instrumento) -> str:
    numeros = [int(n) for n in instrumento.versiones.values_list("numero", flat=True) if str(n).isdigit()]
    return str(max(numeros) + 1 if numeros else 1)


def nueva_version(instrumento: Instrumento, archivo, numero: str, fecha_documento=None, cambios: str = "",
                  usuario="", vigente: bool = True, fecha_copia=None) -> VersionInstrumento:
    """Guarda una versión con su archivo en la carpeta del instrumento. Si es la vigente, las anteriores pasan al
    historial."""
    nombre = Path(getattr(archivo, "name", "") or "documento").name
    with transaction.atomic():
        v = VersionInstrumento(
            instrumento=instrumento, numero=str(numero).strip()[:20], nombre_original=nombre[:255],
            sha256=huella(archivo), fecha_documento=fecha_documento, fecha_copia=fecha_copia, cambios=cambios,
            cargado_por=_quien(usuario), vigente=vigente)
        extension = Path(nombre).suffix.lower()
        v.archivo.save(f"{instrumento.codigo}_v{v.numero}{extension}".replace(" ", "_"), archivo, save=False)
        v.save()
        if vigente:
            instrumento.versiones.exclude(pk=v.pk).update(vigente=False)
        auditoria.registrar(
            "instrumentos", f"{instrumento.codigo}: versión {v.numero} cargada" + (" (vigente)" if vigente else ""),
            usuario=usuario, objeto=v, datos={"archivo": nombre, "guardado_en": v.archivo.name, "sha256": v.sha256,
                                              "cambios": cambios})
    return v


def hacer_vigente(version: VersionInstrumento, usuario="") -> None:
    if version.anulada:
        raise ValueError("Una versión anulada no puede ser la vigente.")
    with transaction.atomic():
        version.instrumento.versiones.exclude(pk=version.pk).update(vigente=False)
        version.vigente = True
        version.save(update_fields=["vigente"])
        auditoria.registrar("instrumentos", f"{version.instrumento.codigo}: la versión {version.numero} queda como "
                                            "vigente", usuario=usuario, objeto=version)


def anular_version(version: VersionInstrumento, motivo: str, usuario="") -> VersionInstrumento | None:
    """Anula una versión cargada por error. Queda en el historial con su motivo; no se borra el archivo.

    Si era la vigente, pasa a vigente la versión anterior no anulada. Devuelve la nueva vigente, si cambió.
    """
    motivo = (motivo or "").strip()
    if not motivo:
        raise ValueError("Escriba el motivo de la anulación.")
    if version.anulada:
        raise ValueError("Esa versión ya está anulada.")
    nueva = None
    with transaction.atomic():
        era_vigente = version.vigente
        version.anulada, version.vigente = True, False
        version.motivo_anulacion, version.anulada_por, version.anulada_el = motivo[:255], _quien(usuario), timezone.now()
        version.save(update_fields=["anulada", "vigente", "motivo_anulacion", "anulada_por", "anulada_el"])
        if era_vigente:
            nueva = (version.instrumento.versiones.filter(anulada=False).exclude(pk=version.pk)
                     .order_by("-cargado_el", "-pk").first())
            if nueva is not None:
                nueva.vigente = True
                nueva.save(update_fields=["vigente"])
        auditoria.registrar(
            "instrumentos", f"{version.instrumento.codigo}: versión {version.numero} anulada", usuario=usuario,
            objeto=version, datos={"motivo": motivo, "vigente_ahora": nueva.numero if nueva else None})
    return nueva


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
                copia = dt.date.fromisoformat(v["fecha_copia"]) if v.get("fecha_copia") else None
                version = nueva_version(ins, File(fh, name=v.get("nombre_original") or archivo.name), v["numero"],
                                        fecha, v.get("cambios", ""), usuario, fecha_copia=copia)
            for adj in v.get("originales", []):
                with (ruta.parent / adj["archivo"]).open("rb") as fh:
                    agregar_original(version, File(fh, name=adj["nombre_original"]),
                                     dt.date.fromisoformat(adj["fecha_copia"]), usuario)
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


# ---------------------------------------------------------------------------
# Paquete de instalación (modo desarrollador): datos/instrumentos/catalogo.json
# ---------------------------------------------------------------------------
def _leer_catalogo(ruta: Path) -> dict:
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        datos = {}
    datos.setdefault("instrumentos", [])
    return datos


def _escribir_catalogo(datos: dict, ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def en_paquete(instrumento: Instrumento, ruta: Path | None = None) -> bool:
    ruta = ruta or RUTA_CATALOGO
    return any(e.get("codigo") == instrumento.codigo for e in _leer_catalogo(ruta)["instrumentos"])


def _archivos_de(entrada: dict) -> set[str]:
    return {f["archivo"] for v in entrada.get("versiones", []) for f in [v, *v.get("originales", [])]}


def incluir_en_paquete(instrumento: Instrumento, usuario="", ruta: Path | None = None) -> dict:
    """Copia los documentos del instrumento a datos/instrumentos y lo registra en catalogo.json.

    Así la próxima instalación desde la USB lo trae cargado, como el INS.03 y el INS.05. Van las versiones no
    anuladas, con la vigente al final (`sembrar` deja vigente la última). Los nombres de archivo van sin tildes.
    """
    ruta = ruta or RUTA_CATALOGO
    carpeta = ruta.parent
    versiones = sorted(instrumento.versiones.filter(anulada=False), key=lambda v: (v.vigente, v.cargado_el, v.pk))
    if not versiones:
        raise ValueError("El instrumento no tiene documentos para incluir en el paquete.")
    carpeta.mkdir(parents=True, exist_ok=True)
    entradas = []
    for v in versiones:
        origen = Path(v.archivo.path)
        if not origen.exists():
            raise ValueError(f"Falta el archivo de la versión {v.numero} ({v.archivo.name}).")
        nombre = Path(v.archivo.name).name  # INS.06_v1.pdf: el nombre que le da el sistema, sin tildes
        shutil.copy2(origen, carpeta / nombre)
        adicionales = []
        for adj in v.originales.all():
            copia = Path(adj.archivo.path)
            shutil.copy2(copia, carpeta / copia.name)
            adicionales.append({"archivo": copia.name, "nombre_original": adj.nombre_original,
                                "fecha_copia": adj.fecha_copia.isoformat()})
        entradas.append({"numero": v.numero, "archivo": nombre, "nombre_original": v.nombre_original,
                         "originales": adicionales, "fecha_copia": v.fecha_copia.isoformat() if v.fecha_copia else None,
                         "fecha_documento": v.fecha_documento.isoformat() if v.fecha_documento else None,
                         "cambios": v.cambios})
    entrada = {
        "codigo": instrumento.codigo, "nombre": instrumento.nombre, "tipo": instrumento.tipo,
        "modulo": instrumento.modulo, "objetivo": instrumento.objetivo, "normativa": instrumento.normativa,
        "responsable": instrumento.responsable, "estado": instrumento.estado, "publico": instrumento.publico,
        "versiones": entradas,
    }
    catalogo = _leer_catalogo(ruta)
    anterior = next((e for e in catalogo["instrumentos"] if e.get("codigo") == instrumento.codigo), None)
    if anterior is not None:
        catalogo["instrumentos"][catalogo["instrumentos"].index(anterior)] = entrada
        for sobrante in _archivos_de(anterior) - _archivos_de(entrada):
            (carpeta / sobrante).unlink(missing_ok=True)
    else:
        catalogo["instrumentos"].append(entrada)
    _escribir_catalogo(catalogo, ruta)
    auditoria.registrar(
        "instrumentos", f"{instrumento.codigo}: incluido en el paquete de instalación ({len(entradas)} versiones)",
        usuario=usuario, objeto=instrumento, datos={"archivos": [e["archivo"] for e in entradas]})
    return entrada


def quitar_del_paquete(instrumento: Instrumento, usuario="", ruta: Path | None = None) -> bool:
    """Quita el instrumento del catálogo del paquete y sus documentos de datos/instrumentos. No toca el sistema."""
    ruta = ruta or RUTA_CATALOGO
    catalogo = _leer_catalogo(ruta)
    entrada = next((e for e in catalogo["instrumentos"] if e.get("codigo") == instrumento.codigo), None)
    if entrada is None:
        return False
    catalogo["instrumentos"].remove(entrada)
    otros = set().union(*(_archivos_de(e) for e in catalogo["instrumentos"])) if catalogo["instrumentos"] else set()
    for archivo in _archivos_de(entrada) - otros:
        (ruta.parent / archivo).unlink(missing_ok=True)
    _escribir_catalogo(catalogo, ruta)
    auditoria.registrar("instrumentos", f"{instrumento.codigo}: quitado del paquete de instalación", usuario=usuario,
                        objeto=instrumento, datos={"archivos": sorted(_archivos_de(entrada))})
    return True
