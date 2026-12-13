"""Lectura de los instructivos del equipo en Word (.docx): BANTER (INS.03) y TCA (INS.05).

Solo usa la biblioteca estándar (un .docx es un .zip con XML). Encuentra la tabla del
instrumento por sus encabezados, no por su posición, para que una versión nueva del
documento se pueda leer aunque cambie el texto que la rodea:

* BANTER: No · SERIE DOCUMENTAL · SUBSERIE DOCUMENTAL · UNIDAD DOCUMENTAL · DEFINICIÓN
* TCA:    No · SERIE DOCUMENTAL · SUBSERIE / UNIDAD DOCUMENTAL · CLASIFICACIÓN

Del encabezado de página toma el código («INS.05») y la versión del documento.
"""
from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

from .normalizar import normalizar

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


@dataclass
class Instructivo:
    tipo: str = ""            # «banter» o «tca»
    codigo: str = ""          # p. ej. «INS.05»
    version: str = ""
    titulo: str = ""
    filas: list[dict] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)


def _texto(nodo) -> str:
    partes = []
    for t in nodo.iter():
        if t.tag == W + "t":
            partes.append(t.text or "")
        elif t.tag == W + "tab":
            partes.append(" ")
        elif t.tag in (W + "br", W + "cr"):
            partes.append("\n")
    return re.sub(r"[ \t ]+", " ", "".join(partes)).strip()


def _tablas(raiz) -> list[list[list[str]]]:
    salida = []
    for tabla in raiz.iter(W + "tbl"):
        filas = []
        for fila in tabla.iter(W + "tr"):
            filas.append([_texto(c) for c in fila.iter(W + "tc")])
        salida.append(filas)
    return salida


def _columnas(encabezado: list[str]) -> dict[str, int]:
    """Campo → índice de columna, según el texto normalizado del encabezado."""
    cols = {}
    for i, h in enumerate(encabezado):
        n = normalizar(h)
        if n in ("no", "n", "numero", "item") or n.startswith("no "):
            cols.setdefault("no", i)
        elif "subserie" in n and "unidad" in n:
            cols.setdefault("subserie_o_unidad", i)
        elif "subserie" in n:
            cols.setdefault("subserie", i)
        elif n.startswith("serie"):
            cols.setdefault("serie", i)
        elif "unidad" in n:
            cols.setdefault("unidad", i)
        elif "definicion" in n:
            cols.setdefault("definicion", i)
        elif "clasificacion" in n or "acceso" in n:
            cols.setdefault("clasificacion", i)
    return cols


def _limpiar(valor: str) -> str:
    return re.sub(r"\s+", " ", valor or "").strip(" .")


def _datos_de_cabecera(encabezados: list) -> tuple[str, str, str]:
    """(código, versión, título) del encabezado de página del instructivo («Código: INS.05», «Versión: 1»)."""
    cabecera = " ".join(_texto(h) for h in encabezados)
    m = re.search(r"C[oó]digo:?\s*([A-Z]{2,5}\.?\s?\d{1,3})", cabecera, re.I)
    codigo = m.group(1).replace(" ", "").upper() if m else ""
    m = re.search(r"Versi[oó]n:?\s*([\w.]+)", cabecera, re.I)
    version = m.group(1) if m else ""
    m = re.match(r"(.*?)\s*C[oó]digo", cabecera, re.I)
    titulo = (m.group(1) if m else cabecera).strip()
    return codigo, version, titulo


def encabezado(fuente) -> tuple[str, str, str]:
    """(código, versión, título) de un .docx, por ruta o por archivo subido; ("", "", "") si no se puede leer."""
    try:
        if hasattr(fuente, "seek"):
            fuente.seek(0)
        with zipfile.ZipFile(fuente) as z:
            encabezados = [ET.fromstring(z.read(n)) for n in z.namelist() if re.fullmatch(r"word/header\d*\.xml", n)]
        return _datos_de_cabecera(encabezados)
    except (zipfile.BadZipFile, KeyError, ET.ParseError, OSError, ValueError):
        return "", "", ""
    finally:
        if hasattr(fuente, "seek"):
            fuente.seek(0)


def leer(ruta) -> Instructivo:
    """Lee un instructivo .docx del equipo. Lanza ValueError si no encuentra la tabla del BANTER o de la TCA."""
    ruta = Path(ruta)
    ins = Instructivo()
    try:
        with zipfile.ZipFile(ruta) as z:
            raiz = ET.fromstring(z.read("word/document.xml"))
            encabezados = [ET.fromstring(z.read(n)) for n in z.namelist()
                           if re.fullmatch(r"word/header\d*\.xml", n)]
    except (zipfile.BadZipFile, KeyError, ET.ParseError) as exc:
        raise ValueError(f"«{ruta.name}» no es un documento de Word (.docx) legible.") from exc

    ins.codigo, ins.version, ins.titulo = _datos_de_cabecera(encabezados)

    for tabla in _tablas(raiz):
        if len(tabla) < 2:
            continue
        cols = _columnas(tabla[0])
        if "serie" not in cols:
            continue
        if "definicion" in cols:
            ins.tipo = "banter"
        elif "clasificacion" in cols:
            ins.tipo = "tca"
        else:
            continue
        for celdas in tabla[1:]:
            def valor(campo):
                i = cols.get(campo)
                if i is None or i >= len(celdas):
                    return ""
                # Los nombres se limpian del punto final; la definición queda tal como la escribió el equipo.
                return re.sub(r"\s+", " ", celdas[i]).strip() if campo == "definicion" else _limpiar(celdas[i])

            serie = valor("serie")
            if not serie:
                continue
            fila = {"no": valor("no"), "serie": serie}
            if ins.tipo == "banter":
                fila.update({"subserie": valor("subserie"), "unidad": valor("unidad"),
                             "definicion": valor("definicion")})
            else:
                fila.update({"subserie_o_unidad": valor("subserie_o_unidad") or valor("subserie"),
                             "clasificacion": valor("clasificacion")})
            ins.filas.append(fila)
        break
    if not ins.tipo:
        raise ValueError(f"No se encontró en «{ruta.name}» la tabla del BANTER (con DEFINICIÓN) ni la de la TCA "
                         "(con CLASIFICACIÓN).")
    if not ins.filas:
        ins.avisos.append("La tabla no tiene filas con serie.")
    return ins


def acceso_de(texto: str) -> str:
    """«Pública», «Clasificada» o «Reservada» → valor de NivelAcceso."""
    n = normalizar(texto)
    if n.startswith("clasific"):
        return "clasificada"
    if n.startswith("reserv"):
        return "reservada"
    return "publico"
