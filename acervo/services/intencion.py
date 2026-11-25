"""Intérprete de intención por reglas (español), sin modelo de lenguaje.

Convierte "¿dónde están las querellas por tierras de Vallejuelo entre 1910 y 1915?"
en palabras clave + filtros. Es instantáneo y siempre está disponible; el modelo
de lenguaje local (si se activa) solo mejora la extracción, nunca la reemplaza.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from .normalizar import normalizar

RELLENO = {
    "busco", "buscar", "buscame", "necesito", "quiero", "quisiera", "encontrar", "encuentra", "encuentrame",
    "ubicar", "ubica", "ubicame", "localizar", "localiza", "muestrame", "mostrar", "muestra", "dame", "ver",
    "documento", "documentos", "expediente", "expedientes", "archivo", "archivos", "registro", "registros",
    "papeles", "informacion", "algo", "alguno", "alguna", "algunos", "algunas", "todo", "todos", "todas",
    "estan", "esta", "estaba", "hay", "habia", "tienen", "tiene", "tengo", "puedo", "podria", "favor",
    "porfa", "hola", "gracias", "relacionado", "relacionados", "relacionada", "relacionadas", "referente",
    "respecto", "tema", "temas", "ano", "anos", "año", "años", "fecha", "fechas", "caja", "cajas", "estante",
    "cuantos", "cuantas", "cuales", "que", "donde", "quien", "lista", "listar", "listado", "acervo", "fondo",
    "entre", "desde", "hasta", "antes", "despues", "decada", "siglo", "epoca", "periodo",
}

# Palabra de la pregunta -> sigla del fondo o de la subsección (requisitos v2, 4.1):
# un solo fondo, Alcaldía, con las subsecciones Misceláneo, Judicial y Tesorería.
FONDOS_CONOCIDOS = {
    "alcaldia": "alcaldia",
    "alcalde": "alcaldia",
    "miscelaneo": "mis",
    "juzgado": "jud",
    "judicial": "jud",
    "tesoreria": "tes",
    "hacienda": "tes",
}

_ANIO = r"(1[5-9]\d\d|20[0-4]\d)"
_ROMANOS = {"xvi": 16, "xvii": 17, "xviii": 18, "xix": 19, "xx": 20, "xxi": 21}


@dataclass
class Intencion:
    palabras_clave: list[str] = field(default_factory=list)
    anio_desde: int | None = None
    anio_hasta: int | None = None
    fondo: str | None = None
    accion: str = "ubicar"  # ubicar | contar | listar
    motor: str = "reglas"
    respuesta_modelo: str = ""

    def como_dict(self) -> dict:
        return asdict(self)


def interpretar(texto: str) -> Intencion:
    original = texto or ""
    t = normalizar(original)
    it = Intencion()

    if re.search(r"\b(cuantos|cuantas|cantidad|total)\b", t):
        it.accion = "contar"
    elif re.search(r"\b(lista|listar|listado|cuales|todos|todas)\b", t):
        it.accion = "listar"

    # Rangos de años
    m = re.search(rf"\b(?:entre|de|desde)\s+(?:el\s+)?(?:a[nñ]o\s+)?{_ANIO}\s+(?:y|a|al|hasta)\s+(?:el\s+)?{_ANIO}\b", t)
    if m:
        a, b = sorted((int(m.group(1)), int(m.group(2))))
        it.anio_desde, it.anio_hasta = a, b
        t = t.replace(m.group(0), " ")
    m = re.search(rf"\b{_ANIO}\s*(?:-|a)\s*{_ANIO}\b", t)
    if not it.anio_desde and m:
        a, b = sorted((int(m.group(1)), int(m.group(2))))
        it.anio_desde, it.anio_hasta = a, b
        t = t.replace(m.group(0), " ")
    m = re.search(rf"\b(?:antes de|hasta)\s+(?:el\s+)?{_ANIO}\b", t)
    if not it.anio_desde and m:
        it.anio_hasta = int(m.group(1)) - (1 if "antes" in m.group(0) else 0)
        t = t.replace(m.group(0), " ")
    m = re.search(rf"\b(?:despues de|desde)\s+(?:el\s+)?{_ANIO}\b", t)
    if not it.anio_desde and m:
        it.anio_desde = int(m.group(1)) + (1 if "despues" in m.group(0) else 0)
        t = t.replace(m.group(0), " ")
    m = re.search(r"\b(?:decada de(?:l)?|a[nñ]os)\s+(?:(1[5-9])?(\d)0)s?\b", t)
    if not (it.anio_desde or it.anio_hasta) and m:
        siglo = m.group(1) or "19"
        base = int(f"{siglo}{m.group(2)}0")
        it.anio_desde, it.anio_hasta = base, base + 9
        t = t.replace(m.group(0), " ")
    m = re.search(r"\bsiglo\s+(xvi{0,3}|xix|xx|xxi|1[6-9]|2[01])\b", t)
    if not (it.anio_desde or it.anio_hasta) and m:
        s = m.group(1)
        n = _ROMANOS.get(s) or int(s)
        it.anio_desde, it.anio_hasta = (n - 1) * 100 + 1, n * 100
        t = t.replace(m.group(0), " ")
    sueltos = re.findall(rf"\b{_ANIO}\b", t)
    if not (it.anio_desde or it.anio_hasta) and sueltos:
        anios = sorted(int(x) for x in sueltos)
        it.anio_desde, it.anio_hasta = anios[0], anios[-1]
    t = re.sub(rf"\b{_ANIO}\b", " ", t)

    for palabra, fondo in FONDOS_CONOCIDOS.items():
        patron = rf"\b(?:fondo|subseccion|seccion)\s+(?:de\s+(?:la\s+)?|del\s+)?{palabra}\b"
        if re.search(patron, t):
            it.fondo = fondo
            t = re.sub(patron, " ", t)

    from .normalizar import PALABRAS_VACIAS

    claves = []
    for w in t.split():
        if w in RELLENO or w in PALABRAS_VACIAS or len(w) < 3:
            continue
        if w not in claves:
            claves.append(w)
    it.palabras_clave = claves[:8]
    return it
