"""Código de referencia de la versión 2 (requisitos v2, 4.2; decisión 8.1).

    CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-001
    país-departamento-repositorio-fondo-subsección-caja-legajo-consecutivo

* La sigla de la subsección evita que «caja 1» de Misceláneo y «caja 1» de
  Judicial den el mismo código, y deja ver la jerarquía sin numerar el CCD.
* El consecutivo distingue las unidades de un mismo legajo. Se asigna una vez,
  ordenando por folio inicial y, si empatan, por la fila de la matriz; no se
  recalcula. Si el Juzgado numera sus documentos dentro de la caja («Doc.01»),
  ese número es el consecutivo y el legajo va «0000».
* El código cambia si la unidad cambia de caja o de legajo (P12): toma el
  siguiente consecutivo libre del destino y el código previo queda en
  «código anterior» y en la bitácora. El identificador interno nunca cambia.
* Si la caja cambia de número, sus documentos conservan legajo y consecutivo:
  solo cambia la parte «C0000», con el mismo rastro.
"""
from __future__ import annotations

import re

RE_DOCUMENTO = re.compile(r"\bdoc(?:umento)?\.?\s*(?:n[o.º°]*\s*)?0*(\d+)", re.I)
RE_ENTERO = re.compile(r"\d+")


def numero_legajo(valor) -> int:
    """Número de legajo para el código; 0 si no hay («0000»)."""
    if valor in (None, ""):
        return 0
    if isinstance(valor, (int, float)):
        return int(valor)
    m = RE_ENTERO.search(str(valor))
    return int(m.group()) if m else 0


def numero_documento(*valores) -> int | None:
    """Número de documento del Juzgado («Doc.01», «Documento 3»), si alguno lo trae."""
    for v in valores:
        if v in (None, ""):
            continue
        m = RE_DOCUMENTO.search(str(v))
        if m:
            return int(m.group(1))
    return None


def formar(repositorio: str, fondo: str, subseccion: str, caja: int | None, legajo: int, consecutivo: int) -> str:
    partes = [repositorio, fondo]
    if subseccion:
        partes.append(subseccion)
    partes += [f"C{(caja or 0):04d}", f"{legajo:04d}", f"{consecutivo:03d}"]
    return "-".join(p for p in partes if p)


def asignar_consecutivos(filas: list[dict], inicio: dict | None = None) -> None:
    """Asigna `consecutivo` a cada fila: dict con caja, legajo, folio, fila y documento opcional.

    `inicio` lleva el último consecutivo ya usado por (caja, legajo), para no
    repetir números al agregar unidades sin reemplazar.
    """
    grupos: dict[tuple, list[dict]] = {}
    for f in filas:
        if f.get("documento") is not None:
            f["consecutivo"] = f["documento"]
            continue
        grupos.setdefault((f["caja"] or 0, f["legajo"]), []).append(f)
    usados: dict[tuple, set] = {}
    for f in filas:
        if f.get("documento") is not None:
            usados.setdefault((f["caja"] or 0, f["legajo"]), set()).add(f["documento"])
    for clave, lista in grupos.items():
        lista.sort(key=lambda f: (f["folio"] if f["folio"] is not None else 10 ** 9, f["fila"]))
        n = (inicio or {}).get(clave, 0)
        ocupados = usados.get(clave, set())
        for f in lista:
            n += 1
            while n in ocupados:
                n += 1
            f["consecutivo"] = n


def bases(unidad) -> tuple[str, str, str]:
    """(repositorio, sigla del fondo, sigla de la subsección) de una unidad."""
    from ..models import Configuracion

    repositorio = Configuracion.actual().codigo_repositorio or "CO170-AN-AHCV"
    fondo = unidad.fondo.sigla if unidad.fondo_id and unidad.fondo else ""
    sub = unidad.obtener_subseccion()
    return repositorio, fondo, sub.sigla if sub else ""


def siguiente_consecutivo(subseccion, caja, legajo: int, excluir_pk=None) -> int:
    """Siguiente consecutivo libre en (subsección, caja, legajo); sin subsección, entre las que tampoco la tienen."""
    from ..models import UnidadDescripcion

    usados = 0
    qs = UnidadDescripcion.objects.filter(caja=caja, consecutivo__isnull=False).exclude(pk=excluir_pk)
    for u in qs.only("pk", "legajo", "consecutivo", "padre_id"):
        if numero_legajo(u.legajo) == legajo and _en_subseccion(u, subseccion):
            usados = max(usados, u.consecutivo)
    return usados + 1


def _en_subseccion(u, subseccion) -> bool:
    s = u.obtener_subseccion()
    if subseccion is None:
        return s is None
    return s is not None and s.pk == subseccion.pk


def recodificar(unidad, usuario="", motivo="cambio de caja o legajo") -> bool:
    """Asigna un código nuevo si la unidad cambió de caja o de legajo (P12). Devuelve si cambió."""
    from . import auditoria

    if not unidad.es_unidad:
        return False
    repo, fondo, sub_sigla = bases(unidad)
    sub = unidad.obtener_subseccion()
    legajo = numero_legajo(unidad.legajo)
    caja_num = unidad.caja.numero if unidad.caja_id else 0
    actual = unidad.codigo_referencia
    if actual and actual == formar(repo, fondo, sub_sigla, caja_num, legajo, unidad.consecutivo or 0):
        return False
    consecutivo = siguiente_consecutivo(sub, unidad.caja, legajo, excluir_pk=unidad.pk)
    nuevo = formar(repo, fondo, sub_sigla, caja_num, legajo, consecutivo)
    if nuevo == actual:
        return False
    unidad.codigo_anterior = actual or unidad.codigo_anterior
    unidad.consecutivo = consecutivo
    unidad.codigo_referencia = nuevo
    unidad.save(update_fields=["codigo_anterior", "consecutivo", "codigo_referencia", "modificado"])
    auditoria.registrar(
        "recodificacion", f"Código {actual or '—'} → {nuevo} ({motivo})", usuario=usuario, objeto=unidad,
        datos={"anterior": actual, "nuevo": nuevo, "motivo": motivo},
    )
    return True


def recodificar_caja(caja, usuario="", motivo="cambio del número de la caja (P12)") -> int:
    """Códigos de los documentos de una caja a la que se le cambió el número. Devuelve cuántos cambiaron.

    Cada documento conserva su legajo y su consecutivo: solo cambia la parte «C0000» del código. El
    código previo queda en «código anterior» y en la bitácora (P12). Si el código nuevo ya lo tiene
    otra unidad, el documento toma el siguiente consecutivo libre de su legajo, como al moverlo.
    """
    from ..models import Nivel, UnidadDescripcion
    from . import auditoria

    cambiados = 0
    unidades = sorted(caja.unidades.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE]),
                      key=lambda u: (numero_legajo(u.legajo), u.consecutivo or 0, u.pk))
    for u in unidades:
        if not u.consecutivo:
            cambiados += recodificar(u, usuario=usuario, motivo=motivo)
            continue
        repo, fondo, sub_sigla = bases(u)
        nuevo = formar(repo, fondo, sub_sigla, caja.numero, numero_legajo(u.legajo), u.consecutivo)
        actual = u.codigo_referencia
        if nuevo == actual:
            continue
        if UnidadDescripcion.objects.filter(codigo_referencia=nuevo).exclude(pk=u.pk).exists():
            cambiados += recodificar(u, usuario=usuario, motivo=motivo)
            continue
        u.codigo_anterior = actual or u.codigo_anterior
        u.codigo_referencia = nuevo
        u.save(update_fields=["codigo_anterior", "codigo_referencia", "modificado"])
        auditoria.registrar(
            "recodificacion", f"Código {actual or '—'} → {nuevo} ({motivo})", usuario=usuario, objeto=u,
            datos={"anterior": actual, "nuevo": nuevo, "motivo": motivo},
        )
        cambiados += 1
    return cambiados
