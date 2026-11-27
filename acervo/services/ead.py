"""Exportación EAD 2002 (RF-12; ficha F-02, «Exportar EAD», como en PARES).

Genera un documento EAD 2002 con su espacio de nombres para una descripción y, si
tiene descripciones dependientes, para todo su árbol (componentes `c` anidados).
No se valida contra el esquema porque el sistema no se conecta a internet; el
documento está bien formado y sigue la correspondencia ISAD(G) → EAD de la
Biblioteca del Congreso.

Para el público, una unidad con datos sensibles sale sin nombres de personas,
sin alcance y contenido y sin notas (requisitos v2, 4.6), y las descripciones
clasificadas o reservadas no se incluyen.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from collections import defaultdict

from django.conf import settings
from django.utils import timezone

from ..models import Configuracion, Nivel, NivelAcceso, PuntoAcceso, UnidadDescripcion
from .reglas_datos import parsear_lugares

NS = "urn:isbn:1-931666-22-9"
XSI = "http://www.w3.org/2001/XMLSchema-instance"
NIVEL_EAD = {
    Nivel.FONDO: ("fonds", ""), Nivel.SECCION: ("otherlevel", "sección"), Nivel.SUBSECCION: ("otherlevel", "subsección"),
    Nivel.SERIE: ("series", ""), Nivel.SUBSERIE: ("subseries", ""), Nivel.EXPEDIENTE: ("file", ""),
    Nivel.UNIDAD: ("item", ""),
}


def _sub(padre, etiqueta: str, texto: str | None = None, **atributos):
    e = ET.SubElement(padre, etiqueta, {k: str(v) for k, v in atributos.items() if v not in (None, "")})
    if texto:
        e.text = str(texto)
    return e


def _parrafos(padre, etiqueta: str, cabecera: str, texto: str):
    if not texto:
        return
    bloque = _sub(padre, etiqueta)
    _sub(bloque, "head", cabecera)
    for linea in [x.strip() for x in str(texto).split("\n") if x.strip()]:
        _sub(bloque, "p", linea)


def _repositorio() -> str:
    cfg = Configuracion.actual()
    return (cfg.codigo_repositorio or "CO170-AN-AHCV").split("-")[-1]


def _acceso(u: UnidadDescripcion) -> str:
    if u.datos_sensibles:
        return "Contiene datos sensibles: consulta en sala. Se describe sin los nombres de las personas (P29)."
    if u.nivel_acceso != NivelAcceso.PUBLICO:
        return f"{u.get_nivel_acceso_display()}. {u.fundamento_acceso}".strip()
    return u.condiciones_acceso or "Pública."


def _componente(padre, u: UnidadDescripcion, publico: bool, puntos: dict, cfg, contexto: str = ""):
    """Llena `padre` (archdesc o c) con los elementos ISAD(G) de la descripción."""
    oculto = publico and u.datos_sensibles
    nivel, otro = NIVEL_EAD.get(u.nivel, ("otherlevel", u.nivel))
    padre.set("level", nivel)
    if otro:
        padre.set("otherlevel", otro)
    padre.set("id", f"u{u.pk}")
    did = _sub(padre, "did")
    if u.codigo_referencia:
        _sub(did, "unitid", u.codigo_referencia, countrycode="CO", repositorycode=_repositorio())
    _sub(did, "unittitle", u.titulo)
    ini = u.fecha_inicial_iso or (str(u.anio_inicial) if u.anio_inicial else "")
    fin = u.fecha_final_iso or (str(u.anio_final) if u.anio_final else ini)
    if ini:
        _sub(did, "unitdate", u.fechas, normal=f"{ini}/{fin}" if fin and fin != ini else ini, era="ce",
             calendar="gregorian", type="inclusive")
    else:
        _sub(did, "unitdate", u.fecha_texto or "s. f.")
    fisica = _sub(did, "physdesc")
    _sub(fisica, "extent", u.soporte_volumen or u.volumen_soporte or "")
    if u.soporte:
        _sub(fisica, "genreform", u.soporte)
    if u.caja_id:
        ubicacion = f"{u.caja.signatura}, caja {u.caja.numero}"
        if u.legajo:
            ubicacion += f", legajo {u.legajo}"
        if u.carpeta:
            ubicacion += f", carpeta {u.carpeta}"
        _sub(did, "physloc", ubicacion)
    if u.productor:
        _sub(_sub(did, "origination", label="Productor"), "corpname", u.productor)
    _sub(_sub(did, "langmaterial"), "language", u.lengua_escritura or "Español", langcode="spa")
    if u.tipo_escritura:
        _sub(did, "materialspec", f"Escritura: {u.tipo_escritura}")
    if contexto:
        _sub(did, "note").append(_p(f"Situación en el cuadro de clasificación: {contexto}"))

    _parrafos(padre, "bioghist", "Historia institucional", u.historia_institucional)
    _parrafos(padre, "custodhist", "Historia archivística", u.historia_archivistica)
    _parrafos(padre, "acqinfo", "Forma de ingreso", u.forma_ingreso)
    if not oculto:
        _parrafos(padre, "scopecontent", "Alcance y contenido", u.alcance_contenido)
    _parrafos(padre, "appraisal", "Valoración", u.valoracion or (u.get_disposicion_final_display() if u.disposicion_final else ""))
    _parrafos(padre, "accruals", "Nuevos ingresos", u.nuevos_ingresos)
    _parrafos(padre, "arrangement", "Organización", u.organizacion)
    _parrafos(padre, "accessrestrict", "Condiciones de acceso", _acceso(u))
    _parrafos(padre, "userestrict", "Condiciones de reproducción", u.condiciones_reproduccion)
    fisico = "\n".join(x for x in (u.caracteristicas_fisicas, f"Estado de conservación: {u.get_conservacion_display()}"
                                   if u.conservacion else "") if x)
    _parrafos(padre, "phystech", "Características físicas", fisico)
    _parrafos(padre, "otherfindaid", "Instrumentos de descripción", u.instrumentos_descripcion)
    _parrafos(padre, "originalsloc", "Existencia y localización de originales", u.originales)
    _parrafos(padre, "altformavail", "Existencia y localización de copias", u.copias)
    _parrafos(padre, "relatedmaterial", "Unidades de descripción relacionadas", u.unidades_relacionadas)
    _parrafos(padre, "bibliography", "Nota de publicaciones", u.publicaciones)
    if not oculto:
        _parrafos(padre, "odd", "Notas", u.notas)
    proceso = []
    if u.nota_archivero and not oculto:
        proceso.append(u.nota_archivero)
    if u.descrito_por:
        proceso.append(f"Descrito por {u.descrito_por}" + (f", {u.descrito_en.isoformat()}" if u.descrito_en else ""))
    if u.reglas_normas:
        proceso.append(f"Reglas: {u.reglas_normas}")
    _parrafos(padre, "processinfo", "Control de la descripción", "\n".join(proceso))

    entradas = puntos.get(u.pk, [])
    if entradas:
        control = _sub(padre, "controlaccess")
        for tipo, nombre in entradas:
            if tipo == "persona" and not oculto:
                _sub(control, "persname", nombre, role="")
            elif tipo == "lugar":
                _sub(control, "geogname", nombre)
            elif tipo == "tema":
                _sub(control, "subject", nombre)
        if not len(control):
            padre.remove(control)


def _p(texto: str):
    e = ET.Element("p")
    e.text = texto
    return e


def _puntos(ids) -> dict:
    salida = defaultdict(list)
    for unidad, tipo, nombre in PuntoAcceso.objects.filter(unidad_id__in=ids).order_by("unidad_id", "orden").values_list(
            "unidad_id", "tipo", "nombre"):
        salida[unidad].append((tipo, nombre))
    return salida


def generar(raiz: UnidadDescripcion, publico: bool = True, con_hijos: bool = True) -> bytes:
    cfg = Configuracion.actual()
    # Árbol completo de descendientes visibles
    hijos, todos = defaultdict(list), [raiz]
    if con_hijos:
        frontera = [raiz.pk]
        while frontera:
            qs = UnidadDescripcion.objects.filter(padre_id__in=frontera).select_related(
                "caja__cuerpo__estante", "caja__subseccion").order_by("orden", "id")
            if publico:
                qs = qs.filter(nivel_acceso=NivelAcceso.PUBLICO)
            nuevos = list(qs)
            for n in nuevos:
                hijos[n.padre_id].append(n)
            todos += nuevos
            frontera = [n.pk for n in nuevos if n.nivel != Nivel.UNIDAD]
    puntos = defaultdict(list)
    ids = [u.pk for u in todos]
    for i in range(0, len(ids), 500):  # por bloques: SQLite limita los parámetros de una consulta
        for k, v in _puntos(ids[i:i + 500]).items():
            puntos[k] += v

    ead = ET.Element("ead", {"xmlns": NS, "xmlns:xsi": XSI, "xsi:schemaLocation": f"{NS} http://www.loc.gov/ead/ead.xsd",
                             "audience": "external"})
    cabecera = _sub(ead, "eadheader", langencoding="iso639-2b", countryencoding="iso3166-1", dateencoding="iso8601",
                    repositoryencoding="iso15511", scriptencoding="iso15924")
    _sub(cabecera, "eadid", raiz.codigo_referencia or f"u{raiz.pk}", countrycode="CO", mainagencycode=_repositorio())
    archivo = _sub(cabecera, "filedesc")
    _sub(_sub(archivo, "titlestmt"), "titleproper", raiz.titulo)
    pub = _sub(archivo, "publicationstmt")
    _sub(pub, "publisher", cfg.nombre_institucion)
    hoy = timezone.localdate().isoformat()
    _sub(pub, "date", hoy, normal=hoy)
    perfil = _sub(cabecera, "profiledesc")
    _sub(perfil, "creation", f"Generado por {settings.NOMBRE_PRODUCTO} {settings.VERSION} el {hoy}.")
    _sub(_sub(perfil, "langusage"), "language", "Español", langcode="spa")

    contexto = " › ".join([_repositorio()] + [a.titulo for a in raiz.ancestros()])
    archdesc = _sub(ead, "archdesc")
    _componente(archdesc, raiz, publico, puntos, cfg, contexto=contexto if raiz.padre_id else "")

    def anidar(padre_xml, nodo):
        if not hijos.get(nodo.pk):
            return
        dsc = _sub(padre_xml, "dsc") if padre_xml is archdesc else padre_xml
        for h in hijos[nodo.pk]:
            c = _sub(dsc, "c")
            _componente(c, h, publico, puntos, cfg)
            anidar(c, h)

    anidar(archdesc, raiz)
    ET.indent(ead, space=" ")
    return ET.tostring(ead, encoding="utf-8", xml_declaration=True)
