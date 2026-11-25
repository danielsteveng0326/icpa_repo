"""Instrumentos y formatos de salida.

* FUID (Formato Único de Inventario Documental, AGN) en Excel.
* Cuadro de Clasificación Documental (CCD) en Excel.
* CSV compatible con la plantilla ISAD(G) de importación de ICA-AtoM 2.x.
* JSON completo (migración a CiviData / PostgreSQL).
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
from django.utils import timezone

from ..models import Configuracion, Nivel, NivelAcceso, UnidadDescripcion

NIVELES_ATOM = {
    "fondo": "Fonds", "seccion": "Subfonds", "subseccion": "Subfonds", "serie": "Series",
    "subserie": "Subseries", "expediente": "File", "unidad": "Item",
}


def _qs_fondo(fondo: UnidadDescripcion | None):
    qs = UnidadDescripcion.objects.select_related("caja__estante__deposito", "padre")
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


def fuid_xlsx(fondo: UnidadDescripcion | None, objeto: str = "Inventario individual", usuario="") -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font

    cfg = Configuracion.actual()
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
        ("OFICINA PRODUCTORA", fondo.titulo if fondo else "Todos los fondos"),
        ("OBJETO", objeto),
        ("FECHA DE GENERACIÓN", timezone.localtime().strftime("%d/%m/%Y %H:%M")),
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
    qs = _qs_fondo(fondo).filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE]).order_by("caja__numero", "orden", "id")
    for n, u in enumerate(qs.iterator(), start=1):
        ini = u.fecha_inicial.strftime("%d/%m/%Y") if u.fecha_inicial else (str(u.anio_inicial) if u.anio_inicial else "s. f.")
        fin = u.fecha_final.strftime("%d/%m/%Y") if u.fecha_final else (str(u.anio_final) if u.anio_final and u.anio_final != u.anio_inicial else ini)
        notas = []
        if u.folios_rango:
            notas.append(f"Folios {u.folios_rango}")
        if u.alertas_calidad:
            notas.append("Con observaciones de calidad")
        valores = [
            n, u.codigo_referencia, u.titulo, ini, fin, u.caja.numero if u.caja else "", u.legajo, "", "",
            u.folios or "", u.soporte or "Papel", "", u.caja.ubicacion_texto if u.caja else "", "; ".join(notas),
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


def ccd_xlsx(fondo: UnidadDescripcion | None) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font

    wb = Workbook()
    ws = wb.active
    ws.title = "CCD"
    ws["A1"] = "CUADRO DE CLASIFICACIÓN DOCUMENTAL"
    ws["A1"].font = Font(bold=True, size=13)
    ws["A2"] = (fondo.titulo if fondo else "Todos los fondos") + " · generado " + timezone.localtime().strftime("%d/%m/%Y")
    enc = 4
    cabe = ["FONDO", "CÓD. SECCIÓN", "SECCIÓN", "CÓD. SERIE", "SERIE", "CÓD. SUBSERIE", "SUBSERIE",
            "FECHAS EXTREMAS", "N.º UNIDADES", "ESTADO"]
    for i, c in enumerate(cabe, start=1):
        ws.cell(row=enc, column=i, value=c)
    fila = enc + 1
    fondos = [fondo] if fondo else list(UnidadDescripcion.objects.filter(nivel=Nivel.FONDO))
    for f in fondos:
        for sec in f.hijos.filter(nivel__in=[Nivel.SECCION, Nivel.SUBSECCION]).order_by("codigo_ccd"):
            for ser in sec.hijos.filter(nivel=Nivel.SERIE).order_by("codigo_ccd"):
                subs = list(ser.hijos.filter(nivel=Nivel.SUBSERIE).order_by("codigo_ccd")) or [None]
                for sub in subs:
                    base = sub or ser
                    n = base.hijos.count() if sub else ser.hijos.exclude(nivel=Nivel.SUBSERIE).count()
                    valores = [f.titulo, sec.codigo_ccd, sec.titulo, ser.codigo_ccd, ser.titulo,
                               sub.codigo_ccd if sub else "", sub.titulo if sub else "", base.fecha_texto, n,
                               "Propuesta (validar)" if base.clasificacion_propuesta else "Validada"]
                    for i, v in enumerate(valores, start=1):
                        ws.cell(row=fila, column=i, value=v)
                    fila += 1
    _estilo_tabla(ws, enc, len(cabe), {"A": 34, "B": 10, "C": 34, "D": 10, "E": 38, "F": 10, "G": 30, "H": 14, "I": 10, "J": 18})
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
        w.writerow({
            "legacyId": u.pk, "parentId": u.padre_id or "", "identifier": u.codigo_ccd or u.codigo_referencia,
            "title": u.titulo, "levelOfDescription": NIVELES_ATOM.get(u.nivel, "Item"),
            "extentAndMedium": u.volumen_soporte, "repository": cfg.nombre_institucion,
            "archivalHistory": u.historia_archivistica, "acquisition": u.forma_ingreso,
            "scopeAndContent": u.alcance_contenido, "appraisal": u.valoracion, "accruals": u.nuevos_ingresos,
            "arrangement": u.organizacion, "accessConditions": u.condiciones_acceso or u.get_nivel_acceso_display(),
            "reproductionConditions": u.condiciones_reproduccion, "language": "es", "script": "Latn",
            "physicalCharacteristics": u.caracteristicas_fisicas, "findingAids": u.instrumentos_descripcion,
            "locationOfOriginals": u.originales, "locationOfCopies": u.copias,
            "relatedUnitsOfDescription": u.unidades_relacionadas, "publicationNote": u.publicaciones,
            "generalNote": u.notas, "subjectAccessPoints": _lista_atom(u.temas, (",", ";")),
            "placeAccessPoints": _lista_atom(u.lugares), "nameAccessPoints": _lista_atom(u.nombres),
            "archivistNote": u.nota_archivero, "rules": u.reglas_normas,
            "descriptionStatus": "Draft" if u.clasificacion_propuesta else "Final", "levelOfDetail": "Partial",
            "revisionHistory": u.fechas_descripcion,
            "physicalObjectName": f"Caja {u.caja.numero}" if u.caja else "",
            "physicalObjectLocation": u.caja.ubicacion_texto if u.caja else "",
            "physicalObjectType": "Box" if u.caja else "",
            "eventDates": u.fecha_texto, "eventTypes": "Creation" if (u.anio_inicial or u.fecha_texto) else "",
            "eventStartDates": (u.fecha_inicial.isoformat() if u.fecha_inicial else (f"{u.anio_inicial}-01-01" if u.anio_inicial else "")),
            "eventEndDates": (u.fecha_final.isoformat() if u.fecha_final else (f"{u.anio_final}-12-31" if u.anio_final else "")),
            "eventActors": u.productor, "culture": "es",
        })
    return ("﻿" + salida.getvalue()).encode("utf-8")


def _json_por_defecto(v):
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    return str(v)


def json_completo() -> bytes:
    from django.forms.models import model_to_dict

    from ..models import Caja, Deposito, Estante, Termino

    datos = {
        "formato": "cividata-acervo/1",
        "version_sistema": settings.VERSION,
        "generado": timezone.now().isoformat(),
        "depositos": [model_to_dict(x) for x in Deposito.objects.all()],
        "estantes": [model_to_dict(x) for x in Estante.objects.all()],
        "cajas": [model_to_dict(x) for x in Caja.objects.all()],
        "terminos": [model_to_dict(x) for x in Termino.objects.all()],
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
          .select_related("caja__estante__deposito", "padre", "fondo").order_by("fondo_id", "orden", "id"))
    for u in qs:
        registros.append({
            "c": u.codigo_referencia, "t": u.titulo, "f": u.fechas, "a": u.anio_inicial,
            "n": u.get_nivel_display(), "s": u.padre.titulo if u.padre else "",
            "fo": u.fondo.titulo if u.fondo else (u.titulo if u.nivel == "fondo" else ""),
            "r": u.alcance_contenido[:600], "l": u.lugares, "p": u.nombres, "m": u.temas,
            "u": u.caja.ubicacion_texto if u.caja else "", "q": u.texto_busqueda,
        })
    html = render_to_string("acervo/catalogo_estatico.html", {
        "config": cfg, "datos_json": json.dumps(registros, ensure_ascii=False).replace("</", "<\\/"),
        "total": len(registros), "generado": timezone.localtime(),
    })
    return html.encode("utf-8")
