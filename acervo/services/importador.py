"""Importador de matrices de descripción en Excel (formato ISAD(G) del ICPA).

Lee las hojas FONDO / SERIE / UNIDAD DOCUMENTAL, limpia y normaliza:
  * fechas en cualquier formato (fecha Excel, texto, rangos, «sin fecha», errores);
  * ubicación física «CO 170 ANT, CHM, DEPÓSITO 3, ESTANTE 2, CARA A, ENTREPAÑO 1,
    CAJA 1, LEGAJO 15» → Depósito / Estante / Caja (crea el mapa físico);
  * productores (37 variantes de escritura → formas canónicas);
  * rango de folios y volumen;
y genera el código de referencia con el esquema que el propio equipo dejó en la
primera fila: CO170-AN-AHCV-<FONDO>-C<caja>-<consecutivo>.

Propone el Cuadro de Clasificación (sección por productor, serie por tipología)
según datos/reglas_clasificacion.json, marcando cada unidad como «clasificación
propuesta» para que el archivista la valide. Nunca corrige en silencio: cada
anomalía queda como alerta de calidad en el registro y en el informe.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median

from django.conf import settings
from django.db import transaction

from ..models import Caja, Deposito, Estante, LoteImportacion, Nivel, UnidadDescripcion
from . import plano as plano_srv
from . import auditoria
from .normalizar import limpiar_espacios, normalizar

RUTA_REGLAS = Path(settings.BASE_DIR) / "datos" / "reglas_clasificacion.json"
ANIO_MIN, ANIO_MAX = 1500, 1990

# Encabezado normalizado -> campo interno (tolera erratas de las matrices)
SINONIMOS = {
    "codigo de referencia": "codigo", "codigo": "codigo", "signatura": "codigo",
    "titulo": "titulo", "fecha": "fecha_inicial", "fecha inicial": "fecha_inicial",
    "fecha final": "fecha_final", "fechas extremas": "fecha_inicial",
    "nivel de descripcion": "nivel", "soporte": "soporte", "volumen": "volumen",
    "legajo": "legajo", "carpeta": "legajo", "folios": "folios", "no de folios": "folios",
    "nombre del productor": "productor", "productor": "productor", "forma de ingreso": "forma_ingreso",
    "alcalce y contenido": "alcance", "alcance y contenido": "alcance", "resumen": "alcance",
    "lugares": "lugares", "nombres cargos": "nombres", "nombres": "nombres", "temas": "temas",
    "caracteristcas fisicas y requisitos tecnicos": "fisicas",
    "caracteristicas fisicas y requisitos tecnicos": "fisicas", "estado de conservacion": "fisicas",
    "organizacion": "organizacion", "nota del archivista": "nota_archivero", "nota del archivero": "nota_archivero",
    "reglas y normas": "reglas", "fecha de descripcion": "fecha_descripcion", "notas": "notas",
    # Columnas explícitas de la plantilla de carga del sistema
    "deposito": "deposito", "estante": "estante", "cara": "cara", "entrepano": "entrepano", "caja": "caja",
    "seccion": "seccion", "serie": "serie", "subserie": "subserie", "nivel de acceso": "acceso",
}

RE_UBICACION = re.compile(
    r"DEP[OÓ]SITO\s*(?P<dep>\d+).*?ESTANTE\s*(?P<est>\d+)(?:.*?CARA\s*(?P<cara>[A-Z]))?"
    r".*?ENTREPA[ÑN]O\s*(?P<ent>\d+).*?CAJA\s*(?P<caja>\d+)(?:.*?LEGAJO\s*(?P<leg>\d+))?",
    re.I | re.S,
)
RE_CODIGO_CAJA = re.compile(r"-C(?P<caja>\d{1,4})-", re.I)
RE_ANIO = re.compile(r"(?<!\d)(\d{4})(?!\d)")
SIN_FECHA = {"sin fecha", "s f", "sf", "s.f", "s.f.", "s/f", "n d", "nd"}


# ---------------------------------------------------------------------------
# Utilidades de limpieza
# ---------------------------------------------------------------------------
@dataclass
class Fecha:
    texto: str = ""
    inicial: dt.date | None = None
    final: dt.date | None = None
    anio_inicial: int | None = None
    anio_final: int | None = None
    alerta: str = ""
    tipo_alerta: str = ""
    sin_fecha: bool = False


def _fecha_valida(d: int, m: int, a: int) -> dt.date | None:
    try:
        return dt.date(a, m, d)
    except ValueError:
        return None


def _anio_ok(a: int, rango) -> bool:
    return rango[0] <= a <= rango[1]


def parsear_fecha(valor, rango=(1800, 1980)) -> Fecha:
    """Interpreta una fecha de la matriz. `rango` = años plausibles para el fondo."""
    if valor in (None, ""):
        return Fecha(sin_fecha=True, alerta="Fecha vacía", tipo_alerta="fecha_vacia")
    if isinstance(valor, dt.datetime):
        valor = valor.date()
    if isinstance(valor, dt.date):
        f = Fecha(texto=valor.isoformat(), inicial=valor, anio_inicial=valor.year)
        if not _anio_ok(valor.year, rango):
            return Fecha(
                texto=valor.isoformat(),
                alerta=f"Año {valor.year} fuera del rango del fondo ({rango[0]}–{rango[1]})",
                tipo_alerta="fecha_fuera_de_rango",
            )
        return f
    if isinstance(valor, (int, float)):
        a = int(valor)
        if _anio_ok(a, rango):
            return Fecha(texto=str(a), anio_inicial=a)
        return Fecha(texto=str(valor), alerta=f"Valor de fecha no reconocido: {valor}", tipo_alerta="fecha_ilegible")

    texto = limpiar_espacios(str(valor))
    t = texto.lower().strip(" .")
    if normalizar(t) in SIN_FECHA or "sin fecha" in normalizar(t):
        return Fecha(texto="s. f.", sin_fecha=True)

    # ISO AAAA-MM-DD
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", t)
    if m:
        a, mes, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        fecha = _fecha_valida(d, mes, a)
        if fecha and _anio_ok(a, rango):
            return Fecha(texto=texto, inicial=fecha, anio_inicial=a)
        return Fecha(texto=texto, alerta=f"Fecha imposible o mal digitada: «{texto}»", tipo_alerta="fecha_ilegible")

    # DD/MM/AAAA (o MM/DD/AAAA si el mes no cuadra)
    m = re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", t)
    if m:
        d, mes, a = int(m.group(1)), int(m.group(2)), int(m.group(3))
        fecha = _fecha_valida(d, mes, a)
        if fecha and _anio_ok(a, rango):
            return Fecha(texto=texto, inicial=fecha, anio_inicial=a)
        invertida = _fecha_valida(mes, d, a)
        if invertida and _anio_ok(a, rango):
            return Fecha(
                texto=texto, inicial=invertida, anio_inicial=a,
                alerta=f"«{texto}» parece estar en formato mes/día; se leyó {invertida:%d/%m/%Y}",
                tipo_alerta="fecha_formato",
            )

    # Rango: dos fechas separadas por guion
    partes = re.split(r"\s+-\s*|\s*-\s+", t)
    if len(partes) == 2:
        f1, f2 = parsear_fecha(partes[0], rango), parsear_fecha(partes[1], rango)
        if f1.anio_inicial and f2.anio_inicial:
            return Fecha(
                texto=texto, inicial=f1.inicial, final=f2.inicial or f2.final,
                anio_inicial=f1.anio_inicial, anio_final=f2.anio_inicial,
            )

    # Último recurso: rescatar el año y avisar
    anios = [int(x) for x in RE_ANIO.findall(t) if _anio_ok(int(x), rango)]
    if anios:
        return Fecha(
            texto=texto, anio_inicial=min(anios), anio_final=max(anios),
            alerta=f"Fecha con formato no estándar «{texto}»; se conservó solo el año", tipo_alerta="fecha_formato",
        )
    return Fecha(texto=texto, alerta=f"Fecha ilegible o fuera de rango: «{texto}»", tipo_alerta="fecha_ilegible")


PALABRAS_TILDE = {
    "secretaria": "Secretaría", "alcaldia": "Alcaldía", "tesoreria": "Tesorería", "notaria": "Notaría",
    "educacion": "Educación", "planeacion": "Planeación", "republica": "República", "gobernacion": "Gobernación",
}
MINUSCULAS = {"de", "del", "la", "las", "los", "el", "y", "e"}
PREFIJOS_MUNICIPIO = ("municipio de el carmen de viboral", "municipio de el carmen", "municipio del carmen")


def canonizar_productor(valor) -> tuple[str, bool]:
    """Devuelve (forma canónica, incompleto?)."""
    base = normalizar(valor)
    if not base:
        return "", True
    resto = base
    for p in PREFIJOS_MUNICIPIO:
        if resto.startswith(p):
            resto = resto[len(p):].strip()
            break
    if not resto:
        return "Municipio de El Carmen de Viboral", True
    if "alcalde" in resto and "alcaldia" not in resto:
        resto = "alcaldia municipal"
    if "junta" in resto and "camino" in resto:
        resto = "junta municipal de caminos"
    palabras = []
    for i, w in enumerate(resto.split()):
        if w in PALABRAS_TILDE:
            palabras.append(PALABRAS_TILDE[w])
        elif w in MINUSCULAS and i > 0:
            palabras.append(w)
        else:
            palabras.append(w.capitalize())
    return f"Municipio de El Carmen de Viboral, {' '.join(palabras)}", False


def parsear_folios(rango, volumen) -> tuple[int | None, str, str]:
    """(número de folios, rango textual, alerta)."""
    texto = limpiar_espacios(rango)
    if isinstance(rango, float) and rango.is_integer():
        texto = str(int(rango))
    vol = int(volumen) if isinstance(volumen, (int, float)) and volumen else None
    m = re.fullmatch(r"(\d+)\s*[bB]?\s*[-–]\s*(\d+)\s*[bB]?", texto)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        n = b - a + 1 if b >= a else None
        alerta = ""
        if n is None:
            alerta = f"Rango de folios invertido «{texto}»"
        elif vol is not None and abs(n - vol) > 1:
            alerta = f"Volumen ({vol}) no coincide con el rango de folios {texto} ({n} folios)"
        return n or vol, texto, alerta
    if re.fullmatch(r"\d+\s*[bB]?", texto):
        return 1, texto, ""
    return vol, texto, ("" if texto else "Sin rango de folios")


def _a_texto_lista(valor, sep="; ") -> str:
    if valor in (None, ""):
        return ""
    partes = [limpiar_espacios(p) for p in re.split(r"[\n\r]+", str(valor))]
    return sep.join(p for p in partes if p)


def _entero(valor) -> int | None:
    try:
        return int(float(str(valor).strip()))
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Lectura de la matriz
# ---------------------------------------------------------------------------
def _encabezados(ws, max_fila=20) -> tuple[int, dict]:
    """Encuentra la fila de encabezados y devuelve (fila, {campo: columna})."""
    for fila in ws.iter_rows(min_row=1, max_row=max_fila):
        nombres = {normalizar(c.value): c.column for c in fila if c.value}
        if "titulo" in nombres and any(k.startswith("codigo") for k in nombres):
            cols = {}
            for nombre, col in nombres.items():
                campo = SINONIMOS.get(nombre)
                if campo and campo not in cols:
                    cols[campo] = col
            # La fecha está combinada en dos columnas: inicial / final en la fila siguiente
            sig = {normalizar(c.value): c.column for c in ws[fila[0].row + 1] if c.value}
            if "fecha inicial" in sig:
                cols["fecha_inicial"] = sig["fecha inicial"]
            if "fecha final" in sig:
                cols["fecha_final"] = sig["fecha final"]
            return fila[0].row, cols
    return 0, {}


def _titulo_hoja(ws) -> str:
    for fila in ws.iter_rows(min_row=1, max_row=6):
        for c in fila:
            if c.value and normalizar(c.value).startswith("fondo "):
                return limpiar_espacios(c.value)
    return ""


def _filas(ws, fila_enc: int, cols: dict):
    for fila in ws.iter_rows(min_row=fila_enc + 2):
        datos = {campo: fila[col - 1].value if col - 1 < len(fila) else None for campo, col in cols.items()}
        yield fila[0].row, datos


def detectar_fondo(wb, nombre_archivo: str, reglas: dict) -> tuple[str | None, list[str]]:
    avisos, votos = [], Counter()
    for ws in wb.worksheets:
        titulo = normalizar(_titulo_hoja(ws))
        for clave in reglas["fondos"]:
            if clave in titulo:
                votos[clave] += 3 if normalizar(ws.title).startswith("unidad") else 1
    nombre = normalizar(nombre_archivo)
    for clave in reglas["fondos"]:
        if clave in nombre:
            votos[clave] += 2
    if len(votos) > 1:
        avisos.append(
            "Los encabezados de las hojas nombran fondos distintos ("
            + ", ".join(f"{k}: {v}" for k, v in votos.items())
            + "). Se tomó el de mayor peso (hoja de unidades y nombre del archivo)."
        )
    return (votos.most_common(1)[0][0] if votos else None), avisos


def cargar_reglas() -> dict:
    return json.loads(RUTA_REGLAS.read_text(encoding="utf-8"))


def _clasificador(reglas: dict, clave_fondo: str | None = None):
    lista_secciones = reglas.get("secciones_por_fondo", {}).get(clave_fondo) or reglas["secciones"]
    secciones = [(s, [re.compile(p) for p in s["patrones"]]) for s in lista_secciones]
    series = [(s, [re.compile(p) for p in s["patrones"]]) for s in reglas["series"]]
    nombre_serie = {}
    for s in reglas["series"]:
        nombre_serie.setdefault(s["codigo"], s["nombre"])
    sec_defecto = lista_secciones[-1]
    ser_defecto = reglas["series"][-1]

    def clasificar(titulo: str, productor: str) -> tuple[dict, dict]:
        t = normalizar(titulo)
        p = normalizar(productor)
        for pref in PREFIJOS_MUNICIPIO:
            p = p.replace(pref, "")
        sec = next((s for s, pats in secciones if any(x.search(p.strip()) for x in pats)), sec_defecto)
        ser = next((s for s, pats in series if any(x.search(t) for x in pats)), ser_defecto)
        return sec, {"codigo": ser["codigo"], "nombre": nombre_serie[ser["codigo"]]}

    return clasificar


# ---------------------------------------------------------------------------
# Importación
# ---------------------------------------------------------------------------
@dataclass
class Informe:
    archivo: str = ""
    sha256: str = ""
    fondo: str = ""
    hojas: dict = field(default_factory=dict)
    registros: int = 0
    creados: int = 0
    hallazgos: list = field(default_factory=list)
    alertas_por_tipo: Counter = field(default_factory=Counter)
    estadisticas: dict = field(default_factory=dict)

    def hallazgo(self, nivel: str, titulo: str, detalle: str, cantidad: int | None = None):
        self.hallazgos.append({"nivel": nivel, "titulo": titulo, "detalle": detalle, "cantidad": cantidad})

    def como_dict(self) -> dict:
        return {
            "archivo": self.archivo, "sha256": self.sha256, "fondo": self.fondo, "hojas": self.hojas,
            "registros": self.registros, "creados": self.creados, "hallazgos": self.hallazgos,
            "alertas_por_tipo": dict(self.alertas_por_tipo), "estadisticas": self.estadisticas,
        }


def eliminar_contenido_fondo(fondo: UnidadDescripcion):
    """Borra las descripciones de un fondo (de las hojas hacia la raíz)."""
    for nivel in reversed([n.value for n in Nivel][1:]):
        UnidadDescripcion.objects.filter(fondo=fondo, nivel=nivel).delete()


def importar_matriz(ruta, nombre_archivo: str | None = None, usuario="", reemplazar: bool = True,
                    fondo_clave: str | None = None) -> Informe:
    import openpyxl

    ruta = Path(ruta)
    nombre_archivo = nombre_archivo or ruta.name
    contenido = ruta.read_bytes()
    inf = Informe(archivo=nombre_archivo, sha256=hashlib.sha256(contenido).hexdigest())
    reglas = cargar_reglas()

    wb = openpyxl.load_workbook(ruta, data_only=True)
    clave, avisos = detectar_fondo(wb, nombre_archivo, reglas)
    clave = fondo_clave or clave
    for a in avisos:
        inf.hallazgo("media", "Encabezados inconsistentes", a)
    if clave not in reglas["fondos"]:
        raise ValueError("No se pudo identificar el fondo (alcaldía, juzgado o tesorería). Indíquelo al importar.")
    datos_fondo = reglas["fondos"][clave]
    inf.fondo = datos_fondo["titulo"]
    clasificar = _clasificador(reglas, clave)

    hoja_unidades = next((ws for ws in wb.worksheets if normalizar(ws.title).startswith("unidad")), None)
    if hoja_unidades is None:
        hoja_unidades = max(wb.worksheets, key=lambda w: w.max_row)
    hoja_fondo = next((ws for ws in wb.worksheets if normalizar(ws.title) == "fondo"), None)

    for ws in wb.worksheets:
        fila_enc, cols = _encabezados(ws)
        utiles = sum(1 for _, d in _filas(ws, fila_enc, cols) if d.get("titulo")) if fila_enc else 0
        inf.hojas[ws.title] = {"encabezados_en_fila": fila_enc, "filas_con_titulo": utiles,
                               "titulo_hoja": _titulo_hoja(ws)}
        if normalizar(ws.title) == "serie" and utiles == 0:
            inf.hallazgo(
                "media", "Hoja SERIE sin descripciones",
                "La hoja de nivel serie no tiene series descritas. El sistema propone las series a partir de "
                "las tipologías documentales de las unidades (ver Cuadro de Clasificación propuesto).",
            )

    # --- Datos del fondo -------------------------------------------------------------
    fondo_info = {}
    if hoja_fondo is not None:
        fe, cols = _encabezados(hoja_fondo)
        for _, d in _filas(hoja_fondo, fe, cols):
            if d.get("titulo"):
                fondo_info = d
                break
    rango_fondo = (_entero(fondo_info.get("fecha_inicial")) or 1800, _entero(fondo_info.get("fecha_final")) or 1980)
    rango_plausible = (min(rango_fondo[0], 1800), max(rango_fondo[1], 1975))

    # --- Primera pasada: leer y limpiar filas ----------------------------------------
    fila_enc, cols = _encabezados(hoja_unidades)
    if not fila_enc:
        raise ValueError(f"No se encontraron encabezados ISAD(G) en la hoja «{hoja_unidades.title}».")
    filas = []
    for n_fila, d in _filas(hoja_unidades, fila_enc, cols):
        titulo = limpiar_espacios(d.get("titulo"))
        if not titulo:
            continue
        if normalizar(titulo).startswith("los nombres y cargos deben"):
            continue  # fila de instrucciones de la plantilla
        filas.append((n_fila, d, titulo))
    inf.registros = len(filas)

    ubic_por_caja: dict[int, dict] = {}
    parseadas = []
    for n_fila, d, titulo in filas:
        alertas = []
        codigo_bruto = limpiar_espacios(d.get("codigo"))
        ub = None
        m = RE_UBICACION.search(codigo_bruto)
        if m:
            ub = {k: (v.upper() if k == "cara" and v else (int(v) if v and v.isdigit() else v)) for k, v in m.groupdict().items()}
            ub["cara"] = ub.get("cara") or "A"
            ubic_por_caja.setdefault(ub["caja"], ub)
        elif d.get("caja"):
            ub = {"dep": _entero(d.get("deposito")) or 1, "est": _entero(d.get("estante")) or 1,
                  "cara": (str(d.get("cara") or "A")[:1]).upper(), "ent": _entero(d.get("entrepano")) or 1,
                  "caja": _entero(d.get("caja")), "leg": _entero(d.get("legajo"))}
        else:
            mc = RE_CODIGO_CAJA.search(codigo_bruto)
            if mc:
                ub = {"caja": int(mc.group("caja")), "_inferir": True}
                alertas.append({"tipo": "ubicacion_inferida", "texto": "La celda de código trae un código de referencia, no la ubicación; la ubicación se tomó de la caja indicada."})
            elif not codigo_bruto:
                ub = {"_vecina": True}
                alertas.append({"tipo": "ubicacion_vacia", "texto": "Sin ubicación física en la matriz; se infirió por las filas vecinas."})
        if codigo_bruto and "DEPOSITO" in codigo_bruto.upper() and "DEPÓSITO" not in codigo_bruto.upper():
            inf.alertas_por_tipo["grafia_deposito"] += 1

        legajo = _entero(d.get("legajo"))
        if ub and ub.get("leg") and legajo and ub["leg"] != legajo:
            alertas.append({"tipo": "legajo", "texto": f"Legajo {legajo} en la columna y {ub['leg']} en la ubicación."})

        fecha = parsear_fecha(d.get("fecha_inicial"), rango_plausible)
        fin = parsear_fecha(d.get("fecha_final"), rango_plausible) if d.get("fecha_final") else None
        if fecha.alerta:
            alertas.append({"tipo": fecha.tipo_alerta, "texto": fecha.alerta})
        folios, folios_rango, alerta_folios = parsear_folios(d.get("folios"), d.get("volumen"))
        if alerta_folios:
            alertas.append({"tipo": "folios", "texto": alerta_folios})
        vol = d.get("volumen")
        if isinstance(vol, (int, float)) and folios and int(vol) == folios - 1:
            inf.alertas_por_tipo["volumen_menos_uno"] += 1

        productor, incompleto = canonizar_productor(d.get("productor"))
        if incompleto:
            alertas.append({"tipo": "productor", "texto": "Productor incompleto: no indica la dependencia."})
        if re.search(r"(,|\b(sobre|de|por|del|la))\s*$", titulo, re.I):
            alertas.append({"tipo": "titulo_incompleto", "texto": "El título parece incompleto."})
        titulo = titulo.rstrip(" ,;")

        parseadas.append({
            "fila": n_fila, "d": d, "titulo": titulo, "ub": ub, "legajo": legajo, "fecha": fecha, "fin": fin,
            "folios": folios, "folios_rango": folios_rango, "productor": productor,
            "productor_original": limpiar_espacios(d.get("productor")), "alertas": alertas,
        })

    # Inferencias de ubicación y fechas por contexto
    for i, p in enumerate(parseadas):
        ub = p["ub"]
        if ub and ub.get("_inferir"):
            base = ubic_por_caja.get(ub["caja"])
            p["ub"] = {**base, "leg": None} if base else None
        elif ub and ub.get("_vecina"):
            prev = next((parseadas[j]["ub"] for j in range(i - 1, -1, -1) if parseadas[j]["ub"] and "dep" in parseadas[j]["ub"]), None)
            nxt = next((parseadas[j]["ub"] for j in range(i + 1, len(parseadas)) if parseadas[j]["ub"] and "dep" in parseadas[j]["ub"]), None)
            p["ub"] = prev if prev and nxt and prev["caja"] == nxt["caja"] else (prev or nxt)
    anios_validos = [p["fecha"].anio_inicial for p in parseadas]
    for i, p in enumerate(parseadas):
        if p["fecha"].tipo_alerta in ("fecha_ilegible", "fecha_fuera_de_rango"):
            vecinos = [a for a in anios_validos[max(0, i - 6): i + 7] if a]
            if vecinos:
                sug = int(median(vecinos))
                for a in p["alertas"]:
                    if a["tipo"] in ("fecha_ilegible", "fecha_fuera_de_rango"):
                        a["texto"] += f". Por contexto (filas vecinas) podría ser {sug}."
                        a["sugerencia_anio"] = sug

    # Duplicados probables
    firmas = Counter((normalizar(p["titulo"]), p["fecha"].texto, (p["ub"] or {}).get("caja"), p["folios_rango"]) for p in parseadas)
    for p in parseadas:
        if firmas[(normalizar(p["titulo"]), p["fecha"].texto, (p["ub"] or {}).get("caja"), p["folios_rango"])] > 1:
            p["alertas"].append({"tipo": "duplicado", "texto": "Posible registro duplicado (mismo título, fecha, caja y folios)."})

    # --- Segunda pasada: escribir en la base ----------------------------------------------
    with transaction.atomic():
        fondo = UnidadDescripcion.objects.filter(nivel=Nivel.FONDO, codigo_referencia__icontains=f"-{datos_fondo['sigla']}").first()
        repo = _codigo_repositorio()
        if fondo and reemplazar:
            eliminar_contenido_fondo(fondo)
        if fondo is None:
            fondo = UnidadDescripcion(nivel=Nivel.FONDO)
        fondo.titulo = datos_fondo["titulo"]
        fondo.codigo_referencia = limpiar_espacios(fondo_info.get("codigo")) or f"{repo}-{datos_fondo['sigla']}"
        fondo.fecha_texto = f"{rango_fondo[0]}–{rango_fondo[1]}"
        fondo.anio_inicial, fondo.anio_final = rango_fondo
        vol = limpiar_espacios(fondo_info.get("volumen"))
        fondo.volumen_soporte = re.sub(r"(\d)\s*([A-Za-z])", r"\1 \2", vol) if vol else ""
        fondo.soporte = limpiar_espacios(fondo_info.get("soporte")) or "Papel"
        fondo.productor = canonizar_productor(fondo_info.get("productor"))[0] or datos_fondo["productor"]
        fondo.forma_ingreso = limpiar_espacios(fondo_info.get("forma_ingreso"))
        fondo.organizacion = "Secciones por dependencia productora; series por tipología documental; orden cronológico dentro de cada serie."
        fondo.origen = f"{nombre_archivo} · hoja {hoja_fondo.title if hoja_fondo else '—'}"
        fondo.save()

        deposito_cache, estante_cache, caja_cache = {}, {}, {}
        max_ent = defaultdict(int)
        for p in parseadas:
            if p["ub"] and "est" in p["ub"]:
                max_ent[(p["ub"]["dep"], p["ub"]["est"], p["ub"]["cara"])] = max(
                    max_ent[(p["ub"]["dep"], p["ub"]["est"], p["ub"]["cara"])], p["ub"]["ent"])
        cajas_por_ent = Counter()
        for c, ub in ubic_por_caja.items():
            cajas_por_ent[(ub["dep"], ub["est"], ub["cara"], ub["ent"])] += 1

        def obtener_caja(ub) -> Caja | None:
            if not ub or "est" not in ub:
                return None
            kdep = str(ub["dep"])
            if kdep not in deposito_cache:
                deposito_cache[kdep], _ = Deposito.objects.get_or_create(
                    codigo=kdep, defaults={"nombre": f"Depósito {kdep}, Centro de Historia Municipal"})
            kest = (kdep, ub["est"], ub["cara"])
            if kest not in estante_cache:
                ancho = max([v for (d_, e_, c_, _), v in cajas_por_ent.items() if (str(d_), e_, c_) == kest] or [4])
                est, creado = Estante.objects.get_or_create(
                    deposito=deposito_cache[kdep], numero=ub["est"], cara=ub["cara"],
                    defaults={"entrepanos": max(max_ent[(ub["dep"], ub["est"], ub["cara"])], 1),
                              "cajas_por_entrepano": max(ancho, 4)},
                )
                if not creado and est.entrepanos < max_ent[(ub["dep"], ub["est"], ub["cara"])]:
                    est.entrepanos = max_ent[(ub["dep"], ub["est"], ub["cara"])]
                    est.save()
                estante_cache[kest] = est
            est = estante_cache[kest]
            kcaja = (est.pk, ub["caja"])
            if kcaja not in caja_cache:
                caja = Caja.objects.filter(estante=est, numero=ub["caja"]).first()
                if caja is None:
                    # Una caja que el plano del depósito ya movió a otro estante se reutiliza.
                    caja = Caja.objects.filter(estante__deposito=est.deposito, numero=ub["caja"], fondo=fondo,
                                               notas__contains=plano_srv.MARCA_NOTA).first()
                if caja is None:
                    posicion = (ub["caja"] - 1) % est.cajas_por_entrepano + 1
                    ocupado = Caja.objects.filter(estante=est, entrepano=ub["ent"], posicion=posicion).exists()
                    if ocupado:
                        libres = set(range(1, est.cajas_por_entrepano + 1)) - set(
                            Caja.objects.filter(estante=est, entrepano=ub["ent"]).values_list("posicion", flat=True))
                        posicion = min(libres) if libres else None
                    if posicion is None:
                        return None
                    caja = Caja.objects.create(estante=est, entrepano=ub["ent"], posicion=posicion,
                                               numero=ub["caja"], fondo=fondo)
                caja_cache[kcaja] = caja
            return caja_cache[kcaja]

        nodos: dict[tuple, UnidadDescripcion] = {}

        def nodo(nivel, codigo, titulo, padre, orden):
            k = (nivel, codigo)
            if k not in nodos:
                nodos[k] = UnidadDescripcion.objects.create(
                    padre=padre, nivel=nivel, codigo_ccd=codigo, titulo=titulo, orden=orden,
                    codigo_referencia=f"{fondo.codigo_referencia.split('-C')[0]}-{codigo}",
                    productor=fondo.productor, clasificacion_propuesta=True,
                    organizacion="Cronológica",
                )
            return nodos[k]

        consecutivo = Counter()
        por_serie, por_seccion, por_decada, por_caja = Counter(), Counter(), Counter(), Counter()
        productores_antes = Counter(p["productor_original"] for p in parseadas)
        grafias_crudas = len({str(p["d"].get("productor") or "") for p in parseadas})
        productores_despues = Counter(p["productor"] for p in parseadas)
        anios = []
        for orden, p in enumerate(parseadas, start=1):
            d = p["d"]
            sec, ser = clasificar(p["titulo"], p["productor"])
            seccion = nodo(Nivel.SECCION, sec["codigo"], sec["nombre"], fondo, int(sec["codigo"]))
            serie = nodo(Nivel.SERIE, f"{sec['codigo']}.{ser['codigo']}", ser["nombre"], seccion, int(ser["codigo"]))
            caja = obtener_caja(p["ub"])
            ncaja = caja.numero if caja else 0
            consecutivo[ncaja] += 1
            codigo_ref = (f"{fondo.codigo_referencia.split('-C')[0]}-C{ncaja:04d}-{consecutivo[ncaja]:04d}"
                          if caja else f"{fondo.codigo_referencia.split('-C')[0]}-SC-{consecutivo[0]:04d}")
            f, fin = p["fecha"], p["fin"]
            alertas = p["alertas"]
            for a in alertas:
                inf.alertas_por_tipo[a["tipo"]] += 1
            u = UnidadDescripcion(
                padre=serie, nivel=Nivel.UNIDAD, orden=orden, codigo_ccd=serie.codigo_ccd,
                codigo_referencia=codigo_ref, titulo=p["titulo"][:500],
                fecha_texto=f.texto[:120], fecha_inicial=f.inicial,
                fecha_final=(fin.inicial if fin and fin.inicial else f.final),
                anio_inicial=f.anio_inicial, anio_final=(fin.anio_inicial if fin and fin.anio_inicial else f.anio_final),
                volumen_soporte=(f"{p['folios']} folio(s)" if p["folios"] else "") + (", papel" if p["folios"] else "Papel"),
                soporte=limpiar_espacios(d.get("soporte")) if limpiar_espacios(d.get("soporte")) not in ("", "2") else "Papel",
                folios=p["folios"], folios_rango=p["folios_rango"][:60],
                productor=p["productor"], forma_ingreso=limpiar_espacios(d.get("forma_ingreso")),
                alcance_contenido=limpiar_espacios(d.get("alcance")), lugares=_a_texto_lista(d.get("lugares")),
                nombres=_a_texto_lista(d.get("nombres"), " / "), temas=limpiar_espacios(d.get("temas")),
                caracteristicas_fisicas=limpiar_espacios(d.get("fisicas")),
                organizacion=limpiar_espacios(d.get("organizacion")),
                nota_archivero=limpiar_espacios(d.get("nota_archivero")),
                fechas_descripcion=limpiar_espacios(d.get("fecha_descripcion")),
                caja=caja, legajo=str(p["legajo"] or (p["ub"] or {}).get("leg") or ""),
                clasificacion_propuesta=True, alertas_calidad=alertas,
                origen=f"{nombre_archivo} · {hoja_unidades.title} · fila {p['fila']}",
            )
            if not u.anio_final and u.anio_inicial:
                u.anio_final = u.anio_inicial
            u.save()
            inf.creados += 1
            por_serie[ser["nombre"]] += 1
            por_seccion[sec["nombre"]] += 1
            if u.anio_inicial:
                por_decada[f"{u.anio_inicial // 10 * 10}s"] += 1
                anios.append(u.anio_inicial)
            if caja:
                por_caja[caja.numero] += 1

        # Fechas extremas reales de los niveles agrupadores
        for n in nodos.values():
            hijos = UnidadDescripcion.objects.filter(padre=n) if n.nivel == Nivel.SERIE else UnidadDescripcion.objects.filter(padre__padre=n)
            ext = [a for a in hijos.values_list("anio_inicial", flat=True) if a]
            fin_ext = [a for a in hijos.values_list("anio_final", flat=True) if a]
            if ext:
                n.anio_inicial, n.anio_final = min(ext), max(fin_ext or ext)
                n.fecha_texto = f"{n.anio_inicial}–{n.anio_final}"
            total = hijos.count()
            n.volumen_soporte = f"{total} unidades documentales"
            n.save()

    # --- Informe ------------------------------------------------------------------------
    cajas_vistas = sorted(por_caja)
    faltantes = [c for c in range(1, (max(cajas_vistas) if cajas_vistas else 0) + 1) if c not in por_caja]
    inf.estadisticas = {
        "por_serie": dict(por_serie.most_common()),
        "por_seccion": dict(por_seccion.most_common()),
        "por_decada": dict(sorted(por_decada.items())),
        "por_caja": {str(k): por_caja[k] for k in cajas_vistas},
        "anio_min": min(anios) if anios else None,
        "anio_max": max(anios) if anios else None,
        "rango_declarado_fondo": list(rango_fondo),
        "cajas_sin_descripcion": faltantes,
        "productores_variantes_antes": len(productores_antes),
        "productores_grafias_crudas": grafias_crudas,
        "productores_variantes_despues": len(productores_despues),
        "productores": dict(productores_despues.most_common()),
    }
    declarado = bool(_entero(fondo_info.get("fecha_inicial")))
    _hallazgos_finales(inf, anios, rango_fondo, faltantes, productores_antes, productores_despues, declarado)

    # Plano del depósito (fotografía de la sala): geometría real de los estantes.
    res_plano = plano_srv.aplicar(usuario=usuario)
    inf.estadisticas["plano_deposito"] = res_plano
    if res_plano["reubicadas"]:
        cajas = ", ".join(str(r["caja"]) for r in res_plano["reubicadas"])
        inf.hallazgo(
            "media", "Ubicación ajustada al plano del depósito",
            "La fotografía de la sala muestra estantes de cinco entrepaños, pero la matriz ubica cajas en entrepaños "
            f"que no existen en ese estante. Las cajas {cajas} siguen en el estante siguiente, en orden de lectura, "
            "y conservan en sus notas la ubicación original de la matriz. Verifíquelas en sitio.",
            len(res_plano["reubicadas"]),
        )
    lote = LoteImportacion.objects.create(archivo=nombre_archivo, sha256=inf.sha256, registros=inf.creados, informe=inf.como_dict())
    auditoria.registrar(
        "importacion", f"Importación de {inf.creados} unidades desde «{nombre_archivo}» ({inf.fondo})",
        usuario=usuario, objeto=lote, datos={"sha256": inf.sha256, "alertas": dict(inf.alertas_por_tipo)},
    )
    return inf


def _codigo_repositorio() -> str:
    from ..models import Configuracion

    return Configuracion.actual().codigo_repositorio or "CO170-AN-AHCV"


def _hallazgos_finales(inf: Informe, anios, rango_fondo, faltantes, antes: Counter, despues: Counter,
                       declarado: bool = True):
    a = inf.alertas_por_tipo
    if declarado and anios and min(anios) > rango_fondo[0] + 10:
        inf.hallazgo(
            "alta", "Fechas extremas del fondo sin respaldo en las unidades",
            f"El fondo declara {rango_fondo[0]}–{rango_fondo[1]}, pero las unidades descritas inician en {min(anios)}. "
            "Revise si los documentos más antiguos están en cajas aún no descritas o si la fecha del fondo debe ajustarse.",
        )
    if declarado and anios and max(anios) > rango_fondo[1]:
        posteriores = sum(1 for x in anios if x > rango_fondo[1])
        inf.hallazgo(
            "media", "Unidades posteriores a la fecha final del fondo",
            f"{posteriores} unidades tienen fechas entre {rango_fondo[1] + 1} y {max(anios)}, después del cierre "
            f"declarado ({rango_fondo[1]}). Conviene ajustar las fechas extremas del fondo o revisar esas unidades.",
            posteriores,
        )
    if faltantes:
        inf.hallazgo("media", "Cajas sin unidades descritas",
                     f"No hay unidades en las cajas {', '.join(map(str, faltantes))} dentro de la numeración del fondo.",
                     len(faltantes))
    if a["fecha_ilegible"] + a["fecha_fuera_de_rango"]:
        inf.hallazgo("alta", "Fechas imposibles o mal digitadas",
                     "Fechas como 0196-01-22 o 1592-01-28 no pueden ser del fondo. No se corrigieron: cada registro "
                     "trae una sugerencia por contexto para validar contra el documento.",
                     a["fecha_ilegible"] + a["fecha_fuera_de_rango"])
    if a["fecha_formato"]:
        inf.hallazgo("media", "Fechas digitadas como texto con formatos mixtos",
                     "Se interpretaron (día/mes/año, mes/día, rangos, solo año) y se conserva el texto original.",
                     a["fecha_formato"])
    if a["volumen_menos_uno"]:
        inf.hallazgo("media", "Volumen calculado como diferencia de folios",
                     "En muchos registros el volumen es «folio final − folio inicial» (le falta 1). El sistema calcula "
                     "el número de folios a partir del rango.", a["volumen_menos_uno"])
    if a["folios"]:
        inf.hallazgo("baja", "Folios inconsistentes", "Rango de folios vacío, invertido o que no coincide con el volumen.", a["folios"])
    if len(antes) > len(despues):
        inf.hallazgo("media", "Productores escritos de muchas formas",
                     f"{inf.estadisticas.get('productores_grafias_crudas', len(antes))} grafías distintas del productor "
                     f"({len(antes)} sin contar espacios sobrantes) se normalizaron a {len(despues)} formas canónicas.")
    if a["grafia_deposito"]:
        inf.hallazgo("baja", "Grafía de la ubicación", "«DEPOSITO» sin tilde y «DEPÓSITO» conviven; se unificó.", a["grafia_deposito"])
    for tipo, titulo, nivel in (
        ("ubicacion_inferida", "Ubicación inferida desde el código", "baja"),
        ("ubicacion_vacia", "Registros sin ubicación física", "media"),
        ("legajo", "Legajo distinto entre columna y ubicación", "media"),
        ("titulo_incompleto", "Títulos incompletos", "media"),
        ("productor", "Productor incompleto", "baja"),
        ("duplicado", "Posibles duplicados", "media"),
        ("fecha_vacia", "Registros sin fecha", "baja"),
    ):
        if a[tipo]:
            inf.hallazgo(nivel, titulo, "Ver panel de Calidad de datos para el detalle por registro.", a[tipo])
    inf.hallazgo("baja", "Campos ISAD(G) vacíos en toda la matriz",
                 "Características físicas (3.4.4), Reglas o normas (3.7.2) y Fecha de la descripción (3.7.3) no "
                 "están diligenciados. El sistema registra ISAD(G)/NTC 4095 como norma por defecto.")
    inf.hallazgo("info", "Clasificación propuesta automáticamente",
                 "Secciones asignadas por productor y series por tipología documental (datos/reglas_clasificacion.json). "
                 "Todas quedan marcadas como «propuesta» hasta su validación por el archivista.")
