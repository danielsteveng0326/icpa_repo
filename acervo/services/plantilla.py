"""Plantilla única de carga (P33), versión 2.

Una fila por unidad documental, sin filas separadoras ni información en colores,
con listas desplegables para los campos controlados (P21) y columnas propias
para la ubicación (ES-CU-EN, decisión 8.2). Sirve para las matrices del Juzgado
(subsección Judicial) y de Tesorería (subsección Tesorería), y para lo que falte
describir. La hoja INSTRUCCIONES resume las reglas del equipo.
"""
from __future__ import annotations

import io

# (encabezado, ancho, indicación de la fila 10)
COLUMNAS = [
    ("CÓDIGO ANTERIOR", 30, "Código o ubicación que traía la matriz (opcional)"),
    ("TÍTULO", 50, "Lo decide el historiador (P25)"),
    ("FECHA INICIAL", 14, "AAAA-MM-DD, AAAA-MM, AAAA o s. f."),
    ("FECHA FINAL", 14, "Vacía = la misma inicial (P19)"),
    ("FECHA DEDUCIDA", 10, "S si la dedujo el archivista (P17)"),
    ("NIVEL DE DESCRIPCIÓN", 26, "Simple o compuesta (P09)"),
    ("SOPORTE", 14, "Lista (P21)"),
    ("VOLUMEN", 10, "N.º de folios"),
    ("FOLIO INICIAL", 10, "38 o 38V (R recto, V vuelto)"),
    ("FOLIO FINAL", 10, "45 o 45V (P20)"),
    ("LEGAJO", 9, "N.º (vacío = 0000)"),
    ("CARPETA", 9, "N.º de carpeta en la caja (opcional)"),
    ("N.º DE DOCUMENTO", 12, "Doc.01: va como consecutivo"),
    ("NOMBRE DEL PRODUCTOR", 34, "Forma autorizada (P22)"),
    ("ALCANCE Y CONTENIDO", 50, ""),
    ("PERSONAS", 40, "Apellidos, Nombres (Cargo/rol); una por línea o separadas por «/»"),
    ("LUGARES", 40, "Una ruta por línea: Municipio/ vereda/ paraje"),
    ("TEMAS", 34, "Tema y tipo documental juntos (P28); «Etiqueta/ Etiqueta»"),
    ("OBSERVACIONES", 34, "Incluye condiciones físicas (P24)"),
    ("NOTA DEL ARCHIVERO", 30, "Obligatoria si la fecha es deducida"),
    ("ESTADO DE CONSERVACIÓN", 14, "Bueno, Regular o Malo"),
    ("DATOS SENSIBLES", 10, "S si los tiene (4.6)"),
    ("MOTIVO DE LOS DATOS SENSIBLES", 30, "Obligatorio si marcó S"),
    ("DEPÓSITO", 9, "Ej.: 3"),
    ("ESTANTE", 9, "Ej.: 1 (signatura ES1)"),
    ("CUERPO", 9, "De izquierda a derecha"),
    ("ENTREPAÑO", 10, "De arriba hacia abajo, 1 a 5"),
    ("POSICIÓN", 9, "En el entrepaño, 1 a 4"),
    ("CAJA", 8, "N.º rotulado"),
]

SOPORTES = ["Papel", "Pergamino", "Fotografía", "Plano", "Microfilme", "VHS", "Digital", "Otro"]

INSTRUCCIONES = [
    ("Subsección", "Escriba en la celda C4 de la hoja UNIDAD DOCUMENTAL la subsección: MISCELÁNEO, JUDICIAL o "
                   "TESORERÍA. Cada unidad va a la subsección de la matriz de la que viene (decisión 8.7)."),
    ("Filas", "Una fila por unidad documental desde la fila 11. Sin filas separadoras ni colores: el sistema no lee "
              "los colores de las celdas. Borre la fila de ejemplo."),
    ("Código de referencia", "Lo asigna el sistema: CO170-AN-AHCV-ALCALDIA-<subsección>-C<caja>-<legajo>-<consecutivo> "
                             "(decisión 8.1). Si el Juzgado numera los documentos dentro de la caja (Doc.01), escríbalo "
                             "en N.º DE DOCUMENTO: ese número es el consecutivo y el legajo va 0000."),
    ("Fechas (P16 a P19)", "AAAA-MM-DD; si solo conoce el año o el mes, escriba esa parte (1916 o 1916-03). Sin fecha: "
                           "s. f. Si la fecha la dedujo el archivista, marque S en FECHA DEDUCIDA y explique en la nota "
                           "del archivero; el sistema la mostrará entre corchetes. Si no hay fecha final, deje la celda "
                           "vacía: el sistema pone la misma inicial y la marca como copiada."),
    ("Folios (P20)", "Número del folio inicial y del final, con R (recto) o V (vuelto). Sin letra se entiende recto."),
    ("Personas (P26)", "Con la forma Apellidos, Nombres (Cargo/rol), una por línea (Alt+Enter en la celda) o separadas "
                       "por «/», como en la matriz del equipo. Escriba el rol o cargo tal como aparece: el sistema no "
                       "lo estandariza."),
    ("Lugares (P27)", "Una ruta por línea, de lo general a lo particular, separada por /. Ejemplo: El Carmen de "
                      "Viboral/ La Chapa/ Santo Domingo/ Quebrada la Paloma/ Finca la Linda."),
    ("Temas (P28)", "El tema y el tipo documental van juntos; si son varios, uno por línea o separados por «/» "
                    "(Etiqueta/ Etiqueta/ Etiqueta)."),
    ("Observaciones (P24)", "Notas sobre la unidad, incluidas las condiciones físicas."),
    ("Datos sensibles (4.6)", "Marque S si la unidad trata delitos sexuales, menores de edad, salud u otros datos que "
                              "no deben publicarse con nombres, y escriba el motivo. La consulta completa será en sala."),
    ("Ubicación (decisión 8.2)", "Estante: el tramo completo, con el número de la signatura (la pared de la sala es el "
                                 "1). Cuerpo: cada módulo vertical. Entrepaño: cada repisa del cuerpo, de arriba hacia "
                                 "abajo. Posición: el lugar de la caja en el entrepaño, de izquierda a derecha. La "
                                 "signatura queda ES-CU-EN, por ejemplo ES1-CU3-EN1. Si la matriz trae la columna "
                                 "UBICACIÓN (ES1-CU1-EN1), el sistema la toma de ahí."),
    ("Carpeta", "Número de carpeta dentro de la caja, si la matriz lo registra. No reemplaza al legajo."),
]


def generar() -> bytes:
    from django.conf import settings
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ws = wb.active
    ws.title = "UNIDAD DOCUMENTAL"
    ws["C2"] = f"PLANTILLA ÚNICA DE CARGA · {settings.NOMBRE_PRODUCTO} (versión 2)"
    ws["C2"].font = Font(bold=True, size=13)
    ws["C4"] = "SUBSECCIÓN: "
    ws["C4"].font = Font(bold=True)
    ws["C5"] = "Escriba en la celda de arriba la subsección (MISCELÁNEO, JUDICIAL o TESORERÍA). Vea la hoja INSTRUCCIONES."
    ws["C6"] = "Una fila por unidad documental desde la fila 11. La fila 10 indica cómo llenar cada columna."
    cabecera = PatternFill("solid", fgColor="1F3B57")
    for i, (nombre, ancho, ayuda) in enumerate(COLUMNAS, start=2):
        c = ws.cell(row=9, column=i, value=nombre)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = cabecera
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        a = ws.cell(row=10, column=i, value=ayuda)
        a.font = Font(italic=True, size=9, color="555555")
        a.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[get_column_letter(i)].width = ancho
    ws.row_dimensions[9].height = 32
    ws.row_dimensions[10].height = 40
    ejemplo = {
        "TÍTULO": "Juicio ejecutivo de ejemplo (borre esta fila)", "FECHA INICIAL": "1932-03-15",
        "NIVEL DE DESCRIPCIÓN": "Unidad documental simple", "SOPORTE": "Papel", "VOLUMEN": 4, "FOLIO INICIAL": "1",
        "FOLIO FINAL": "4V", "LEGAJO": 1, "NOMBRE DEL PRODUCTOR": "Juzgado Municipal de El Carmen de Viboral",
        "PERSONAS": "Gómez Arango, Pedro (Demandante)\nRestrepo, Luis (Demandado)",
        "LUGARES": "El Carmen de Viboral/ La Madera", "TEMAS": "Deudas, juicio ejecutivo",
        "ESTADO DE CONSERVACIÓN": "Bueno", "DATOS SENSIBLES": "N", "DEPÓSITO": 3, "ESTANTE": 1, "CUERPO": 3,
        "ENTREPAÑO": 1, "POSICIÓN": 1, "CAJA": 1,
    }
    for i, (nombre, _, _) in enumerate(COLUMNAS, start=2):
        if nombre in ejemplo:
            ws.cell(row=11, column=i, value=ejemplo[nombre]).alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "D11"

    col = {nombre: get_column_letter(i) for i, (nombre, _, _) in enumerate(COLUMNAS, start=2)}
    for nombre, opciones in (
        ("SOPORTE", SOPORTES),
        ("NIVEL DE DESCRIPCIÓN", ["Unidad documental simple", "Unidad documental compuesta"]),
        ("ESTADO DE CONSERVACIÓN", ["Bueno", "Regular", "Malo"]),
        ("DATOS SENSIBLES", ["S", "N"]),
        ("FECHA DEDUCIDA", ["S", "N"]),
    ):
        dv = DataValidation(type="list", formula1='"' + ",".join(opciones) + '"', allow_blank=True)
        dv.error = "Elija un valor de la lista."
        dv.prompt = "Lista controlada"
        ws.add_data_validation(dv)
        dv.add(f"{col[nombre]}11:{col[nombre]}5000")

    ins = wb.create_sheet("INSTRUCCIONES")
    ins["A1"] = "Reglas de captura acordadas por el equipo (24 de noviembre de 2026)"
    ins["A1"].font = Font(bold=True, size=13)
    for r, (tema, texto) in enumerate(INSTRUCCIONES, start=3):
        ins.cell(row=r, column=1, value=tema).font = Font(bold=True)
        celda = ins.cell(row=r, column=2, value=texto)
        celda.alignment = Alignment(wrap_text=True, vertical="top")
    ins.column_dimensions["A"].width = 26
    ins.column_dimensions["B"].width = 110

    salida = io.BytesIO()
    wb.save(salida)
    return salida.getvalue()
