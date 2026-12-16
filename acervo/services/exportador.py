"""Instrumentos y formatos de salida.

* FUID (Formato Único de Inventario Documental, AGN) en Excel.
* Cuadro de Clasificación Documental (CCD) en Excel.
* CSV compatible con la plantilla ISAD(G) de importación de ICA-AtoM 2.x.
* JSON completo (migración a PostgreSQL o a otro sistema).
* Catálogo HTML estático: un solo archivo que se abre en cualquier navegador,
  sin servidor ni internet (solo registros de acceso público).
"""
from __future__ import annotations

import csv
import io
import json
from datetime import date, datetime

from django.conf import settings
from django.template.loader import render_to_string
from django.db.models import Count
from django.utils import timezone

from ..models import Configuracion, Nivel, NivelAcceso, UnidadDescripcion

NIVELES_ATOM = {
    "fondo": "Fonds", "seccion": "Subfonds", "subseccion": "Subfonds", "serie": "Series",
    "subserie": "Subseries", "expediente": "File", "unidad": "Item",
}


def _qs_fondo(fondo: UnidadDescripcion | None):
    qs = UnidadDescripcion.objects.select_related("caja__cuerpo__estante__deposito", "caja__subseccion", "padre")
    if fondo is not None:
        from django.db.models import Q

        qs = qs.filter(Q(fondo=fondo) | Q(pk=fondo.pk))
    return qs


def _estilo_tabla(ws, fila_enc: int, n_cols: int, anchos: dict, filas_enc: tuple = ()):
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    borde = Border(*(Side(style="thin", color="999999"),) * 4)
    for fe in filas_enc or (fila_enc,):
        for col in range(1, n_cols + 1):
            c = ws.cell(row=fe, column=col)
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="1F3B57")
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            c.border = borde
    for fila in ws.iter_rows(min_row=fila_enc + 1, max_row=ws.max_row, max_col=n_cols):
        for c in fila:
            c.border = borde
            c.alignment = Alignment(vertical="top", wrap_text=True)
    for letra, ancho in anchos.items():
        ws.column_dimensions[letra].width = ancho
    ws.freeze_panes = ws.cell(row=fila_enc + 1, column=1)


def fuid_xlsx(fondo: UnidadDescripcion | None, objeto: str = "Inventario individual", usuario="",
              subseccion: UnidadDescripcion | None = None) -> bytes:
    """FUID (5.1). Con `subseccion`, la oficina productora es esa subsección y solo salen sus unidades."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font

    cfg = Configuracion.actual()
    if subseccion is not None and fondo is None:
        fondo = subseccion.fondo
    wb = Workbook()
    ws = wb.active
    ws.title = "FUID"
    ws.merge_cells("A1:N1")
    ws["A1"] = "FORMATO ÚNICO DE INVENTARIO DOCUMENTAL (FUID)"
    ws["A1"].font = Font(bold=True, size=13)
    ws["A1"].alignment = Alignment(horizontal="center")
    cab = [
        ("ENTIDAD REMITENTE", cfg.nombre_institucion),
        ("ENTIDAD PRODUCTORA", fondo.productor if fondo else "Municipio de El Carmen de Viboral"),
        ("UNIDAD ADMINISTRATIVA", cfg.subtitulo),
        ("OFICINA PRODUCTORA", (f"{subseccion.titulo} (subsección provisional)" if subseccion else
                                (fondo.titulo if fondo else "Todos los fondos"))),
        ("OBJETO", objeto),
        ("FECHA DE GENERACIÓN", timezone.localtime().strftime("%Y-%m-%d %H:%M")),
    ]
    for i, (k, v) in enumerate(cab, start=3):
        ws.cell(row=i, column=1, value=k).font = Font(bold=True)
        ws.merge_cells(start_row=i, start_column=2, end_row=i, end_column=8)
        ws.cell(row=i, column=2, value=v)
    enc = 10
    titulos = ["N.º DE ORDEN", "CÓDIGO", "NOMBRE DE LAS SERIES, SUBSERIES O ASUNTOS", "FECHAS EXTREMAS", "",
               "UNIDAD DE CONSERVACIÓN", "", "", "", "N.º DE FOLIOS", "SOPORTE", "FRECUENCIA DE CONSULTA",
               "UBICACIÓN TOPOGRÁFICA", "NOTAS"]
    sub = ["", "", "", "Inicial", "Final", "Caja", "Carpeta / legajo", "Tomo", "Otro", "", "", "", "", ""]
    for col, t in enumerate(titulos, start=1):
        ws.cell(row=enc, column=col, value=t)
    for col, t in enumerate(sub, start=1):
        if t:
            ws.cell(row=enc + 1, column=col, value=t)
    fila = enc + 2
    qs = _qs_fondo(fondo).filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE]).order_by(
        "caja__subseccion__orden", "caja__numero", "legajo", "consecutivo", "orden", "id")
    if subseccion is not None:
        from .busqueda import descendientes_agrupadores

        qs = qs.filter(padre_id__in=descendientes_agrupadores(subseccion.pk))
    for n, u in enumerate(qs.iterator(), start=1):
        ini, fin = _fechas_iso(u)
        notas = []
        if u.folios_texto:
            notas.append(u.folios_texto)
        if u.fecha_deducida:
            notas.append("Fecha deducida por el archivista")
        if u.datos_sensibles:
            notas.append("Contiene datos sensibles: consulta en sala")
        if u.alertas_calidad:
            notas.append("Con observaciones de calidad")
        valores = [
            n, u.codigo_referencia, u.titulo, ini, fin,
            (f"{u.caja.numero} {u.caja.sigla}".strip() if u.caja else ""),
            (f"carpeta {u.carpeta} / legajo {u.legajo}" if u.carpeta else u.legajo), "", "",
            u.folios or "", u.soporte or "Papel", "",
            (f"{u.caja.signatura}, posición {u.caja.posicion}" if u.caja else ""), "; ".join(notas),
        ]
        for col, v in enumerate(valores, start=1):
            ws.cell(row=fila, column=col, value=v)
        fila += 1
    _estilo_tabla(ws, enc + 1, 14, {"A": 8, "B": 30, "C": 60, "D": 12, "E": 12, "F": 7, "G": 10, "H": 7, "I": 7,
                                    "J": 9, "K": 10, "L": 12, "M": 40, "N": 30}, filas_enc=(enc, enc + 1))
    ws.merge_cells(start_row=enc, start_column=4, end_row=enc, end_column=5)
    ws.merge_cells(start_row=enc, start_column=6, end_row=enc, end_column=9)
    for col in (1, 2, 3, 10, 11, 12, 13, 14):
        ws.merge_cells(start_row=enc, start_column=col, end_row=enc + 1, end_column=col)
    fila += 1
    for etiqueta in ("Elaborado por:", "Entregado por:", "Recibido por:"):
        ws.cell(row=fila, column=2, value=etiqueta).font = Font(bold=True)
        ws.cell(row=fila + 1, column=2, value="Nombre:")
        ws.cell(row=fila + 2, column=2, value="Cargo:")
        ws.cell(row=fila + 3, column=2, value="Firma:")
        ws.cell(row=fila + 4, column=2, value="Lugar y fecha:")
        fila += 6
    salida = io.BytesIO()
    wb.save(salida)
    return salida.getvalue()


def _fechas_iso(u: UnidadDescripcion) -> tuple[str, str]:
    """Fechas inicial y final en AAAA-MM-DD o parciales (P16); deducidas entre corchetes (P17)."""
    ini = u.fecha_inicial_iso or (u.fecha_inicial.isoformat() if u.fecha_inicial else (str(u.anio_inicial) if u.anio_inicial else ""))
    fin = u.fecha_final_iso or (u.fecha_final.isoformat() if u.fecha_final else (str(u.anio_final) if u.anio_final else ini))
    if not ini:
        # Fecha ilegible: se muestra tal como está en la matriz, sin corregirla (P18).
        texto = u.fecha_texto or "s. f."
        return texto, texto
    fin = fin or ini
    if u.fecha_deducida:
        ini, fin = f"[{ini}]", f"[{fin}]"
    return ini, fin


def ccd_xlsx(fondo: UnidadDescripcion | None) -> bytes:
    """CCD por nombres, sin códigos (P06 a P08), con la subsección y su estado provisional."""
    from openpyxl import Workbook
    from openpyxl.styles import Font

    wb = Workbook()
    ws = wb.active
    ws.title = "CCD"
    cfg = Configuracion.actual()
    ws["A1"] = "CUADRO DE CLASIFICACIÓN DOCUMENTAL"
    ws["A1"].font = Font(bold=True, size=13)
    cab = [
        ("ENTIDAD", cfg.nombre_institucion),
        ("REPOSITORIO", f"Archivo Histórico de El Carmen de Viboral ({(cfg.codigo_repositorio or 'AHCV').split('-')[-1]})"),
        ("FONDO", f"Fondo {fondo.titulo}" if fondo else "Todos los fondos"),
        ("ESTRUCTURA", "Sección y subsecciones provisionales hasta la historia institucional (P02, P06). "
                       "Cuadro por nombres, sin codificación (P06 a P08)."),
        ("FECHA DE GENERACIÓN", timezone.localtime().strftime("%Y-%m-%d")),
    ]
    for i, (k, v) in enumerate(cab, start=2):
        ws.cell(row=i, column=1, value=k).font = Font(bold=True)
        ws.cell(row=i, column=2, value=v)
    enc = 8
    cabe = ["FONDO", "SECCIÓN", "SUBSECCIÓN", "SERIE", "SUBSERIE", "CÓDIGO (OPCIONAL)", "FECHAS EXTREMAS",
            "N.º UNIDADES", "ESTADO"]
    for i, c in enumerate(cabe, start=1):
        ws.cell(row=enc, column=i, value=c)
    fila = enc + 1
    fondos = [fondo] if fondo else list(UnidadDescripcion.objects.filter(nivel=Nivel.FONDO))
    agrupadores = [Nivel.SECCION, Nivel.SUBSECCION, Nivel.SERIE, Nivel.SUBSERIE]
    for f in fondos:
        nodos = list(UnidadDescripcion.objects.filter(fondo=f, nivel__in=agrupadores).order_by("orden", "titulo"))
        por_padre = {}
        for n in nodos:
            por_padre.setdefault(n.padre_id, []).append(n)
        conteo = dict(UnidadDescripcion.objects.filter(fondo=f, nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE])
                      .values("padre_id").annotate(n=Count("id")).values_list("padre_id", "n"))
        for valores in _filas_ccd(f, por_padre, conteo, agrupadores):
            for i, v in enumerate(valores, start=1):
                ws.cell(row=fila, column=i, value=v)
            fila += 1
    _estilo_tabla(ws, enc, len(cabe), {"A": 34, "B": 26, "C": 18, "D": 38, "E": 26, "F": 14, "G": 14, "H": 10, "I": 34})
    _firmas(ws, fila + 1, ("Elaboró:", "Revisó:", "Aprobó:"))
    salida = io.BytesIO()
    wb.save(salida)
    return salida.getvalue()


def _firmas(ws, fila: int, etiquetas: tuple) -> int:
    from openpyxl.styles import Font

    for etiqueta in etiquetas:
        ws.cell(row=fila, column=1, value=etiqueta).font = Font(bold=True)
        for i, dato in enumerate(("Nombre:", "Cargo:", "Firma:", "Fecha:"), start=1):
            ws.cell(row=fila + i, column=1, value=dato)
        fila += 6
    return fila


FUNDAMENTO_TCA = ("Todo es público salvo los casos con datos sensibles (P29). Ley 1712 de 2014, art. 18, lit. a "
                  "(intimidad); Ley 1581 de 2012, arts. 5 y 6 (datos sensibles; fines históricos con supresión de "
                  "identidad); Acuerdo AGN 001 de 2024.")


def tca_xlsx(fondo: UnidadDescripcion | None) -> bytes:
    """Tabla de Control de Acceso (5.7).

    Hoja «TCA»: la tabla del equipo (INS.05) con el conteo de unidades de cada fila, si está cargada. Hoja
    «Resumen por serie»: condición de acceso de cada serie del cuadro. Hoja «Unidades en versión pública»:
    las unidades marcadas, con el origen de la marca (TCA o archivista).
    """
    from openpyxl import Workbook
    from openpyxl.styles import Font

    from . import tca
    from .busqueda import mapa_subsecciones

    cfg = Configuracion.actual()
    wb = Workbook()
    filas_tca = tca.tabla(fondo)
    ws_tca = wb.active
    ws_tca.title = "TCA"
    if filas_tca:
        ref = tca.referencia()
        ws_tca["A1"] = "TABLA DE CONTROL DE ACCESO"
        ws_tca["A1"].font = Font(bold=True, size=13)
        cab = [("ENTIDAD", cfg.nombre_institucion), ("FONDO", f"Fondo {fondo.titulo}" if fondo else "Todos los fondos"),
               ("INSTRUMENTO", ref), ("CRITERIO", "Lo clasificado se publica en versión pública: descripción sin "
                                                 "nombres ni contenido detallado; consulta completa en sala."),
               ("FECHA DE GENERACIÓN", timezone.localtime().strftime("%Y-%m-%d"))]
        for i, (k, v) in enumerate(cab, start=2):
            ws_tca.cell(row=i, column=1, value=k).font = Font(bold=True)
            ws_tca.cell(row=i, column=2, value=v)
        enc = 8
        cabe = ["No", "SERIE DOCUMENTAL", "SUBSERIE / UNIDAD DOCUMENTAL", "CLASIFICACIÓN", "FUNDAMENTO",
                "N.º UNIDADES", "EN VERSIÓN PÚBLICA", "EXCEPCIONES DEL ARCHIVISTA"]
        for i, c in enumerate(cabe, start=1):
            ws_tca.cell(row=enc, column=i, value=c)
        fila = enc + 1
        for f in filas_tca:
            t = f["t"]
            serie, sub, unidad = f["partes"]
            nombre = " / ".join(x for x in (sub, unidad) if x and x != serie) or sub or serie
            valores = [t.orden or "", serie, nombre, f["clasificacion"], f["fundamento"], f["unidades"],
                       f["version_publica"], f["excepciones"]]
            for i, v in enumerate(valores, start=1):
                ws_tca.cell(row=fila, column=i, value=v)
            fila += 1
        _estilo_tabla(ws_tca, enc, len(cabe), {"A": 6, "B": 28, "C": 44, "D": 14, "E": 26, "F": 12, "G": 14, "H": 16})
        _firmas(ws_tca, fila + 1, ("Elaboró:", "Aprobó:"))
        ws = wb.create_sheet("Resumen por serie")
    else:
        ws = ws_tca
    ws["A1"] = "TABLA DE CONTROL DE ACCESO · RESUMEN POR SERIE" if filas_tca else "TABLA DE CONTROL DE ACCESO"
    ws["A1"].font = Font(bold=True, size=13)
    cab = [("ENTIDAD", cfg.nombre_institucion), ("FONDO", f"Fondo {fondo.titulo}" if fondo else "Todos los fondos"),
           ("CRITERIO", FUNDAMENTO_TCA), ("FECHA DE GENERACIÓN", timezone.localtime().strftime("%Y-%m-%d"))]
    for i, (k, v) in enumerate(cab, start=2):
        ws.cell(row=i, column=1, value=k).font = Font(bold=True)
        ws.cell(row=i, column=2, value=v)
    enc = 7
    cabe = ["SUBSECCIÓN", "SERIE", "N.º UNIDADES", "PÚBLICAS", "EN VERSIÓN PÚBLICA (CONSULTA EN SALA)",
            "CLASIFICADAS", "RESERVADAS", "CONDICIÓN DE ACCESO", "FUNDAMENTO"]
    for i, c in enumerate(cabe, start=1):
        ws.cell(row=enc, column=i, value=c)
    subs = mapa_subsecciones()
    qs = UnidadDescripcion.objects.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE]).select_related("padre")
    if fondo is not None:
        qs = qs.filter(fondo=fondo)
    filas = {}
    nodos = {pk: (titulo, nivel, padre) for pk, titulo, nivel, padre in UnidadDescripcion.objects.exclude(
        nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE]).values_list("pk", "titulo", "nivel", "padre_id")}

    def serie_de(padre_id):
        titulo, nivel, abuelo = nodos.get(padre_id, ("", "", None))
        if nivel == Nivel.SUBSERIE and abuelo in nodos:
            return f"{nodos[abuelo][0]} › {titulo}"
        return titulo

    for padre_id, acceso, sensible, origen in qs.values_list("padre_id", "nivel_acceso", "datos_sensibles",
                                                             "origen_sensible"):
        clave = (nodos.get(subs.get(padre_id), ("",))[0], serie_de(padre_id))
        f = filas.setdefault(clave, {"n": 0, "publico": 0, "sensible": 0, "tca": 0, "clasificada": 0, "reservada": 0})
        f["n"] += 1
        if acceso == NivelAcceso.CLASIFICADA:
            f["clasificada"] += 1
        elif acceso == NivelAcceso.RESERVADA:
            f["reservada"] += 1
        elif sensible:
            f["sensible"] += 1
            f["tca"] += origen == "tca"
        else:
            f["publico"] += 1
    fila = enc + 1
    for (sub, serie), f in sorted(filas.items()):
        if f["clasificada"] or f["reservada"]:
            condicion = "Pública con descripciones restringidas"
        elif f["tca"] and f["tca"] == f["n"]:
            condicion = "Clasificada en la TCA del equipo: versión pública, consulta completa en sala"
        elif f["sensible"]:
            condicion = (f"Pública; {f['sensible']} unidad(es) en versión pública: consulta en sala, sin nombres en "
                         "el catálogo")
        else:
            condicion = "Pública"
        fundamento = ("Ley 1712 de 2014, art. 18 (TCA del equipo)" if f["tca"] else
                      FUNDAMENTO_TCA if (f["sensible"] or f["clasificada"] or f["reservada"]) else "Ley 1712 de 2014, art. 2")
        valores = [sub, serie, f["n"], f["publico"], f["sensible"], f["clasificada"], f["reservada"], condicion,
                   fundamento]
        for i, v in enumerate(valores, start=1):
            ws.cell(row=fila, column=i, value=v)
        fila += 1
    _estilo_tabla(ws, enc, len(cabe), {"A": 18, "B": 40, "C": 10, "D": 10, "E": 16, "F": 12, "G": 12, "H": 46, "I": 60})
    if not filas_tca:
        _firmas(ws, fila + 1, ("Elaboró:", "Aprobó:"))

    hoja = wb.create_sheet("Unidades en versión pública")
    enc2 = ["CÓDIGO DE REFERENCIA", "TÍTULO", "FECHAS", "SERIE", "ORIGEN DE LA MARCA", "MOTIVO O FUNDAMENTO", "SIGNATURA"]
    for i, c in enumerate(enc2, start=1):
        hoja.cell(row=1, column=i, value=c)
    marcadas = qs.filter(datos_sensibles=True).select_related("caja__cuerpo__estante").order_by("codigo_referencia")
    for r, u in enumerate(marcadas, start=2):
        for i, v in enumerate([u.codigo_referencia, u.titulo, u.fechas, serie_de(u.padre_id),
                               u.get_origen_sensible_display() if u.origen_sensible else "Marcada por el archivista",
                               u.motivo_sensible, u.signatura], start=1):
            hoja.cell(row=r, column=i, value=v)
    _estilo_tabla(hoja, 1, len(enc2), {"A": 44, "B": 60, "C": 14, "D": 36, "E": 26, "F": 50, "G": 14})
    salida = io.BytesIO()
    wb.save(salida)
    return salida.getvalue()


ATOM_COLUMNAS = [
    "legacyId", "parentId", "identifier", "title", "levelOfDescription", "extentAndMedium", "repository",
    "archivalHistory", "acquisition", "scopeAndContent", "appraisal", "accruals", "arrangement",
    "accessConditions", "reproductionConditions", "language", "script", "physicalCharacteristics", "findingAids",
    "locationOfOriginals", "locationOfCopies", "relatedUnitsOfDescription", "publicationNote", "generalNote",
    "subjectAccessPoints", "placeAccessPoints", "nameAccessPoints", "archivistNote", "rules",
    "descriptionStatus", "levelOfDetail", "revisionHistory", "physicalObjectName", "physicalObjectLocation",
    "physicalObjectType", "eventDates", "eventTypes", "eventStartDates", "eventEndDates", "eventActors", "culture",
]


def _filas_ccd(fondo, por_padre: dict, conteo: dict, agrupadores: list):
    """Una fila por serie o subserie, con la ruta Fondo › Sección › Subsección › Serie."""

    def recorrer(nodo, ruta):
        ruta = {**ruta, nodo.nivel: nodo}
        hijos = por_padre.get(nodo.pk, [])
        if nodo.nivel in (Nivel.SERIE, Nivel.SUBSERIE) or not hijos:
            total = conteo.get(nodo.pk, 0) + sum(conteo.get(h.pk, 0) for h in hijos)
            estado = []
            if any(getattr(ruta.get(k), "provisional", False) for k in (Nivel.SECCION, Nivel.SUBSECCION)):
                estado.append("Estructura provisional")
            estado.append("Serie propuesta (validar)" if nodo.clasificacion_propuesta else "Validada")
            yield [fondo.titulo] + [ruta[k].titulo if k in ruta else "" for k in agrupadores] + [
                nodo.codigo_ccd, nodo.fecha_texto, total, "; ".join(estado)]
            if nodo.nivel == Nivel.SERIE:
                for h in hijos:
                    yield from recorrer(h, ruta)
            return
        for h in hijos:
            yield from recorrer(h, ruta)

    for raiz in por_padre.get(fondo.pk, []):
        yield from recorrer(raiz, {})


def _lista_atom(texto: str, separadores=(";", "/")) -> str:
    partes = [texto or ""]
    for s in separadores:
        partes = [x for p in partes for x in p.split(s)]
    return "|".join(p.strip() for p in partes if p.strip())


def atom_csv(fondo: UnidadDescripcion | None) -> bytes:
    cfg = Configuracion.actual()
    salida = io.StringIO()
    w = csv.DictWriter(salida, fieldnames=ATOM_COLUMNAS, extrasaction="ignore")
    w.writeheader()
    orden = {n: i for i, n in enumerate([x.value for x in Nivel])}
    filas = sorted(_qs_fondo(fondo), key=lambda u: (orden[u.nivel], u.orden, u.pk))
    for u in filas:
        sensible = u.datos_sensibles
        w.writerow({
            "legacyId": u.pk, "parentId": u.padre_id or "", "identifier": u.codigo_referencia or u.codigo_ccd,
            "title": u.titulo, "levelOfDescription": NIVELES_ATOM.get(u.nivel, "Item"),
            "extentAndMedium": u.volumen_soporte, "repository": cfg.nombre_institucion,
            "archivalHistory": u.historia_archivistica, "acquisition": u.forma_ingreso,
            "scopeAndContent": "" if sensible else u.alcance_contenido, "appraisal": u.valoracion,
            "accruals": u.nuevos_ingresos,
            "arrangement": u.organizacion,
            "accessConditions": ("Contiene datos sensibles: consulta en sala. " if sensible else "")
                                + (u.condiciones_acceso or u.get_nivel_acceso_display()),
            "reproductionConditions": u.condiciones_reproduccion, "language": "es", "script": "Latn",
            "physicalCharacteristics": u.caracteristicas_fisicas, "findingAids": u.instrumentos_descripcion,
            "locationOfOriginals": u.originales, "locationOfCopies": u.copias,
            "relatedUnitsOfDescription": u.unidades_relacionadas, "publicationNote": u.publicaciones,
            "generalNote": "" if sensible else u.notas,
            "subjectAccessPoints": _lista_atom(u.temas, ("\n", ",", ";")),
            "placeAccessPoints": _lista_atom(u.lugares, ("\n",)),
            "nameAccessPoints": "" if sensible else _lista_atom(u.nombres, ("\n",)),
            "archivistNote": "" if sensible else u.nota_archivero, "rules": u.reglas_normas,
            "descriptionStatus": "Draft" if u.clasificacion_propuesta else "Final", "levelOfDetail": "Partial",
            "revisionHistory": u.fechas_descripcion,
            "physicalObjectName": f"Caja {u.caja.numero} {u.caja.sigla}".strip() if u.caja else "",
            "physicalObjectLocation": u.caja.signatura if u.caja else "",
            "physicalObjectType": "Box" if u.caja else "",
            "eventDates": u.fecha_texto, "eventTypes": "Creation" if (u.anio_inicial or u.fecha_texto) else "",
            "eventStartDates": (u.fecha_inicial.isoformat() if u.fecha_inicial else (f"{u.anio_inicial}-01-01" if u.anio_inicial else "")),
            "eventEndDates": (u.fecha_final.isoformat() if u.fecha_final else (f"{u.anio_final}-12-31" if u.anio_final else "")),
            "eventActors": u.productor, "culture": "es",
        })
    return ("﻿" + salida.getvalue()).encode("utf-8")


COLUMNAS_CSV = ["Código de referencia", "Título", "Fechas", "Nivel", "Subsección", "Serie", "Soporte y volumen",
                "Folios", "Caja", "Signatura", "Legajo", "Disponibilidad", "Condiciones de acceso", "Personas",
                "Lugares", "Temas", "Alcance y contenido", "Enlace", "Institución"]


def csv_unidades(unidades, publico: bool = True) -> bytes:
    """CSV de una o varias descripciones (ficha F-02 y «mi lista» B-06).

    Para el público, una unidad con datos sensibles sale sin personas ni alcance y contenido (4.6).
    """
    salida = io.StringIO()
    w = csv.writer(salida)
    w.writerow(COLUMNAS_CSV)
    institucion = Configuracion.actual().nombre_institucion
    for u in unidades:
        oculto = publico and u.datos_sensibles
        sub = u.obtener_subseccion()
        acceso = ("Contiene datos sensibles: consulta en sala" if u.datos_sensibles
                  else ("Pública" if u.nivel_acceso == NivelAcceso.PUBLICO else u.get_nivel_acceso_display()))
        w.writerow([
            u.codigo_referencia, u.titulo, u.fechas, u.get_nivel_display(), sub.titulo if sub else "",
            u.padre.titulo if u.padre and u.padre.nivel in (Nivel.SERIE, Nivel.SUBSERIE) else "",
            u.soporte_volumen, u.folios_texto, (f"{u.caja.numero} {u.caja.sigla}".strip() if u.caja else ""),
            u.signatura, u.legajo, u.get_estado_display(), acceso,
            "" if oculto else u.nombres.replace("\n", "; "), u.lugares.replace("\n", "; "),
            u.temas.replace("\n", "; "), "" if oculto else u.alcance_contenido, u.get_absolute_url(), institucion,
        ])
    return ("﻿" + salida.getvalue()).encode("utf-8")


def _json_por_defecto(v):
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    return str(v)


def json_completo() -> bytes:
    from django.forms.models import model_to_dict

    from ..models import Caja, Cuerpo, Deposito, Estante, PuntoAcceso, Termino

    datos = {
        "formato": "sgd-acervo/1",
        "version_sistema": settings.VERSION,
        "institucion": Configuracion.actual().nombre_institucion,
        "generado": timezone.now().isoformat(),
        "depositos": [model_to_dict(x) for x in Deposito.objects.all()],
        "estantes": [model_to_dict(x) for x in Estante.objects.all()],
        "cuerpos": [model_to_dict(x) for x in Cuerpo.objects.all()],
        "cajas": [model_to_dict(x) for x in Caja.objects.all()],
        "terminos": [model_to_dict(x) for x in Termino.objects.all()],
        "puntos_acceso": [model_to_dict(x) for x in PuntoAcceso.objects.all()],
        "unidades": [
            {**model_to_dict(u, exclude=["texto_busqueda"]), "id": u.pk, "fondo": u.fondo_id}
            for u in UnidadDescripcion.objects.all().order_by("id")
        ],
    }
    return json.dumps(datos, ensure_ascii=False, indent=1, default=_json_por_defecto).encode("utf-8")


def catalogo_html() -> bytes:
    """Catálogo público autocontenido (abre con doble clic, sin servidor)."""
    cfg = Configuracion.actual()
    registros = []
    qs = (UnidadDescripcion.objects.filter(nivel_acceso=NivelAcceso.PUBLICO)
          .select_related("caja__cuerpo__estante__deposito", "caja__subseccion", "padre", "fondo")
          .order_by("fondo_id", "orden", "id"))
    for u in qs:
        # Datos sensibles (4.6): el catálogo público describe la unidad sin nombres ni contenido detallado.
        sensible = u.datos_sensibles
        registros.append({
            "c": u.codigo_referencia, "t": u.titulo, "f": u.fechas, "a": u.anio_inicial,
            "n": u.get_nivel_display(), "s": u.padre.titulo if u.padre else "",
            "fo": u.fondo.titulo if u.fondo else (u.titulo if u.nivel == "fondo" else ""),
            "r": "Contiene datos sensibles: consulta en sala." if sensible else u.alcance_contenido[:600],
            "l": u.lugares, "p": "" if sensible else u.nombres, "m": u.temas,
            "u": u.caja.ubicacion_texto if u.caja else "", "q": u.texto_publico,
        })
    html = render_to_string("acervo/catalogo_estatico.html", {
        "config": cfg, "datos_json": json.dumps(registros, ensure_ascii=False).replace("</", "<\\/"),
        "total": len(registros), "generado": timezone.localtime(),
    })
    return html.encode("utf-8")
