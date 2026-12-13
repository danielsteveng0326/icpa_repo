"""Tabla de control de acceso del equipo (INS.05): versión pública de lo clasificado.

Ley 1712 de 2014, art. 18 (información clasificada) y 19 (reservada); Ley 1437 de 2011,
art. 24. La TCA del equipo clasifica cada serie, subserie o unidad documental del BANTER
(INS.03). Decisión de Daniel (2026-12-13): lo clasificado se publica en **versión pública**,
como los datos sensibles (4.6, P29): el catálogo público lo describe sin los nombres de las
personas ni el contenido detallado, y la consulta completa es en sala.

* `cargar_del_instructivo` pone el acceso de cada término del BANTER según la tabla.
* `aplicar` marca las unidades de lo clasificado (origen «tca») y quita las marcas de la
  TCA que ya no correspondan. Nunca toca una marca del archivista ni una excepción.
* Si el archivista quita una marca de la TCA, queda como «excepción», con su motivo, y la
  TCA no la vuelve a poner (`sensibles.marcar`).
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict

from django.db import transaction
from django.utils import timezone

from ..models import Instrumento, Nivel, NivelAcceso, OrigenSensible, Termino, UnidadDescripcion
from . import auditoria, instructivos
from .banter import claves_de, en_arbol
from .normalizar import normalizar

FUNDAMENTO = {
    NivelAcceso.CLASIFICADA: "Ley 1712 de 2014, art. 18",
    NivelAcceso.RESERVADA: "Ley 1712 de 2014, art. 19",
    NivelAcceso.PUBLICO: "Ley 1712 de 2014, art. 2",
}
RESTRINGE = (NivelAcceso.CLASIFICADA, NivelAcceso.RESERVADA)
# Como la escribe la TCA del equipo (la columna «Clasificación»); el fundamento va aparte.
ETIQUETA = {NivelAcceso.PUBLICO: "Pública", NivelAcceso.CLASIFICADA: "Clasificada", NivelAcceso.RESERVADA: "Reservada"}


def instrumento_tca() -> Instrumento | None:
    return (Instrumento.objects.filter(modulo=Instrumento.Modulo.TCA, activo=True)
            .exclude(estado=Instrumento.Estado.DEROGADO).order_by("codigo").first())


def referencia() -> str:
    """«TCA INS.05 v1»: la versión vigente de la TCA del equipo, para el motivo de las marcas."""
    ins = instrumento_tca()
    v = ins.vigente if ins else None
    return f"TCA {v}" if v else "TCA del equipo"


def cargar_del_instructivo(version, usuario="") -> dict:
    """Pone el acceso de cada término del BANTER según la TCA del equipo y la aplica a las unidades."""
    ins = instructivos.leer(version.archivo.path)
    if ins.tipo != "tca":
        raise ValueError("El documento no tiene la tabla de la TCA (No · Serie · Subserie o unidad · Clasificación).")
    arbol = list(Termino.objects.filter(en_arbol(), activo=True,
                                        tipo__in=[Termino.Tipo.SERIE, Termino.Tipo.TIPOLOGIA]).select_related("padre"))
    if not arbol:
        raise ValueError("Cargue primero el BANTER del equipo (INS.03): la TCA clasifica sus series y subseries.")
    con_hijos = {t.padre_id for t in arbol if t.padre_id}
    hojas = [t for t in arbol if t.pk not in con_hijos]
    por_orden = defaultdict(list)
    for t in hojas:
        por_orden[t.orden].append(t)

    resumen = {"filas": len(ins.filas), "asignados": 0, "cambiados": 0, "avisos": list(ins.avisos),
               "por_acceso": Counter(), "version": str(version)}
    asignados = set()
    with transaction.atomic():
        for fila in ins.filas:
            acceso = instructivos.acceso_de(fila["clasificacion"])
            # «CERTIFICADOS / CONSTANCIAS»: subserie / unidad. «COMISORIO Y/O EXHORTOS» es un solo nombre.
            nombre = re.split(r"\s+/\s+", fila["subserie_o_unidad"])[-1].strip()
            serie_n, nombre_n = normalizar(fila["serie"]), normalizar(nombre)

            def coincide(t, serie_n=serie_n, nombre_n=nombre_n):
                return normalizar(t.partes[0]) == serie_n and normalizar(t.termino) == nombre_n

            no = int(fila["no"]) if str(fila["no"]).isdigit() else None
            candidatos = [t for t in por_orden.get(no, []) if coincide(t)] or [t for t in hojas if coincide(t)]
            if len(candidatos) != 1:
                resumen["avisos"].append(
                    f"Fila {fila['no']} ({fila['serie']} › {fila['subserie_o_unidad']}): "
                    + ("no está en el BANTER del equipo." if not candidatos else "coincide con varios términos del BANTER."))
                continue
            t = candidatos[0]
            asignados.add(t.pk)
            resumen["por_acceso"][acceso] += 1
            if t.acceso != acceso:
                t.acceso = acceso
                t.save(update_fields=["acceso"])
                resumen["cambiados"] += 1
        # Lo que la TCA ya no clasifica pierde la clasificación anterior.
        sueltos = Termino.objects.exclude(acceso="").exclude(pk__in=asignados)
        resumen["sin_clasificar_ahora"] = [t.ruta for t in sueltos]
        sueltos.update(acceso="")
        resumen["asignados"] = len(asignados)
        resumen["hojas_sin_fila"] = [t.ruta for t in hojas if t.pk not in asignados]
        resumen["por_acceso"] = dict(resumen["por_acceso"])
        auditoria.registrar(
            "tca", f"TCA del equipo cargada desde {version}: {resumen['asignados']} categorías del BANTER clasificadas "
                   f"({resumen['cambiados']} cambiaron)", usuario=usuario, objeto=version, datos=resumen)
        resumen["aplicacion"] = aplicar(usuario=usuario, ref=f"TCA {version}")
    return resumen


def _accesos() -> dict[str, Termino]:
    return {t.normalizado: t for t in Termino.objects.filter(activo=True).exclude(acceso="").select_related("padre")}


def termino_de(unidad, accesos: dict | None = None) -> Termino | None:
    """El término del BANTER que da el acceso de la unidad (el más específico que la TCA clasifica)."""
    from .banter import ruta_de

    accesos = _accesos() if accesos is None else accesos
    ruta = ruta_de(unidad)
    if not ruta:
        return None
    return next((accesos[k] for k in claves_de(*ruta) if k in accesos), None)


def motivo_para(t: Termino, ref: str) -> str:
    return f"{ref} · {t.ruta} ({ETIQUETA.get(t.acceso, t.acceso).lower()}) · {FUNDAMENTO.get(t.acceso, '')}"[:255]


def aplicar(usuario="", ref: str | None = None, unidades=None) -> dict:
    """Marca en versión pública las unidades de lo clasificado y quita las marcas de la TCA que ya no aplican."""
    from .sensibles import TIPO_ALERTA

    ref = ref or referencia()
    accesos = _accesos()
    qs = unidades if unidades is not None else UnidadDescripcion.objects.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE])
    qs = qs.select_related("padre__padre")
    if not accesos:
        qs = qs.filter(origen_sensible=OrigenSensible.TCA)
    cambiadas, marcadas, quitadas, respetadas = [], 0, 0, 0
    ahora = timezone.now()
    for u in qs:
        t = termino_de(u, accesos) if accesos else None
        if t is not None and t.acceso in RESTRINGE:
            if u.origen_sensible in (OrigenSensible.ARCHIVISTA, OrigenSensible.EXCEPCION) or (
                    u.datos_sensibles and u.origen_sensible != OrigenSensible.TCA):
                respetadas += 1
                continue
            motivo = motivo_para(t, ref)
            if u.datos_sensibles and u.origen_sensible == OrigenSensible.TCA and u.motivo_sensible == motivo:
                continue
            u.datos_sensibles, u.origen_sensible, u.motivo_sensible = True, OrigenSensible.TCA, motivo
            u.alertas_calidad = [a for a in u.alertas_calidad if a.get("tipo") != TIPO_ALERTA]
            marcadas += 1
        elif u.origen_sensible == OrigenSensible.TCA:
            u.datos_sensibles, u.origen_sensible, u.motivo_sensible = False, OrigenSensible.NINGUNO, ""
            quitadas += 1
        else:
            continue
        u.modificado = ahora
        # bulk_update no pasa por save(): el texto de la consulta libre se recalcula aquí, para que lo que queda
        # en versión pública no se encuentre por los nombres ni por el contenido que se ocultan (4.6).
        u.texto_publico = u.construir_texto_busqueda(publico=True)
        cambiadas.append(u)
    if cambiadas:
        with transaction.atomic():
            UnidadDescripcion.objects.bulk_update(
                cambiadas, ["datos_sensibles", "origen_sensible", "motivo_sensible", "alertas_calidad", "texto_publico",
                            "modificado"],
                batch_size=500)
            auditoria.registrar(
                "tca", f"{ref} aplicada: {marcadas} unidades en versión pública, {quitadas} marcas retiradas, "
                       f"{respetadas} marcas del archivista respetadas", usuario=usuario,
                datos={"marcadas": marcadas, "quitadas": quitadas, "respetadas": respetadas,
                       "ejemplos": [u.codigo_referencia for u in cambiadas[:20]]})
    return {"marcadas": marcadas, "quitadas": quitadas, "respetadas": respetadas, "referencia": ref}


def tabla(fondo=None) -> list[dict]:
    """Filas de la TCA del equipo con el conteo de unidades: [{t, partes, unidades, version_publica, excepciones}]."""
    from .banter import ruta_de

    accesos = _accesos()
    if not accesos:
        return []
    conteo, publicas, excepciones = Counter(), Counter(), Counter()
    qs = UnidadDescripcion.objects.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE])
    if fondo is not None:
        qs = qs.filter(fondo=fondo)
    for u in qs.select_related("padre__padre"):
        ruta = ruta_de(u)
        if not ruta:
            continue
        t = next((accesos[k] for k in claves_de(*ruta) if k in accesos), None)
        if t is None:
            continue
        conteo[t.pk] += 1
        if u.datos_sensibles:
            publicas[t.pk] += 1
        if u.origen_sensible == OrigenSensible.EXCEPCION:
            excepciones[t.pk] += 1
    filas = sorted(accesos.values(), key=lambda t: (t.orden or 9999, t.ruta))
    return [{"t": t, "partes": (t.partes + ["", ""])[:3], "unidades": conteo[t.pk], "version_publica": publicas[t.pk],
             "excepciones": excepciones[t.pk], "fundamento": FUNDAMENTO.get(t.acceso, ""),
             "clasificacion": ETIQUETA.get(t.acceso, t.acceso)} for t in filas]
