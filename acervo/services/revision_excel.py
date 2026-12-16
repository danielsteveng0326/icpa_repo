"""Revisión de filas antes de la escritura. No crea estructura ni cambia el catálogo."""
import re
from collections import Counter

from ..models import Caja, Nivel, UnidadDescripcion
from . import codigos
from .normalizar import normalizar

# Los códigos anteriores de seis segmentos pueden identificar un legajo completo.
REFERENCIA = re.compile(r"-C\d+-\d+-\d+$", re.I)


def _folio(inicial, cara, final, cara_final, alternativo):
    if inicial is None:
        return normalizar(alternativo)
    return (inicial, cara or "R", final or inicial, cara_final or cara or "R")


def revisar(filas, estructura, errores, reemplazar=False):
    subs = {s["clave"]: s for s in estructura["subsecciones"]}
    ubicaciones = {(c.subseccion.sigla, c.numero): c for c in Caja.objects.filter(
        subseccion__isnull=False).select_related("subseccion", "cuerpo__estante__deposito")}
    firmas, referencias, anteriores = set(), set(), set()
    existentes = UnidadDescripcion.objects.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE])
    if not reemplazar:
        for u in existentes.select_related("caja__subseccion", "padre__padre__padre").iterator():
            sub = u.caja.subseccion if u.caja_id and u.caja.subseccion_id else u.obtener_subseccion()
            ini = u.fecha_inicial_iso or normalizar(u.fecha_texto)
            titulo = normalizar(u.titulo)
            firmas.add((sub.sigla if sub else "", titulo, ini, u.fecha_final_iso or ini,
                        u.caja.numero if u.caja_id else 0, codigos.numero_legajo(u.legajo),
                        _folio(u.folio_inicial, u.folio_inicial_cara, u.folio_final, u.folio_final_cara, u.folios_rango)))
            referencias.add(normalizar(u.codigo_referencia))
            if u.codigo_anterior:
                anteriores.add((normalizar(u.codigo_anterior), titulo, ini))
                if REFERENCIA.search(u.codigo_anterior):
                    referencias.add(normalizar(u.codigo_anterior))

    def firma(p):
        fecha, fin, fol = p["fecha"], p["fin"], p["fol"]
        ini = fecha.iso_inicial or normalizar(fecha.texto)
        return (subs[p["clave"]]["sigla"], normalizar(p["titulo"]), ini,
                (fin.iso_inicial if fin else "") or fecha.iso_final or ini, (p["ub"] or {}).get("caja") or 0,
                codigos.numero_legajo(p["legajo_texto"] or p["legajo"]),
                _folio(fol.inicial, fol.cara_inicial, fol.final, fol.cara_final, fol.texto))

    def referencias_fila(p):
        codigo = p["codigo_bruto"]
        if codigo and (REFERENCIA.search(codigo) or not re.search(r"-C\d+-\d+$", codigo, re.I)):
            yield normalizar(codigo)
        if p["documento"] is not None:
            sigla, _, _, _, caja, *_ = firma(p)
            yield normalizar(codigos.formar(estructura["repositorio"]["codigo"], estructura["fondo"]["sigla"],
                                             sigla, caja, 0, p["documento"]))

    repetidas = Counter(firma(p) for p in filas)
    codigos_lote = Counter(k for p in filas for k in set(referencias_fila(p)))
    resultado = list(errores)
    for p in filas:
        huella = firma(p)
        sigla, titulo, ini, fin, caja, legajo, _ = huella
        codigo = normalizar(p["codigo_bruto"])
        claves = set(referencias_fila(p))
        ub = p["ub"] or {}
        c = ubicaciones.get((sigla, caja))
        avisos = [a["texto"] for a in p["alertas"]]
        estado, detalle = "Nueva", ""
        if reemplazar:
            estado = "Corte completo"
        elif not titulo or not caja or caja < 1 or len(p["titulo"]) > 500 or len(p["codigo_bruto"]) > 255:
            estado, detalle = "Error", "Revise el título, la longitud del código y el número de caja."
        elif p["fecha"].iso_inicial and fin and ini[:len(fin)] > fin[:len(ini)]:
            estado, detalle = "Error", "La fecha final es anterior a la inicial."
        elif any(a["tipo"] in {"fecha_ilegible", "ubicacion_invalida", "legajo"} for a in p["alertas"]):
            estado, detalle = "Error", "Corrija los datos señalados."
        elif (codigo and codigo in referencias) or claves & referencias or any(codigos_lote[k] > 1 for k in claves):
            estado, detalle = "Conflicto", "Código de referencia repetido en el archivo o en el catálogo."
        elif huella in firmas or (codigo and (codigo, titulo, ini) in anteriores):
            estado, detalle = "Posible duplicado", "Hay una unidad coincidente en el catálogo."
        elif repetidas[huella] > 1:
            estado, detalle = "Posible duplicado", "La descripción está repetida en el archivo."
        elif c and c.cuerpo_id and any(ub.get(k) and str(ub[k]) != str(v) for k, v in (
                ("estante", c.cuerpo.estante.numero), ("cuerpo", c.cuerpo.numero),
                ("entrepano", c.entrepano), ("posicion", c.posicion), ("deposito", c.cuerpo.estante.deposito.codigo))):
            estado, detalle = "Conflicto", "La ubicación no coincide con la caja registrada."
        resultado.append({"fila": p["fila"], "titulo": p["titulo"], "fecha": ini, "caja": caja, "legajo": legajo,
                          "subseccion": subs[p["clave"]]["titulo"], "estado": estado, "detalle": detalle,
                          "avisos": avisos, "codigo": p["codigo_bruto"]})
    return sorted(resultado, key=lambda f: f["fila"])
