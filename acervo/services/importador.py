"""Importador de matrices de descripción en Excel (versión 2).

Lee las matrices del proyecto (hojas FONDO / SERIE / UNIDAD DOCUMENTAL) y la
plantilla única de carga (P33), y produce la estructura que decidió el equipo
(requisitos v2, sección 4):

  * Jerarquía (4.1): Fondo Alcaldía › Despacho del Alcalde › subsección de la
    matriz de origen (decisión 8.7) › serie propuesta por tipología, sin código
    (P06 a P08). Sección y subsecciones quedan como provisionales (P02, P06).
  * Código de referencia (4.2, decisión 8.1):
    CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-001, con el código anterior guardado.
  * Ubicación (4.3, decisión 8.2): cada caja guarda la ubicación de la matriz y
    el plano del depósito la convierte en ES-CU-EN.
  * Datos (4.4 y 4.5): fechas AAAA-MM-DD y parciales, fecha final copiada (P19),
    folios R/V (P20), personas por línea (P26), lugares como rutas (P27).
  * Datos repetidos en todas las filas se registran una vez (P23).

Nunca corrige en silencio: todo valor normalizado guarda el original en
`valores_originales`, el origen (archivo, hoja y fila) y, si hace falta, una
alerta de calidad para que el equipo la revise.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import warnings
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from ..models import Caja, Estante, LoteImportacion, Nivel, UnidadDescripcion
from . import auditoria, ccd, codigos, sensibles
from . import tca as tca_srv
from . import plano as plano_srv
from .normalizar import limpiar_espacios, normalizar
from .reglas_datos import (Fecha, parsear_fecha, parsear_lugares, parsear_personas, lugares_texto,  # noqa: F401
                           personas_texto)
from .reglas_datos import parsear_folios as folios_v2

RUTA_REGLAS = Path(settings.BASE_DIR) / "datos" / "reglas_clasificacion.json"
RUTA_ESTRUCTURA = Path(settings.BASE_DIR) / "datos" / "estructura.json"

# Encabezado normalizado -> campo interno (tolera erratas de las matrices)
SINONIMOS = {
    "codigo de referencia": "codigo", "codigo": "codigo", "signatura": "codigo", "codigo anterior": "codigo",
    "titulo": "titulo", "fecha": "fecha_inicial", "fecha inicial": "fecha_inicial",
    "fecha final": "fecha_final", "fechas extremas": "fecha_inicial", "fecha deducida": "fecha_deducida",
    "nivel de descripcion": "nivel", "soporte": "soporte", "volumen": "volumen",
    "legajo": "legajo", "carpeta": "carpeta", "folios": "folios", "no de folios": "folios",
    "folio inicial": "folio_inicial", "folio final": "folio_final",
    "no de documento": "documento", "n de documento": "documento", "documento": "documento",
    "nombre del productor": "productor", "productor": "productor", "forma de ingreso": "forma_ingreso",
    "alcalce y contenido": "alcance", "alcance y contenido": "alcance", "resumen": "alcance",
    "lugares": "lugares", "nombres cargos": "nombres", "nombres": "nombres", "personas": "nombres",
    "temas": "temas", "temas y tipos documentales": "temas",
    "caracteristcas fisicas y requisitos tecnicos": "fisicas",
    "caracteristicas fisicas y requisitos tecnicos": "fisicas",
    "estado de conservacion": "conservacion", "conservacion": "conservacion",
    "observaciones": "notas", "notas": "notas",
    "organizacion": "organizacion", "nota del archivista": "nota_archivero", "nota del archivero": "nota_archivero",
    "reglas y normas": "reglas", "fecha de descripcion": "fecha_descripcion",
    "datos sensibles": "sensible", "motivo de los datos sensibles": "motivo_sensible",
    "motivo datos sensibles": "motivo_sensible",
    # Columnas de ubicación de la plantilla de carga
    "deposito": "deposito", "estante": "estante", "cara": "cara", "cuerpo": "cuerpo", "entrepano": "entrepano",
    "entrepaño": "entrepano",
    "posicion": "posicion", "caja": "caja",
    "seccion": "seccion", "serie": "serie", "subserie": "subserie", "nivel de acceso": "acceso",
    # Columnas de la matriz del equipo del 2026-11-23
    "ubicacion": "ubicacion_equipo", "signatura topografica": "ubicacion_equipo",
    "centro costos": "codigo_ccd_fila", "centro de costos": "codigo_ccd_fila", "codigo ccd": "codigo_ccd_fila",
    "fondo": "fondo_fila", "subseccion": "fondo_fila",
}
COLUMNAS_PLANTILLA_V2 = {"cuerpo", "folio_inicial", "documento", "fecha_deducida", "sensible"}

RE_UBICACION = re.compile(
    r"DEP[OÓ]SITO\s*(?P<dep>\d+).*?ESTANTE\s*(?P<est>\d+)(?:.*?CARA\s*(?P<cara>[A-Z]))?"
    r".*?ENTREPA[ÑN]O\s*(?P<ent>\d+).*?CAJA\s*(?P<caja>\d+)(?:.*?LEGAJO\s*(?P<leg>\d+))?",
    re.I | re.S,
)
RE_CODIGO_CAJA = re.compile(r"-C(?P<caja>\d{1,4})-", re.I)
# Signatura del equipo en la columna UBICACIÓN: «ES1-CU1-EN1» (decisión 8.2, matriz del 2026-11-23).
RE_UBICACION_EQUIPO = re.compile(r"\bES\s*(?P<est>\d+)\s*[-–]\s*CU\s*(?P<cu>\d+)\s*[-–]\s*EN\s*(?P<ent>\d+)", re.I)
# Código del equipo: «CO170-AN-AHCV-JUZGADO-C0001-0003» (fondo o matriz, caja y legajo).
RE_CODIGO_EQUIPO = re.compile(r"-(?P<fondo>[A-ZÑÁÉÍÓÚ]+)-C(?P<caja>\d{1,4})-(?P<leg>\d{1,4})(?!\d)", re.I)
SI = {"s", "si", "x", "1", "true", "verdadero"}
CONSERVACION = {"bueno": "bueno", "buena": "bueno", "regular": "regular", "malo": "malo", "mala": "malo"}


# ---------------------------------------------------------------------------
# Compatibilidad y utilidades
# ---------------------------------------------------------------------------
def parsear_folios(rango, volumen) -> tuple[int | None, str, str]:
    """(número de folios, rango con R/V, alerta). Ver reglas_datos.parsear_folios."""
    f = folios_v2(rango, volumen)
    return f.numero, f.texto, f.alerta


PALABRAS_TILDE = {
    "secretaria": "Secretaría", "alcaldia": "Alcaldía", "tesoreria": "Tesorería", "notaria": "Notaría",
    "educacion": "Educación", "planeacion": "Planeación", "republica": "República", "gobernacion": "Gobernación",
}
MINUSCULAS = {"de", "del", "la", "las", "los", "el", "y", "e"}
PREFIJOS_MUNICIPIO = ("municipio de el carmen de viboral", "municipio de el carmen", "municipio del carmen")


def canonizar_productor(valor) -> tuple[str, bool]:
    """Forma autorizada por dependencia (P22). Devuelve (forma canónica, incompleto?)."""
    base = normalizar(valor)
    if not base:
        return "", True
    if "juzgado" in base and not base.startswith(PREFIJOS_MUNICIPIO):
        return "Juzgado Municipal de El Carmen de Viboral", False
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


def _lineas(valor) -> str:
    if valor in (None, ""):
        return ""
    partes = [limpiar_espacios(p) for p in re.split(r"[\r\n]+", str(valor))]
    return "\n".join(p for p in partes if p)


def _entero(valor) -> int | None:
    try:
        return int(float(str(valor).strip()))
    except (TypeError, ValueError):
        m = re.search(r"\d+", str(valor or ""))
        return int(m.group()) if m else None


def _texto_numero(valor) -> str:
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return limpiar_espacios(valor)


def _crudo(valor) -> str:
    if isinstance(valor, dt.datetime):
        return valor.date().isoformat()
    if isinstance(valor, dt.date):
        return valor.isoformat()
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return "" if valor is None else str(valor)


def _es_si(valor) -> bool:
    return normalizar(valor) in SI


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
            # En las matrices la fecha está combinada en dos columnas: inicial / final en la fila siguiente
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
            if c.value and normalizar(c.value).startswith(("fondo ", "subseccion")):
                return limpiar_espacios(c.value)
    return ""


def _filas(ws, fila_enc: int, cols: dict):
    for fila in ws.iter_rows(min_row=fila_enc + 2):
        datos = {campo: fila[col - 1].value if col - 1 < len(fila) else None for campo, col in cols.items()}
        yield fila[0].row, datos


def cargar_reglas() -> dict:
    return json.loads(RUTA_REGLAS.read_text(encoding="utf-8"))


def cargar_estructura() -> dict:
    return json.loads(RUTA_ESTRUCTURA.read_text(encoding="utf-8"))


def detectar_subseccion(wb, nombre_archivo: str, estructura: dict) -> tuple[str | None, list[str]]:
    """Subsección a la que va la matriz, según los encabezados de las hojas y el nombre del archivo (8.7)."""
    avisos, votos = [], Counter()
    claves = {s["clave"]: [normalizar(m) for m in s.get("matrices", [s["clave"]])] for s in estructura["subsecciones"]}
    for ws in wb.worksheets:
        titulo = normalizar(_titulo_hoja(ws))
        for clave, palabras in claves.items():
            if any(p in titulo for p in palabras):
                votos[clave] += 3 if normalizar(ws.title).startswith("unidad") else 1
    nombre = normalizar(nombre_archivo)
    for clave, palabras in claves.items():
        if any(p in nombre for p in palabras):
            votos[clave] += 2
    if len(votos) > 1:
        avisos.append(
            "Los encabezados de las hojas nombran matrices distintas ("
            + ", ".join(f"{k}: {v}" for k, v in votos.items())
            + "). Se tomó la de mayor peso (hoja de unidades y nombre del archivo)."
        )
    return (votos.most_common(1)[0][0] if votos else None), avisos


@dataclass(frozen=True)
class Clasificacion:
    """Serie, subserie y unidad documental propuestas para una unidad (BANTER del equipo, INS.03)."""

    serie: str
    subserie: str = ""
    unidad: str = ""
    asignada: bool = True
    completa: bool = True   # False: el BANTER no tiene subserie para este tipo de documento

    @property
    def solo_serie(self) -> bool:
        return self.asignada and not self.completa


RE_COPIA = re.compile(r"^copias?( tomadas?)? (de las|de los|de la|del|de)\s+")


def _clasificador(reglas: dict):
    """Función título → Clasificacion. Admite las reglas del equipo («reglas») y las anteriores («series»)."""
    defecto = reglas.get("serie_sin_asignar", "Documentos sin serie asignada (revisar)")
    if "reglas" in reglas:
        compiladas = []
        for r in reglas["reglas"]:
            subserie = r.get("subserie", "")
            if subserie and normalizar(subserie) == normalizar(r["serie"]):
                subserie = ""  # «BOLETINES › BOLETINES»: la unidad va directo a la serie
            compiladas.append((Clasificacion(r["serie"], subserie, r.get("unidad", ""), completa="subserie" in r),
                               [re.compile(p) for p in r["patrones"]]))
    else:  # formato anterior: solo series por nombre
        compiladas = [(Clasificacion(s["nombre"]), [re.compile(p) for p in s["patrones"]]) for s in reglas["series"]]
    sin_asignar = Clasificacion(defecto, asignada=False)

    def clasificar(titulo: str) -> Clasificacion:
        t = RE_COPIA.sub("", normalizar(titulo))
        return next((c for c, pats in compiladas if any(x.search(t) for x in pats)), sin_asignar)

    return clasificar


# ---------------------------------------------------------------------------
# Estructura del cuadro de clasificación (4.1)
# ---------------------------------------------------------------------------
def _repositorio() -> str:
    from ..models import Configuracion

    return Configuracion.actual().codigo_repositorio or "CO170-AN-AHCV"


def asegurar_estructura(estructura: dict | None = None):
    """Crea o actualiza fondo, sección y subsecciones. Devuelve (fondo, sección, {clave: subsección})."""
    estructura = estructura or cargar_estructura()
    repo = _repositorio()
    f = estructura["fondo"]
    fondo = (UnidadDescripcion.objects.filter(nivel=Nivel.FONDO, sigla=f["sigla"]).first()
             or UnidadDescripcion.objects.filter(nivel=Nivel.FONDO, codigo_referencia__icontains=f"-{f['sigla']}").first()
             or UnidadDescripcion(nivel=Nivel.FONDO))
    fondo.sigla, fondo.titulo = f["sigla"], fondo.titulo if fondo.pk and fondo.sigla == f["sigla"] else f["titulo"]
    fondo.codigo_referencia = f"{repo}-{f['sigla']}"
    fondo.productor = fondo.productor or f["productor"]
    fondo.reglas_normas = f.get("reglas_normas", fondo.reglas_normas)
    fondo.save()

    s = estructura["seccion"]
    seccion = (fondo.hijos.filter(nivel=Nivel.SECCION, titulo=s["titulo"]).first()
               or UnidadDescripcion(nivel=Nivel.SECCION, padre=fondo, titulo=s["titulo"]))
    seccion.provisional = bool(s.get("provisional", True))
    seccion.productor = seccion.productor or f["productor"]
    seccion.orden = 1
    seccion.save()

    subsecciones = {}
    for i, sub in enumerate(estructura["subsecciones"], start=1):
        nodo = (UnidadDescripcion.objects.filter(nivel=Nivel.SUBSECCION, fondo=fondo, sigla=sub["sigla"]).first()
                or UnidadDescripcion(nivel=Nivel.SUBSECCION, sigla=sub["sigla"]))
        nodo.padre, nodo.titulo, nodo.orden = seccion, sub["titulo"], i
        nodo.provisional = True
        nodo.codigo_referencia = f"{repo}-{f['sigla']}-{sub['sigla']}"
        nodo.productor = nodo.productor or sub.get("productor", f["productor"])
        nodo.save()
        subsecciones[sub["clave"]] = nodo
    return fondo, seccion, subsecciones


def eliminar_contenido(nodo: UnidadDescripcion):
    """Borra las descripciones que cuelgan de un nodo (de las hojas hacia la raíz)."""
    niveles = []
    frontera = [nodo.pk]
    while frontera:
        hijos = list(UnidadDescripcion.objects.filter(padre_id__in=frontera).values_list("pk", flat=True))
        if hijos:
            niveles.append(hijos)
        frontera = hijos
    for ids in reversed(niveles):
        UnidadDescripcion.objects.filter(pk__in=ids).delete()


def eliminar_contenido_fondo(fondo: UnidadDescripcion):
    eliminar_contenido(fondo)


def actualizar_niveles_superiores(fondo: UnidadDescripcion):
    """Fechas extremas y volumen de los niveles agrupadores, calculados del material descrito (P10, P15)."""
    nodos = {fondo.pk: fondo}
    nodos.update({n.pk: n for n in UnidadDescripcion.objects.filter(fondo=fondo).exclude(
        nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE])})
    padres = dict(UnidadDescripcion.objects.filter(fondo=fondo).values_list("pk", "padre_id"))
    stats = defaultdict(lambda: {"n": 0, "amin": None, "amax": None, "cajas": set(), "folios": 0})
    unidades = UnidadDescripcion.objects.filter(fondo=fondo, nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE]).values_list(
        "pk", "padre_id", "anio_inicial", "anio_final", "caja_id", "folios")
    for pk, padre, a1, a2, caja, folios in unidades:
        nodo = padre
        vistos = set()
        while nodo is not None and nodo not in vistos:
            vistos.add(nodo)
            if nodo in nodos:
                st = stats[nodo]
                st["n"] += 1
                st["folios"] += folios or 0
                if caja:
                    st["cajas"].add(caja)
                for a in (a1, a2):
                    if a:
                        st["amin"] = a if st["amin"] is None else min(st["amin"], a)
                        st["amax"] = a if st["amax"] is None else max(st["amax"], a)
            nodo = padres.get(nodo) if nodo != fondo.pk else None
    for pk, n in nodos.items():
        st = stats.get(pk)
        if not st:
            continue
        n.anio_inicial, n.anio_final = st["amin"], st["amax"]
        if st["amin"]:
            n.fecha_texto = f"{st['amin']}–{st['amax']}" if st["amax"] != st["amin"] else str(st["amin"])
            n.fecha_inicial_iso, n.fecha_final_iso = str(st["amin"]), str(st["amax"])
        partes = [f"{st['n']} unidades documentales"]
        if n.nivel in (Nivel.FONDO, Nivel.SECCION, Nivel.SUBSECCION) and st["cajas"]:
            partes.append(f"{len(st['cajas'])} cajas")
        if st["folios"]:
            partes.append(f"{st['folios']} folios")
        volumen = ", ".join(partes) + ", papel"
        if n.nivel == Nivel.FONDO and n.valores_originales.get("volumen_metros"):
            volumen = f"{n.valores_originales['volumen_metros']}; {volumen}"
        n.volumen_soporte = volumen[:255]
        n.save(update_fields=["anio_inicial", "anio_final", "fecha_texto", "fecha_inicial_iso", "fecha_final_iso",
                              "volumen_soporte", "modificado"])


# ---------------------------------------------------------------------------
# Importación
# ---------------------------------------------------------------------------
@dataclass
class Informe:
    archivo: str = ""
    sha256: str = ""
    fondo: str = ""
    subseccion: str = ""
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
            "archivo": self.archivo, "sha256": self.sha256, "fondo": self.fondo, "subseccion": self.subseccion,
            "hojas": self.hojas, "registros": self.registros, "creados": self.creados, "hallazgos": self.hallazgos,
            "alertas_por_tipo": dict(self.alertas_por_tipo), "estadisticas": self.estadisticas,
        }


def _caja_del_codigo(codigo_bruto: str) -> int | None:
    m = RE_CODIGO_CAJA.search(codigo_bruto or "")
    return int(m.group("caja")) if m else None


def _ubicacion_de_fila(d: dict, codigo_bruto: str) -> tuple[dict | None, str]:
    """Ubicación leída de la fila, en este orden:

    1. la columna UBICACIÓN del equipo («ES1-CU1-EN1», matriz del 2026-11-23);
    2. el texto viejo de la matriz («DEPÓSITO 3, ESTANTE 2, …, ENTREPAÑO 1, CAJA 1»);
    3. las columnas de la plantilla única;
    4. el código, que solo trae la caja (la ubicación se toma de otra fila de la misma caja).
    """
    mu = RE_UBICACION_EQUIPO.search(limpiar_espacios(d.get("ubicacion_equipo")))
    if mu:
        caja = _entero(d.get("caja")) if d.get("caja") not in (None, "") else _caja_del_codigo(codigo_bruto)
        viejo = RE_UBICACION.search(codigo_bruto or "")
        if caja is None and viejo:
            caja = int(viejo["caja"])  # código con el texto viejo de la matriz: la caja sale de ahí
        if caja is not None:
            mc = RE_CODIGO_EQUIPO.search(codigo_bruto or "")
            legajo = int(mc["leg"]) if mc else (int(viejo["leg"]) if viejo and viejo["leg"] else None)
            return {"deposito": _entero(d.get("deposito")), "estante": int(mu["est"]), "cuerpo": int(mu["cu"]),
                    "entrepano": int(mu["ent"]), "caja": caja, "legajo": legajo,
                    "texto": f"ES{int(mu['est'])}-CU{int(mu['cu'])}-EN{int(mu['ent'])}", "fuente": "ubicacion"}, "ubicacion"
    m = RE_UBICACION.search(codigo_bruto)
    if m:
        g = m.groupdict()
        return {"deposito": int(g["dep"]), "estante": int(g["est"]), "cara": (g["cara"] or "").upper(),
                "entrepano": int(g["ent"]), "caja": int(g["caja"]), "legajo": int(g["leg"]) if g["leg"] else None,
                "texto": codigo_bruto}, "matriz"
    if d.get("caja") not in (None, "") and (d.get("entrepano") not in (None, "") or d.get("cuerpo") not in (None, "")):
        ub = {"deposito": _entero(d.get("deposito")), "estante": _entero(d.get("estante")),
              "cara": limpiar_espacios(d.get("cara"))[:1].upper(), "cuerpo": _entero(d.get("cuerpo")),
              "entrepano": _entero(d.get("entrepano")), "posicion": _entero(d.get("posicion")),
              "caja": _entero(d.get("caja")), "legajo": _entero(d.get("legajo"))}
        partes = [f"{k} {v}" for k, v in (("depósito", ub["deposito"]), ("estante", ub["estante"]),
                                          ("cuerpo", ub["cuerpo"]), ("entrepaño", ub["entrepano"]),
                                          ("posición", ub["posicion"]), ("caja", ub["caja"])) if v]
        ub["texto"] = ", ".join(partes)
        return ub, "plantilla"
    caja = _entero(d.get("caja")) if d.get("caja") not in (None, "") else _caja_del_codigo(codigo_bruto)
    if caja is not None:
        return {"caja": caja, "_inferir": True}, "codigo"
    if not codigo_bruto:
        return {"_vecina": True}, "vacia"
    return None, ""


def _palabras_subseccion(estructura: dict) -> dict[str, list[str]]:
    return {s["clave"]: [normalizar(m) for m in s.get("matrices", [s["clave"]])] for s in estructura["subsecciones"]}


def _clave_de_fila(d: dict, codigo_bruto: str, clave_archivo: str | None, palabras: dict, sigla_fondo: str) -> str | None:
    """Subsección de una fila (decisión 8.7): la columna FONDO, luego el código, luego la del archivo.

    La matriz del equipo del 2026-11-23 trae en la misma hoja filas de la Alcaldía y del Juzgado: cada fila va a
    la subsección de la matriz de la que viene. El segmento del código que nombra el fondo («ALCALDIA») no
    decide nada: solo cuenta si nombra otra matriz («JUZGADO», «TESORERIA»).
    """
    fondo_fila = normalizar(d.get("fondo_fila"))
    if fondo_fila:
        for clave, pals in palabras.items():
            if any(p in fondo_fila for p in pals):
                return clave
    mc = RE_CODIGO_EQUIPO.search(codigo_bruto or "")
    if mc and normalizar(mc["fondo"]) != normalizar(sigla_fondo):
        segmento = normalizar(mc["fondo"])
        for clave, pals in palabras.items():
            if any(p in segmento for p in pals):
                return clave
    return clave_archivo


class ReemplazoBloqueado(ValueError):
    """Reemplazar borraría trabajo hecho en el sistema y no se pidió hacerlo de todos modos."""


MOTIVOS_TRABAJO = {
    "editadas": "editadas en el sistema",
    "agregadas": "registradas después de la última carga completa",
    "validadas": "con la rama del cuadro validada",
    "estado": "en consulta, préstamo, restauración o no localizadas",
    "sensibles": "con marcas o excepciones de datos sensibles hechas en el sistema",
    "digitales": "con archivos digitales",
    "consultas": "con consultas o préstamos registrados",
}


def ultima_carga_completa(sub: UnidadDescripcion) -> dt.datetime | None:
    """Fecha de la última importación con «Reemplazar» que cargó la subsección, según la bitácora."""
    from ..models import EventoAuditoria

    eventos = EventoAuditoria.objects.filter(accion="importacion").order_by("-fecha").values_list("fecha", "datos")
    for fecha, datos in eventos[:500]:
        datos = datos or {}
        if datos.get("reemplazar", True) and sub.sigla and sub.sigla in (datos.get("subsecciones") or {}):
            return fecha
    return None


def trabajo_en_sistema(sub: UnidadDescripcion) -> dict:
    """Lo que un reemplazo de la subsección borraría y no está en ninguna matriz.

    Cuenta las unidades editadas o registradas en el sistema (después de la última carga completa o, si la
    bitácora no la tiene, sin archivo de origen), las de ramas validadas, las que tienen un estado distinto de
    «disponible», las marcas y excepciones de datos sensibles puestas o quitadas en el sistema (las que trae el
    archivo vuelven con él), los archivos digitales y las consultas.
    """
    from ..models import Consulta, Estado, EventoAuditoria, ObjetoDigital, OrigenSensible
    from .busqueda import descendientes_agrupadores

    qs = UnidadDescripcion.objects.filter(padre_id__in=descendientes_agrupadores(sub.pk),
                                          nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE])
    desde = ultima_carga_completa(sub)
    digitales = set(ObjetoDigital.objects.filter(unidad__in=qs).values_list("unidad_id", flat=True))
    consultas = set(Consulta.objects.filter(unidad__in=qs).values_list("unidad_id", flat=True))
    # Las marcas puestas o quitadas en el sistema pasan por sensibles.marcar, que deja su evento; las del archivo no.
    eventos = EventoAuditoria.objects.filter(accion="datos_sensibles", objeto=UnidadDescripcion.__name__)
    if desde:
        eventos = eventos.filter(fecha__gt=desde)
    marcas = set(eventos.values_list("objeto_id", flat=True))
    motivos, ejemplos, total = Counter(), [], 0
    for u in qs.only("pk", "codigo_referencia", "titulo", "actualizado_por", "creado", "origen",
                     "clasificacion_propuesta", "estado", "origen_sensible"):
        m = []
        if (u.creado > desde) if desde else not u.origen:
            m.append("agregadas")  # registrada en el sistema: su serie la eligió una persona y no es propuesta
        else:
            if u.actualizado_por:
                m.append("editadas")
            if not u.clasificacion_propuesta:
                m.append("validadas")
        if u.estado != Estado.DISPONIBLE:
            m.append("estado")
        if u.origen_sensible == OrigenSensible.EXCEPCION or str(u.pk) in marcas:
            m.append("sensibles")
        if u.pk in digitales:
            m.append("digitales")
        if u.pk in consultas:
            m.append("consultas")
        if m:
            total += 1
            motivos.update(m)
            if len(ejemplos) < 5:
                ejemplos.append(u.codigo_referencia or u.titulo[:60])
    return {"titulo": sub.titulo, "total": total, "motivos": dict(motivos), "ejemplos": ejemplos}


def resumen_trabajo(perdido: dict) -> str:
    """«Misceláneo: 3 unidades (2 editadas en el sistema, 1 con archivos digitales; por ejemplo …)»."""
    partes = []
    for info in perdido.values():
        motivos = ", ".join(f"{n} {MOTIVOS_TRABAJO.get(k, k)}"
                            for k, n in sorted(info["motivos"].items(), key=lambda x: (-x[1], x[0])))
        ejemplos = f"; por ejemplo {', '.join(info['ejemplos'][:3])}" if info["ejemplos"] else ""
        partes.append(f"{info['titulo']}: {info['total']} unidad{'es' if info['total'] != 1 else ''} "
                      f"({motivos}{ejemplos})")
    return "; ".join(partes)


@transaction.atomic
def importar_matriz(ruta, nombre_archivo: str | None = None, usuario="", reemplazar: bool = True,
                    subseccion_clave: str | None = None, fondo_clave: str | None = None,
                    forzar_reemplazo: bool = False, *, vista_previa=False, seleccion=None) -> Informe | list:
    """Importa una matriz o la plantilla única (P33).

    Con `reemplazar` se borra y se vuelve a crear la descripción de las subsecciones que trae el archivo. Si en
    ellas hay trabajo hecho en el sistema (ver `trabajo_en_sistema`), no se toca nada y se lanza
    `ReemplazoBloqueado`, salvo que se pida `forzar_reemplazo`: entonces la bitácora guarda el resumen de lo
    reemplazado. Sin `reemplazar` se agregan las filas a lo que ya hay; el mismo archivo no se agrega dos veces.
    """
    import openpyxl

    ruta = Path(ruta)
    nombre_archivo = nombre_archivo or ruta.name
    contenido = ruta.read_bytes()
    inf = Informe(archivo=nombre_archivo, sha256=hashlib.sha256(contenido).hexdigest())
    ya_importadas = set()
    if not reemplazar:
        for previo in LoteImportacion.objects.filter(sha256=inf.sha256).order_by("-fecha"):
            # En una carga parcial se puede retomar el libro exacto, incluso si luego se editó la ficha.
            confirmadas = previo.informe.get("estadisticas", {}).get("filas_confirmadas")
            if not confirmadas or not (vista_previa or seleccion is not None):
                raise ValueError(f"Este mismo archivo ya se importó el {timezone.localtime(previo.fecha):%Y-%m-%d} "
                                 f"(«{previo.archivo}»). Agregarlo otra vez sin reemplazar duplicaría sus registros.")
            ya_importadas.update(confirmadas)
    estructura = cargar_estructura()
    claves_validas = {s["clave"] for s in estructura["subsecciones"]}
    por_sigla = {s["sigla"].lower(): s["clave"] for s in estructura["subsecciones"]}
    palabras = _palabras_subseccion(estructura)

    with warnings.catch_warnings():
        # openpyxl avisa por consola de las fechas imposibles («serial value … outside the limits»); el importador
        # ya las deja como alerta de calidad en su registro (P18).
        warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")
        wb = openpyxl.load_workbook(ruta, data_only=True)
    clave, avisos = detectar_subseccion(wb, nombre_archivo, estructura)
    elegida = subseccion_clave or fondo_clave
    clave = por_sigla.get((elegida or "").lower(), elegida) or clave
    clave = clave if clave in claves_validas else None
    clasificar = ccd.clasificador()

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
                "La hoja de nivel serie no tiene series descritas. El sistema propone las series por nombre a partir "
                "de las tipologías documentales de las unidades, sin código (P06 a P08).",
            )

    # --- Datos del fondo -------------------------------------------------------------
    fondo_info = {}
    if hoja_fondo is not None:
        fe, cols_f = _encabezados(hoja_fondo)
        for _, d in _filas(hoja_fondo, fe, cols_f):
            if d.get("titulo"):
                fondo_info = d
                break
    rango_fondo = (_entero(fondo_info.get("fecha_inicial")) or 1800, _entero(fondo_info.get("fecha_final")) or 1980)
    rango_plausible = (min(rango_fondo[0], 1800), max(rango_fondo[1], 1975))

    # --- Primera pasada: leer y limpiar filas ----------------------------------------
    fila_enc, cols = _encabezados(hoja_unidades)
    if not fila_enc:
        raise ValueError(f"No se encontraron encabezados ISAD(G) en la hoja «{hoja_unidades.title}».")
    legado = not (COLUMNAS_PLANTILLA_V2 & set(cols))
    hay_legajo = "legajo" in cols
    errores = []
    filas = []
    for n_fila, d in _filas(hoja_unidades, fila_enc, cols):
        titulo = limpiar_espacios(d.get("titulo"))
        if not titulo:
            if any(str(v).strip() for v in d.values() if v is not None):
                errores.append({"fila": n_fila, "estado": "Error", "detalle": "Falta el título de la unidad."})
            continue
        if normalizar(titulo).startswith(("los nombres y cargos deben", "borre esta fila")) or "(borre esta fila)" in titulo:
            continue  # filas de instrucciones o de ejemplo de la plantilla
        filas.append((n_fila, d, titulo))
    inf.registros = len(filas)

    sigla_fondo = estructura["fondo"]["sigla"]
    ubic_por_caja: dict[tuple[str, int], dict] = {}
    parseadas = []
    for n_fila, d, titulo in filas:
        alertas, orig = [], {}

        def original(campo, crudo, nuevo):
            c = _crudo(crudo).strip()
            if c and c != str(nuevo or "").strip():
                orig[campo] = c

        codigo_bruto = limpiar_espacios(d.get("codigo"))
        clave_fila = _clave_de_fila(d, codigo_bruto, clave, palabras, sigla_fondo)
        if clave_fila is None:
            if vista_previa or seleccion is not None:
                errores.append({"fila": n_fila, "titulo": titulo, "estado": "Error",
                                "detalle": "Indique la subsección al importar o en el encabezado."})
                continue
            raise ValueError("No se pudo identificar la subsección de la matriz (Misceláneo, Judicial o Tesorería). "
                             "Indíquela al importar.")
        ub, fuente_ub = _ubicacion_de_fila(d, codigo_bruto)
        ubicacion_cruda = _crudo(d.get("ubicacion_equipo")).strip()
        if ubicacion_cruda and not RE_UBICACION_EQUIPO.search(ubicacion_cruda):
            alertas.append({"tipo": "ubicacion_invalida", "texto": (
                f"La columna UBICACIÓN dice «{ubicacion_cruda}», que no es una signatura ES-CU-EN; no se usó. "
                "La caja se tomó del código. Corrija la UBICACIÓN en la matriz.")})
        if fuente_ub in ("matriz", "ubicacion"):
            ubic_por_caja.setdefault((clave_fila, ub["caja"]), ub)
        elif fuente_ub == "codigo":
            alertas.append({"tipo": "ubicacion_inferida", "texto": "La celda de código trae un código de referencia, "
                                                                   "no la ubicación; la ubicación se tomó de la caja indicada."})
        elif fuente_ub == "vacia":
            alertas.append({"tipo": "ubicacion_vacia", "texto": "Sin ubicación física en la matriz; se infirió por las filas vecinas."})
        if codigo_bruto and "DEPOSITO" in codigo_bruto.upper() and "DEPÓSITO" not in codigo_bruto.upper():
            inf.alertas_por_tipo["grafia_deposito"] += 1

        legajo = _entero(d.get("legajo"))
        legajo_crudo = _texto_numero(d.get("legajo"))
        # «122 bis»: el código usa el número (122) y el legajo se guarda tal como lo escribió el equipo.
        legajo_texto = legajo_crudo if legajo_crudo and not legajo_crudo.isdigit() else ""
        if legajo is None and not hay_legajo:
            legajo = _entero(d.get("carpeta"))  # matrices viejas: «carpeta» era el legajo
        if legajo is None and ub and ub.get("legajo"):
            legajo = ub["legajo"]
        carpeta = _texto_numero(d.get("carpeta"))[:40] if hay_legajo else ""
        if ub and ub.get("legajo") and legajo and ub["legajo"] != legajo:
            alertas.append({"tipo": "legajo", "texto": f"Legajo {legajo} en la columna y {ub['legajo']} en la ubicación."})
        documento = codigos.numero_documento(d.get("documento"), codigo_bruto, d.get("legajo"))

        if d.get("documento") and not documento:
            documento = _entero(d["documento"])

        # Fechas (P16 a P19)
        fecha = parsear_fecha(d.get("fecha_inicial"), rango_plausible)
        fin = parsear_fecha(d.get("fecha_final"), rango_plausible) if d.get("fecha_final") not in (None, "") else None
        if fecha.alerta:
            alertas.append({"tipo": fecha.tipo_alerta, "texto": fecha.alerta})
        if fin and fin.alerta and fin.tipo_alerta != "fecha_vacia":
            alertas.append({"tipo": fin.tipo_alerta, "texto": f"Fecha final: {fin.alerta}"})
        deducida = fecha.deducida or _es_si(d.get("fecha_deducida"))
        original("fecha", d.get("fecha_inicial"), fecha.iso_inicial or fecha.texto)
        if fin:
            original("fecha_final", d.get("fecha_final"), fin.iso_inicial or fin.texto)

        # Folios (P20)
        if "folio_inicial" in cols:
            fi, ff = _texto_numero(d.get("folio_inicial")), _texto_numero(d.get("folio_final"))
            rango = f"{fi}-{ff}" if fi and ff else (fi or ff)
        else:
            rango = d.get("folios")
        fol = folios_v2(rango, d.get("volumen"))
        if fol.alerta:
            alertas.append({"tipo": "folios", "texto": fol.alerta})
        if fol.texto:
            original("folios", rango, fol.texto)
        vol = d.get("volumen")
        if isinstance(vol, (int, float)) and fol.numero and int(vol) == fol.numero - 1:
            inf.alertas_por_tipo["volumen_menos_uno"] += 1
        if fol.texto and re.search(r"[bB]", _crudo(rango)):
            inf.alertas_por_tipo["folios_b_a_v"] += 1

        # Productor (P22)
        datos_sub = next(s for s in estructura["subsecciones"] if s["clave"] == clave_fila)
        productor, incompleto = canonizar_productor(d.get("productor"))
        if not productor:
            productor = datos_sub.get("productor", "")
        if incompleto and d.get("productor"):
            alertas.append({"tipo": "productor", "texto": "Productor incompleto: no indica la dependencia."})
        original("productor", d.get("productor"), productor)

        # Personas (P26), lugares (P27) y temas (P28)
        personas = parsear_personas(d.get("nombres"))
        nombres = personas_texto(personas)
        original("nombres", d.get("nombres"), nombres)
        if nombres != _lineas(d.get("nombres")):
            inf.alertas_por_tipo["personas_formato"] += 1
        dudosas = [p["original"] for p in personas if p["revisar"]]
        if dudosas:
            alertas.append({"tipo": "personas_revisar", "texto": "Una línea nombra a varias personas; sepárelas, una por "
                                                                 "línea (P26): " + " | ".join(dudosas)})
        rutas, propuesta = parsear_lugares(d.get("lugares"), lineas_como_ruta=legado)
        lugares = lugares_texto(rutas)
        original("lugares", d.get("lugares"), lugares)
        if propuesta:
            alertas.append({"tipo": "lugar_ruta_propuesta", "texto": f"Las líneas de lugares se leyeron como una ruta: "
                                                                     f"«{lugares}». Confirme que van de lo general a lo "
                                                                     "particular; si son lugares distintos, escriba cada "
                                                                     "uno en su línea con su ruta completa (P27)."})
        temas = _lineas(d.get("temas"))
        original("temas", d.get("temas"), temas)

        if re.search(r"(,|\b(sobre|de|por|del|la))\s*$", titulo, re.I):
            alertas.append({"tipo": "titulo_incompleto", "texto": "El título parece incompleto."})
        titulo = titulo.rstrip(" ,;")

        soporte_bruto = limpiar_espacios(d.get("soporte"))
        soporte = soporte_bruto or "Papel"
        if soporte_bruto and (soporte_bruto.isdigit() or len(soporte_bruto) < 3):
            soporte = "Papel"
            alertas.append({"tipo": "soporte", "texto": f"Soporte «{soporte_bruto}» no reconocido; se registró «Papel». "
                                                        "Revise el volumen de esta unidad."})
        elif soporte_bruto and soporte_bruto != soporte_bruto.capitalize() and soporte_bruto.islower():
            soporte = soporte_bruto.capitalize()  # «papel» → «Papel»; el original queda guardado
        original("soporte", d.get("soporte"), soporte)
        nivel = Nivel.EXPEDIENTE if "compuest" in normalizar(d.get("nivel")) else Nivel.UNIDAD
        sensible = _es_si(d.get("sensible"))
        sugerencia = None if sensible else sensibles.alerta_para(titulo, d.get("alcance"), temas)
        if sugerencia:
            alertas.append(sugerencia)

        parseadas.append({
            "fila": n_fila, "d": d, "titulo": titulo, "ub": ub, "legajo": legajo, "legajo_texto": legajo_texto,
            "carpeta": carpeta,
            "documento": documento, "clave": clave_fila,
            "fecha": fecha, "fin": fin, "deducida": deducida, "fol": fol, "productor": productor,
            "nombres": nombres, "lugares": lugares, "temas": temas, "soporte": soporte, "nivel": nivel,
            "sensible": sensible, "alertas": alertas, "orig": orig, "codigo_bruto": codigo_bruto,
            "codigo_ccd": limpiar_espacios(d.get("codigo_ccd_fila"))[:30],
        })

    if vista_previa or seleccion is not None:
        from .revision_excel import revisar

        if reemplazar:
            siglas = [s["sigla"] for s in estructura["subsecciones"] if any(p["clave"] == s["clave"] for p in parseadas)]
            trabajo = {s.sigla: trabajo_en_sistema(s) for s in UnidadDescripcion.objects.filter(
                nivel=Nivel.SUBSECCION, sigla__in=siglas)}
            perdido = {k: v for k, v in trabajo.items() if v["total"]}
            if perdido and not forzar_reemplazo:
                raise ReemplazoBloqueado(f"Reemplazar borraría lo que el equipo ya hizo en el sistema. "
                                         f"{resumen_trabajo(perdido)}. Revise el corte antes de continuar.")
            if errores or not parseadas:
                raise ValueError("El corte tiene filas sin título o sin subsección, o no hay unidades.")
        revision = revisar(parseadas, estructura, errores, reemplazar)
        for fila in revision:
            if fila["fila"] in ya_importadas:
                fila.update(estado="Ya importada", detalle="Esta fila se confirmó en una carga anterior del mismo archivo.")
        if vista_previa:
            return revision
        if not reemplazar:
            nuevas = {r["fila"] for r in revision if r["estado"] == "Nueva"}
            if not seleccion or not set(seleccion) <= nuevas:
                raise ValueError("La selección ha cambiado o incluye filas no disponibles. Revise el archivo otra vez.")
            parseadas = [p for p in parseadas if p["fila"] in seleccion]
            inf.registros = len(parseadas)

    # La estantería de la base (se siembra del plano en una instalación vacía): las cajas provisionales se ponen
    # junto a una caja cuyo estante exista.
    info_plano = plano_srv._informe_vacio()
    plano_srv.asegurar_estructura(informe=info_plano)
    validez: dict[tuple, bool] = {}

    def lugar_existe(ub: dict) -> bool:
        clave_ub = (ub.get("deposito"), ub.get("estante"), ub.get("fuente") == "ubicacion")
        if clave_ub not in validez:
            validez[clave_ub] = plano_srv.estante_de(ub.get("deposito"), ub.get("estante"),
                                                     de_la_signatura=clave_ub[2]) is not None
        return validez[clave_ub]

    # Inferencias de ubicación por contexto, dentro de cada subsección
    for i, p in enumerate(parseadas):
        ub = p["ub"]
        if ub and ub.get("_inferir"):
            base = ubic_por_caja.get((p["clave"], ub["caja"]))
            if base:
                p["ub"] = {**base, "legajo": None}
            else:
                # Ninguna fila de esa caja trae ubicación: se pone junto a la caja más cercana de la misma
                # subsección que sí la trae (mismo estante, cuerpo y entrepaño), para verificar en sitio.
                vecinas = sorted((k[1], v) for k, v in ubic_por_caja.items() if k[0] == p["clave"] and lugar_existe(v))
                cercana = min(vecinas, key=lambda x: (abs(x[0] - ub["caja"]), x[0]), default=None)
                if cercana:
                    vecina = {k: v for k, v in cercana[1].items() if k not in ("posicion", "legajo", "texto")}
                    p["ub"] = {**vecina, "caja": ub["caja"], "legajo": None,
                               "texto": f"sin ubicación en la matriz; junto a la caja {cercana[0]}",
                               "provisional": True}
                    p["alertas"].append({"tipo": "ubicacion_provisional", "texto": (
                        f"La caja {ub['caja']} no tiene UBICACIÓN en la matriz: se ubicó provisionalmente junto a la "
                        f"caja {cercana[0]} ({cercana[1].get('texto', '')}). Confírmela en el recorrido digital.")})
                else:
                    p["ub"] = {"caja": ub["caja"], "texto": "sin ubicación en la matriz"}
        elif ub and ub.get("_vecina"):
            prev = next((parseadas[j]["ub"] for j in range(i - 1, -1, -1)
                         if parseadas[j]["clave"] == p["clave"] and parseadas[j]["ub"] and "entrepano" in parseadas[j]["ub"]), None)
            nxt = next((parseadas[j]["ub"] for j in range(i + 1, len(parseadas))
                        if parseadas[j]["clave"] == p["clave"] and parseadas[j]["ub"] and "entrepano" in parseadas[j]["ub"]), None)
            p["ub"] = prev if prev and nxt and prev["caja"] == nxt["caja"] else (prev or nxt)

    # Fechas imposibles: sugerencia por contexto, sin corregir (P18)
    anios_validos = [p["fecha"].anio_inicial for p in parseadas]
    for i, p in enumerate(parseadas):
        if p["fecha"].tipo_alerta in ("fecha_ilegible", "fecha_fuera_de_rango"):
            vecinos = [a for a in anios_validos[max(0, i - 6): i + 7] if a]
            if vecinos:
                sug = int(median(vecinos))
                for a in p["alertas"]:
                    if a["tipo"] in ("fecha_ilegible", "fecha_fuera_de_rango"):
                        a["texto"] += f". Por contexto (filas vecinas) podría ser {sug}; confírmelo contra el original."
                        a["sugerencia_anio"] = sug

    # Duplicados probables
    def firma(p):
        return (p["clave"], normalizar(p["titulo"]), p["fecha"].texto, (p["ub"] or {}).get("caja"), p["fol"].texto)

    firmas = Counter(firma(p) for p in parseadas)
    for p in parseadas:
        if firmas[firma(p)] > 1:
            p["alertas"].append({"tipo": "duplicado", "texto": "Posible registro duplicado (mismo título, fecha, caja y folios)."})

    # Cada subsección por su lado, en el orden en que aparece en la matriz (decisión 8.7)
    grupos: dict[str, list] = {}
    for p in parseadas:
        grupos.setdefault(p["clave"], []).append(p)

    def repetidos_de(filas_g):
        """Datos repetidos en todas las filas: se registran una vez en el nivel que corresponde (P23)."""
        rep = {}
        for campo in ("forma_ingreso", "organizacion"):
            cuenta = Counter(normalizar(p["d"].get(campo)) for p in filas_g if normalizar(p["d"].get(campo)))
            if cuenta and len(filas_g) >= 5:
                valor, n = cuenta.most_common(1)[0]
                if n >= 0.9 * len(filas_g):
                    texto = next(limpiar_espacios(p["d"].get(campo)) for p in filas_g
                                 if normalizar(p["d"].get(campo)) == valor)
                    rep[campo] = {"norma": valor, "texto": texto, "filas": n}
        return rep

    # --- Segunda pasada: escribir en la base ----------------------------------------------
    resumen_subs, repetidos_total = [], {}
    por_serie, por_decada = Counter(), Counter()
    productores_antes = Counter(limpiar_espacios(p["d"].get("productor")) for p in parseadas)
    grafias_crudas = len({str(p["d"].get("productor") or "") for p in parseadas})
    productores_despues = Counter(p["productor"] for p in parseadas)
    anios = []
    perdido = {}
    creadas = []
    with transaction.atomic():
        if reemplazar or not UnidadDescripcion.objects.filter(nivel=Nivel.FONDO).exists():
            fondo, seccion, subs = asegurar_estructura(estructura)
        else:
            fondo = UnidadDescripcion.objects.get(nivel=Nivel.FONDO, sigla=estructura["fondo"]["sigla"])
            existentes = {
                s.sigla: s for s in UnidadDescripcion.objects.filter(fondo=fondo, nivel=Nivel.SUBSECCION)}
            subs = {s["clave"]: existentes[s["sigla"]] for s in estructura["subsecciones"] if s["sigla"] in existentes}
            if set(grupos) - subs.keys():
                raise ValueError("Revise la estructura del fondo. Falta la subsección de destino.")
        repo = _repositorio()
        if reemplazar:
            # Lo hecho en el sistema no está en la matriz: reemplazar lo borraría (Nada se corrige en silencio).
            for clave_g in grupos:
                trabajo = trabajo_en_sistema(subs[clave_g])
                if trabajo["total"]:
                    perdido[subs[clave_g].sigla or subs[clave_g].titulo] = trabajo
            if perdido and not forzar_reemplazo:
                raise ReemplazoBloqueado(
                    f"Reemplazar borraría lo que el equipo ya hizo en el sistema. {resumen_trabajo(perdido)}. "
                    f"Para agregar registros nuevos, desmarque «Reemplazar». Para reemplazar de todos modos, haga antes "
                    f"un respaldo y marque «Reemplazar aunque se pierda ese trabajo». No se cambió nada.")
            if perdido:
                inf.hallazgo("alta", "Se reemplazó trabajo hecho en el sistema",
                             f"Se pidió reemplazar aunque se perdiera: {resumen_trabajo(perdido)}. El resumen queda en "
                             f"la bitácora; el respaldo previo conserva lo reemplazado.",
                             sum(p["total"] for p in perdido.values()))
            # Secciones que la versión 1.1 propuso por productor (con código numérico): la estructura del
            # equipo las reemplaza (P03 a P08). Solo se retiran las generadas por el sistema y sin validar.
            obsoletas = [s for s in fondo.hijos.exclude(pk=seccion.pk)
                         if s.clasificacion_propuesta and s.codigo_ccd.isdigit()]
            for s in obsoletas:
                eliminar_contenido(s)
                s.delete()
            if obsoletas:
                inf.hallazgo("info", "Estructura de la versión 1.1 reemplazada",
                             "Las secciones propuestas por productor (" + ", ".join(s.titulo for s in obsoletas)
                             + ") se retiraron: el equipo decidió un fondo con una sección y tres subsecciones "
                             "(P03 a P08).", len(obsoletas))

        if reemplazar and fondo_info and hoja_fondo is not None:
            vo = dict(fondo.valores_originales or {})
            vo.update({k: _crudo(fondo_info.get(c)) for k, c in (
                ("titulo", "titulo"), ("codigo", "codigo"), ("volumen", "volumen"), ("forma_ingreso", "forma_ingreso"),
                ("productor", "productor")) if fondo_info.get(c)})
            vo["fechas_declaradas"] = f"{rango_fondo[0]}–{rango_fondo[1]}"
            metros = re.sub(r"(\d)\s*([A-Za-z])", r"\1 \2", limpiar_espacios(fondo_info.get("volumen")))
            if metros:
                vo["volumen_metros"] = metros[:1].upper() + metros[1:].lower()
            vo["origen"] = f"{nombre_archivo} · hoja {hoja_fondo.title}"
            fondo.valores_originales = vo
            custodia = limpiar_espacios(fondo_info.get("forma_ingreso"))
            if custodia and not fondo.historia_archivistica:
                fondo.historia_archivistica = custodia  # AJ-04 (P14): el texto de custodia es historia archivística
            fondo.soporte = limpiar_espacios(fondo_info.get("soporte")) or "Papel"
            fondo.origen = f"{nombre_archivo} · hoja {hoja_fondo.title}"
            fondo.save()

        orden = 0
        for clave_g, filas_g in grupos.items():
            sub = subs[clave_g]
            repetidos = repetidos_de(filas_g) if reemplazar else {}
            for k, v in repetidos.items():
                repetidos_total[f"{sub.sigla}:{k}"] = v
            inicio = {}
            if reemplazar:
                eliminar_contenido(sub)
            else:
                for u in UnidadDescripcion.objects.filter(fondo=fondo, consecutivo__isnull=False).select_related("caja"):
                    if (s := u.obtener_subseccion()) is not None and s.pk == sub.pk:
                        k = (u.caja.numero if u.caja else 0, codigos.numero_legajo(u.legajo))
                        inicio[k] = max(inicio.get(k, 0), u.consecutivo)

            # Consecutivo de cada unidad en su legajo (decisión 8.1)
            claves_codigo = []
            for p in filas_g:
                caja_num = (p["ub"] or {}).get("caja") or 0
                legajo_codigo = 0 if p["documento"] is not None else codigos.numero_legajo(p["legajo"] or (p["ub"] or {}).get("legajo"))
                p["caja_num"], p["legajo_codigo"] = caja_num, legajo_codigo
                claves_codigo.append({"caja": caja_num, "legajo": legajo_codigo, "folio": p["fol"].inicial,
                                      "fila": p["fila"], "documento": p["documento"], "p": p})
            codigos.asignar_consecutivos(claves_codigo, inicio)
            for c in claves_codigo:
                c["p"]["consecutivo"] = c["consecutivo"]

            if "forma_ingreso" in repetidos:
                sub.historia_archivistica = repetidos["forma_ingreso"]["texto"]
                sub.valores_originales = {**sub.valores_originales, "forma_ingreso_en_cada_unidad": repetidos["forma_ingreso"]}
            if reemplazar:
                sub.origen = f"{nombre_archivo} · {hoja_unidades.title}"
                sub.save()

            caja_cache: dict[int, Caja] = {}

            def obtener_caja(ub, sub=sub, caja_cache=caja_cache) -> Caja | None:
                if not ub or not ub.get("caja"):
                    return None
                numero = int(ub["caja"])
                if numero in caja_cache:
                    return caja_cache[numero]
                datos_ub = {k: v for k, v in ub.items() if not k.startswith("_")}
                datos_ub["origen"] = nombre_archivo
                caja = Caja.objects.filter(subseccion=sub, numero=numero).first()
                if reemplazar and caja is None:
                    # Caja de la versión 1.1 (sin subsección y sin unidades): se adopta en lugar de duplicarla.
                    caja = Caja.objects.filter(subseccion__isnull=True, numero=numero, unidades__isnull=True).filter(
                        Q(fondo=fondo) | Q(fondo__isnull=True)).first() if sub.sigla == "MIS" else None
                    if caja is not None:
                        caja.subseccion, caja.fondo, caja.ubicacion_matriz = sub, fondo, datos_ub
                        caja.save(update_fields=["subseccion", "fondo", "ubicacion_matriz"])
                if caja is None:
                    lugar = None
                    deseado = plano_srv.lugar_deseado(Caja(subseccion=sub, numero=numero, ubicacion_matriz=datos_ub))
                    if deseado:
                        cu, ent, pos, _ = deseado
                        if (1 <= ent <= cu.entrepanos and 1 <= pos <= cu.cajas_por_entrepano
                                and not Caja.objects.filter(cuerpo=cu, entrepano=ent, posicion=pos).exists()):
                            lugar = (cu, ent, pos)
                    lugar = lugar or plano_srv.lugar_provisional()
                    if lugar is None:
                        return None
                    caja = Caja.objects.create(cuerpo=lugar[0], entrepano=lugar[1], posicion=lugar[2], numero=numero,
                                               subseccion=sub, fondo=fondo, ubicacion_matriz=datos_ub)
                elif reemplazar and caja.ubicacion_matriz != datos_ub:
                    caja.ubicacion_matriz = datos_ub
                    caja.save(update_fields=["ubicacion_matriz"])
                caja_cache[numero] = caja
                return caja

            nodos_ccd: dict[tuple, UnidadDescripcion] = {}
            estantes_vistos: dict[tuple, bool] = {}

            def estante_inexistente(ub, vistos=estantes_vistos) -> bool:
                clave_est = (ub.get("deposito"), ub.get("estante"))
                if clave_est not in vistos:
                    vistos[clave_est] = plano_srv.estante_de(ub.get("deposito"), ub.get("estante"),
                                                             de_la_signatura=True) is None
                return vistos[clave_est]

            por_caja = Counter()
            creados_sub = 0
            estantes_existentes = sorted(Estante.objects.values_list("numero", flat=True))
            for p in filas_g:
                orden += 1
                d = p["d"]
                clasif = clasificar(p["titulo"])
                nombre_serie = f"{clasif.serie} › {clasif.subserie}" if clasif.subserie else clasif.serie
                serie = ccd.nodo_para(sub, clasif, nodos_ccd, repetidos.get("organizacion", {}).get("texto", "")[:255])
                if (alerta_ccd := ccd.alerta_de(clasif)) is not None:
                    p["alertas"].append(alerta_ccd)
                caja = obtener_caja(p["ub"])
                ub = p["ub"] or {}
                if ub.get("fuente") == "ubicacion" and estante_inexistente(ub):
                    sugerida = (f" ¿ES{estantes_existentes[0]}-CU{ub['cuerpo']}-EN{ub['entrepano']}?"
                                if len(estantes_existentes) == 1 else "")
                    p["alertas"].append({"tipo": "estante_inexistente", "texto": (
                        f"La UBICACIÓN «{ub.get('texto', '')}» nombra un estante que no existe en la estantería del "
                        f"sistema; la caja quedó «sin ubicar». Revise la digitación.{sugerida} Ubíquela en "
                        "Estantería → Recorrido digital.")})
                consecutivo = p["consecutivo"]
                codigo_ref = codigos.formar(repo, fondo.sigla, sub.sigla, caja.numero if caja else p["caja_num"],
                                            p["legajo_codigo"], consecutivo)
                f, fin, fol = p["fecha"], p["fin"], p["fol"]
                iso_ini = f.iso_inicial
                iso_fin = (fin.iso_inicial if fin and fin.iso_inicial else f.iso_final)
                copiada = bool(iso_ini and not iso_fin)
                if copiada:
                    iso_fin = iso_ini  # P19: sin fecha final se pone la misma inicial, marcada
                alertas = p["alertas"]
                for a in alertas:
                    inf.alertas_por_tipo[a["tipo"]] += 1
                valores = {}
                for campo in ("forma_ingreso", "organizacion"):
                    v = limpiar_espacios(d.get(campo))
                    valores[campo] = "" if campo in repetidos and normalizar(v) == repetidos[campo]["norma"] else v
                u = UnidadDescripcion(
                    padre=serie, nivel=p["nivel"], orden=orden,
                    codigo_referencia=codigo_ref, codigo_anterior=p["codigo_bruto"][:255], consecutivo=consecutivo,
                    codigo_ccd=p["codigo_ccd"], tipo_documental=clasif.unidad[:120],
                    titulo=p["titulo"][:500], fecha_texto=f.texto[:120],
                    fecha_inicial_iso=iso_ini, fecha_final_iso=iso_fin, fecha_deducida=p["deducida"],
                    fecha_final_copiada=copiada, fecha_inicial=f.inicial,
                    fecha_final=(fin.inicial if fin and fin.inicial else (f.final or (f.inicial if copiada else None))),
                    anio_inicial=f.anio_inicial,
                    anio_final=(fin.anio_inicial if fin and fin.anio_inicial else (f.anio_final or f.anio_inicial)),
                    volumen_soporte=(f"{fol.numero} folios, " if fol.numero and fol.numero > 1 else
                                     ("1 folio, " if fol.numero == 1 else "")) + p["soporte"].lower(),
                    soporte=p["soporte"][:40], folios=fol.numero, folios_rango=fol.texto[:60] or _crudo(d.get("folios"))[:60],
                    folio_inicial=fol.inicial, folio_inicial_cara=fol.cara_inicial, folio_final=fol.final,
                    folio_final_cara=fol.cara_final,
                    productor=p["productor"], forma_ingreso=valores["forma_ingreso"],
                    alcance_contenido=limpiar_espacios(d.get("alcance")), lugares=p["lugares"],
                    nombres=p["nombres"], temas=p["temas"],
                    caracteristicas_fisicas=limpiar_espacios(d.get("fisicas")),
                    conservacion=CONSERVACION.get(normalizar(d.get("conservacion")), ""),
                    notas=_lineas(d.get("notas")),
                    organizacion=valores["organizacion"][:255],
                    nota_archivero=limpiar_espacios(d.get("nota_archivero")),
                    fechas_descripcion=_crudo(d.get("fecha_descripcion")).strip()[:120],
                    datos_sensibles=p["sensible"], motivo_sensible=limpiar_espacios(d.get("motivo_sensible"))[:255],
                    origen_sensible="archivista" if p["sensible"] else "",
                    caja=caja, legajo=(p["legajo_texto"] or str(p["legajo"] or (p["ub"] or {}).get("legajo") or ""))[:40],
                    carpeta=p["carpeta"],
                    clasificacion_propuesta=True, alertas_calidad=alertas, valores_originales=p["orig"],
                    origen=f"{nombre_archivo} · {hoja_unidades.title} · fila {p['fila']}",
                )
                if reglas := limpiar_espacios(d.get("reglas")):
                    u.reglas_normas = reglas[:255]
                    if len(reglas) > 255:
                        u.valores_originales["reglas"] = reglas
                if not reemplazar and UnidadDescripcion.objects.filter(codigo_referencia=codigo_ref).exists():
                    raise ValueError(f"El código {codigo_ref} ya existe. Revise la fila {p['fila']}.")
                if not reemplazar and p["caja_num"] and not caja:
                    raise ValueError(f"No hay espacio para la caja de la fila {p['fila']}. Revise la estantería.")
                u.save()
                creadas.append(u.pk)
                inf.creados += 1
                creados_sub += 1
                por_serie[nombre_serie] += 1
                if u.anio_inicial:
                    por_decada[f"{u.anio_inicial // 10 * 10}s"] += 1
                    anios.append(u.anio_inicial)
                if caja:
                    por_caja[caja.numero] += 1
            cajas_vistas = sorted(por_caja)
            faltantes = [c for c in range(min(cajas_vistas or [1]), (max(cajas_vistas) if cajas_vistas else 0) + 1)
                         if c not in por_caja]
            resumen_subs.append({"clave": clave_g, "sub": sub, "creados": creados_sub, "por_caja": por_caja,
                                 "faltantes": faltantes, "repetidos": repetidos})

        actualizar_niveles_superiores(fondo)

    inf.fondo = fondo.titulo
    nombres_subs = [r["sub"].titulo for r in resumen_subs]
    inf.subseccion = (", ".join(nombres_subs[:-1]) + " y " + nombres_subs[-1]) if len(nombres_subs) > 1 else \
        "".join(nombres_subs)

    # Plano del depósito: signatura ES-CU-EN de cada caja (decisión 8.2).
    res_plano = plano_srv.aplicar(usuario=usuario) if reemplazar else plano_srv._informe_vacio()
    for k in ("estantes_creados", "cuerpos_creados", "cuerpos_ajustados"):
        res_plano[k] += info_plano[k]
    # Cajas cuya ubicación de la matriz se leyó con la regla de los entrepaños seguidos (decisión 8.2).
    subs_importadas = [r["sub"] for r in resumen_subs]
    convertidas = [
        {"caja": c.numero, "subseccion": c.sigla,
         "matriz": f"estante {c.ubicacion_matriz.get('estante')}, entrepaño {c.ubicacion_matriz.get('entrepano')}",
         "signatura": c.signatura}
        for c in Caja.objects.filter(subseccion__in=subs_importadas).select_related("cuerpo__estante", "subseccion")
        .order_by("subseccion__orden", "numero")
        if c.ubicacion_matriz.get("entrepano") and not c.ubicacion_matriz.get("cuerpo")
        and int(c.ubicacion_matriz["entrepano"]) != c.entrepano
    ]
    res_plano["convertidas"] = convertidas
    # TCA del equipo (INS.05): versión pública de lo clasificado (decisión del 2026-12-13).
    res_tca = tca_srv.aplicar(usuario=usuario, unidades=None if reemplazar else UnidadDescripcion.objects.filter(pk__in=creadas))

    # --- Informe ------------------------------------------------------------------------
    principal = resumen_subs[0] if resumen_subs else {"sub": None, "faltantes": [], "por_caja": Counter()}
    codigos_unicos = UnidadDescripcion.objects.filter(fondo=fondo, nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE]) \
        .values("codigo_referencia").distinct().count()
    inf.estadisticas = {
        "filas_confirmadas": sorted(seleccion or []),
        "subseccion": inf.subseccion,
        "por_subseccion": {r["sub"].titulo: {"unidades": r["creados"], "cajas": sorted(r["por_caja"]),
                                             "cajas_sin_descripcion": r["faltantes"]} for r in resumen_subs},
        "por_serie": dict(por_serie.most_common()),
        "por_decada": dict(sorted(por_decada.items())),
        "por_caja": {str(k): principal["por_caja"][k] for k in sorted(principal["por_caja"])},
        "anio_min": min(anios) if anios else None,
        "anio_max": max(anios) if anios else None,
        "rango_declarado_fondo": list(rango_fondo),
        "cajas_sin_descripcion": principal["faltantes"],
        "productores_variantes_antes": len(productores_antes),
        "productores_grafias_crudas": grafias_crudas,
        "productores_variantes_despues": len(productores_despues),
        "productores": dict(productores_despues.most_common()),
        "codigos_unicos_en_el_fondo": codigos_unicos,
        "datos_repetidos": {k: {"texto": v["texto"], "filas": v["filas"]} for k, v in repetidos_total.items()},
        "plano_deposito": res_plano,
        "tca": res_tca,
    }
    if res_tca["marcadas"] or res_tca["respetadas"]:
        inf.hallazgo("info", "Versión pública según la TCA del equipo (INS.05)",
                     f"{res_tca['referencia']}: {res_tca['marcadas']} unidades de series o subseries clasificadas "
                     "quedaron en versión pública (sin nombres ni contenido detallado en el catálogo; consulta completa "
                     f"en sala). {res_tca['respetadas']} marcas puestas por el archivista se respetaron.",
                     res_tca["marcadas"])
    if len(resumen_subs) > 1:
        inf.hallazgo("info", "Filas de varias matrices en el mismo archivo (decisión 8.7)",
                     "Cada fila se llevó a la subsección de la matriz de la que viene, según la columna FONDO o el "
                     "código: " + ", ".join(f"{r['sub'].titulo}: {r['creados']} unidades" for r in resumen_subs) + ".",
                     len(resumen_subs))
    declarado = bool(_entero(fondo_info.get("fecha_inicial")))
    for r in resumen_subs:
        _hallazgos_finales(inf, anios, rango_fondo, r["faltantes"], productores_antes, productores_despues, declarado,
                           r["repetidos"], res_plano, r["sub"], primera=r is resumen_subs[0])
    lote = LoteImportacion.objects.create(archivo=nombre_archivo, sha256=inf.sha256, registros=inf.creados,
                                          informe=inf.como_dict())
    auditoria.registrar(
        "importacion", f"Importación de {inf.creados} unidades desde «{nombre_archivo}» ({inf.fondo} › {inf.subseccion})",
        usuario=usuario, objeto=lote, datos={"sha256": inf.sha256, "alertas": dict(inf.alertas_por_tipo),
                                             "reemplazar": reemplazar,
                                             **({"trabajo_reemplazado": perdido} if perdido else {}),
                                             "subsecciones": {r["sub"].sigla: r["creados"] for r in resumen_subs},
                                             "plano": {k: res_plano[k] for k in ("estantes_creados", "cuerpos_creados",
                                                                                 "cuerpos_ajustados")}},
    )
    return inf


def _hallazgos_finales(inf: Informe, anios, rango_fondo, faltantes, antes: Counter, despues: Counter,
                       declarado: bool, repetidos: dict, res_plano: dict, sub, primera: bool = True):
    """Hallazgos del informe. Los de cada subsección (cajas sin descripción, datos repetidos) salen por cada una;
    los demás, una sola vez (`primera`)."""
    a = inf.alertas_por_tipo
    if faltantes:
        inf.hallazgo("media", "Cajas sin unidades descritas",
                     f"No hay unidades en las cajas {', '.join(map(str, faltantes))} dentro de la numeración de "
                     f"{sub.titulo}. La vista de sala las dibuja como cajas sin registro.", len(faltantes))
    for campo, v in repetidos.items():
        nivel = "la subsección (historia archivística, 3.2.3)" if campo == "forma_ingreso" else "cada serie (organización, 3.3.4)"
        inf.hallazgo("info", "Dato repetido registrado una vez (P23)",
                     f"{sub.titulo}: «{v['texto'][:160]}» se repetía en {v['filas']} filas; se registró una vez en "
                     f"{nivel} y quedó vacío en las unidades.", v["filas"])
    if not primera:
        return
    if declarado and anios:
        inf.hallazgo(
            "info", "Fechas extremas del material descrito (P15)",
            f"Las unidades descritas van de {min(anios)} a {max(anios)}. La matriz declaraba {rango_fondo[0]}–"
            f"{rango_fondo[1]} para el fondo; ese valor se conserva como original y el fondo muestra las fechas del "
            "material descrito.",
        )
    if a["fecha_ilegible"] + a["fecha_fuera_de_rango"]:
        inf.hallazgo("alta", "Fechas imposibles o mal digitadas",
                     "Fechas como 0196-01-22 o 1592-01-28 no pueden ser del fondo. No se corrigieron: cada registro "
                     "trae una sugerencia por contexto para revisar contra el original (P18).",
                     a["fecha_ilegible"] + a["fecha_fuera_de_rango"])
    if a["fecha_formato"]:
        inf.hallazgo("media", "Fechas digitadas como texto con formatos mixtos",
                     "Se interpretaron (día/mes/año, mes/día, rangos, solo año) y se conserva el texto original.",
                     a["fecha_formato"])
    inf.hallazgo("info", "Fecha final copiada de la inicial (P19)",
                 "Las unidades sin fecha final llevan la misma fecha inicial y quedan marcadas como «copiada».")
    if a["volumen_menos_uno"]:
        inf.hallazgo("media", "Volumen calculado como diferencia de folios",
                     "En muchos registros el volumen es «folio final − folio inicial» (le falta 1). El sistema calcula "
                     "el número de folios a partir del rango.", a["volumen_menos_uno"])
    if a["folios_b_a_v"]:
        inf.hallazgo("info", "Folios con «B» pasan a vuelto (P20)",
                     "La «B» de la matriz se registró como «V» (vuelto); sin letra se entiende recto. El valor original "
                     "queda guardado.", a["folios_b_a_v"])
    if a["folios"]:
        inf.hallazgo("baja", "Folios inconsistentes", "Rango de folios vacío, invertido o que no coincide con el volumen.", a["folios"])
    if len(antes) > len(despues):
        inf.hallazgo("media", "Productores escritos de muchas formas (P22)",
                     f"{inf.estadisticas.get('productores_grafias_crudas', len(antes))} grafías distintas del productor "
                     f"({len(antes)} sin contar espacios sobrantes) se normalizaron a {len(despues)} formas autorizadas.")
    if a["personas_formato"]:
        inf.hallazgo("info", "Personas, una por línea (P26)",
                     "Las personas quedaron una por línea con la forma «Nombre (Rol)». No se invirtieron nombres y los "
                     "roles se conservan tal como estaban escritos. El texto original queda guardado.", a["personas_formato"])
    if a["lugar_ruta_propuesta"]:
        inf.hallazgo("media", "Lugares leídos como ruta (P27)",
                     "Las celdas con varios lugares en líneas separadas se leyeron como una ruta de lo general a lo "
                     "particular. Confírmelas en Calidad de datos.", a["lugar_ruta_propuesta"])
    if a[sensibles.TIPO_ALERTA]:
        inf.hallazgo("media", "Posibles datos sensibles (4.6)",
                     "Unidades con palabras clave de delitos sexuales, menores de edad o salud. El sistema no las marca: "
                     "el archivista revisa cada una en Calidad de datos.", a[sensibles.TIPO_ALERTA])
    if res_plano.get("convertidas"):
        ejemplos = ", ".join(f"caja {c['caja']} ({c['matriz']}) → {c['signatura']}" for c in res_plano["convertidas"][:3])
        inf.hallazgo("info", "Ubicación según el plano del depósito (decisión 8.2)",
                     "La matriz cuenta los entrepaños seguidos a lo largo del estante y un cuerpo tiene 5: los entrepaños "
                     f"6 en adelante pasan al cuerpo siguiente ({ejemplos}). Cada caja guarda la ubicación original de "
                     "la matriz para el recorrido digital.", len(res_plano["convertidas"]))
    if res_plano.get("choques"):
        inf.hallazgo("media", "Cajas que chocaban en el plano",
                     "Dos cajas pedían el mismo lugar; la segunda pasó al siguiente lugar libre. Verifíquelas en sitio.",
                     len(res_plano["choques"]))
    if res_plano.get("sin_lugar"):
        inf.hallazgo("alta", "Cajas sin lugar en la estantería",
                     "La matriz ubica cajas en un estante, cuerpo o entrepaño que no existe en la estantería del sistema. "
                     "Quedaron «sin ubicar»: ubíquelas en Estantería → Recorrido digital (o agregue allí el "
                     "estante o el cuerpo que falta).", len(res_plano["sin_lugar"]))
    if a["grafia_deposito"]:
        inf.hallazgo("baja", "Grafía de la ubicación", "«DEPOSITO» sin tilde y «DEPÓSITO» conviven; se unificó.", a["grafia_deposito"])
    for tipo, titulo, nivel in (
        ("estante_inexistente", "UBICACIÓN en un estante que no existe (revisar la digitación)", "alta"),
        ("ubicacion_invalida", "UBICACIÓN que no es una signatura ES-CU-EN", "baja"),
        ("serie_sin_asignar", "Unidades sin categoría del BANTER del equipo (INS.03)", "media"),
        ("serie_sin_subserie", "Unidades en una serie del BANTER sin subserie para su tipo de documento", "baja"),
        ("ubicacion_inferida", "Ubicación inferida desde el código", "baja"),
        ("ubicacion_provisional", "Cajas sin UBICACIÓN, puestas junto a otra caja de su subsección", "media"),
        ("ubicacion_vacia", "Registros sin ubicación física", "media"),
        ("legajo", "Legajo distinto entre columna y ubicación", "media"),
        ("titulo_incompleto", "Títulos incompletos", "media"),
        ("personas_revisar", "Líneas con varias personas", "baja"),
        ("productor", "Productor incompleto", "baja"),
        ("soporte", "Soporte no reconocido", "baja"),
        ("duplicado", "Posibles duplicados", "media"),
        ("fecha_vacia", "Registros sin fecha", "baja"),
    ):
        if a[tipo]:
            inf.hallazgo(nivel, titulo, "Ver panel de Calidad de datos para el detalle por registro.", a[tipo])
    asignadas = inf.creados - a["serie_sin_asignar"]
    inf.hallazgo("info", "Cuadro de clasificación del equipo (INS.03; P06 a P08)",
                 f"Cada unidad va a su subsección (decisión 8.7) y a la serie, subserie y unidad documental del banco "
                 f"terminológico del equipo (INS.03) que corresponde a su tipo de documento: {asignadas} de "
                 f"{inf.creados} unidades quedaron en una categoría del BANTER. Las reglas están en "
                 "datos/reglas_clasificacion.json. Todo queda como «propuesta» hasta que el archivista lo valide.",
                 asignadas)
