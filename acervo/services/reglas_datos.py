"""Reglas de datos de la versión 2 (requisitos v2, secciones 4.4 y 4.5).

Funciones puras, sin acceso a la base, que el importador y la ficha usan:

* Fechas (P16 a P19): AAAA-MM-DD, fechas parciales con la parte conocida, «s. f.»,
  fecha deducida entre corchetes. Las imposibles no se corrigen: el sistema solo
  avisa y propone.
* Folios (P20): recto (R) y vuelto (V); sin letra se entiende recto. La «B» de
  las matrices antiguas se lee como vuelto.
* Personas (P26): una por línea, «Nombre (Rol)». El rol o cargo se guarda tal
  como lo escribió el descriptor, sin estandarizarlo.
* Lugares (P27): una ruta por línea, de lo general a lo particular, separada por «/».
* Temas (P28): el tema y el tipo documental siguen juntos; para el índice se
  separan las entradas por línea, «;» y «,».

Ninguna función cambia el dato original: devuelven el valor normalizado y quien
las llama guarda el original (UnidadDescripcion.valores_originales).
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass

from .normalizar import limpiar_espacios, normalizar

SIN_FECHA = {"sin fecha", "s f", "sf", "s/f", "n d", "nd"}
RE_ANIO = re.compile(r"(?<!\d)(\d{4})(?!\d)")


# ---------------------------------------------------------------------------
# Fechas
# ---------------------------------------------------------------------------
@dataclass
class Fecha:
    texto: str = ""
    inicial: dt.date | None = None
    final: dt.date | None = None
    anio_inicial: int | None = None
    anio_final: int | None = None
    iso_inicial: str = ""
    iso_final: str = ""
    deducida: bool = False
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


def _completa(texto: str, fecha: dt.date, **extra) -> Fecha:
    return Fecha(texto=texto, inicial=fecha, anio_inicial=fecha.year, iso_inicial=fecha.isoformat(), **extra)


def parsear_fecha(valor, rango=(1800, 1980)) -> Fecha:
    """Interpreta una fecha de la matriz. `rango` = años plausibles para el fondo."""
    if valor in (None, ""):
        return Fecha(sin_fecha=True, alerta="Fecha vacía", tipo_alerta="fecha_vacia")
    if isinstance(valor, dt.datetime):
        valor = valor.date()
    if isinstance(valor, dt.date):
        if not _anio_ok(valor.year, rango):
            return Fecha(
                texto=valor.isoformat(),
                alerta=f"Año {valor.year} fuera del rango del fondo ({rango[0]}–{rango[1]})",
                tipo_alerta="fecha_fuera_de_rango",
            )
        return _completa(valor.isoformat(), valor)
    if isinstance(valor, (int, float)):
        a = int(valor)
        if _anio_ok(a, rango):
            return Fecha(texto=str(a), anio_inicial=a, iso_inicial=str(a))
        return Fecha(texto=str(valor), alerta=f"Valor de fecha no reconocido: {valor}", tipo_alerta="fecha_ilegible")

    texto = limpiar_espacios(str(valor))
    t = texto.lower().strip(" .")
    if normalizar(t) in SIN_FECHA or "sin fecha" in normalizar(t) or t in ("s.f", "s. f", "s.f."):
        return Fecha(texto="s. f.", sin_fecha=True)

    # Fecha deducida por el archivista: entre corchetes (P17).
    m = re.fullmatch(r"\[\s*(.+?)\s*\]", t)
    if m:
        f = parsear_fecha(m.group(1), rango)
        f.texto, f.deducida = texto, True
        return f

    # ISO completa o parcial: AAAA-MM-DD, AAAA-MM, AAAA
    m = re.fullmatch(r"(\d{4})(?:-(\d{1,2})(?:-(\d{1,2}))?)?", t)
    if m:
        a = int(m.group(1))
        if not _anio_ok(a, rango):
            return Fecha(texto=texto, alerta=f"Fecha imposible o mal digitada: «{texto}»", tipo_alerta="fecha_ilegible")
        if m.group(3):
            fecha = _fecha_valida(int(m.group(3)), int(m.group(2)), a)
            if fecha:
                return _completa(texto, fecha)
            return Fecha(texto=texto, alerta=f"Fecha imposible o mal digitada: «{texto}»", tipo_alerta="fecha_ilegible")
        if m.group(2):
            mes = int(m.group(2))
            if 1 <= mes <= 12:
                return Fecha(texto=texto, anio_inicial=a, iso_inicial=f"{a:04d}-{mes:02d}")
            return Fecha(texto=texto, alerta=f"Mes imposible: «{texto}»", tipo_alerta="fecha_ilegible")
        return Fecha(texto=texto, anio_inicial=a, iso_inicial=f"{a:04d}")

    # DD/MM/AAAA (o MM/DD/AAAA si el mes no cuadra)
    m = re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", t)
    if m:
        d, mes, a = int(m.group(1)), int(m.group(2)), int(m.group(3))
        fecha = _fecha_valida(d, mes, a)
        if fecha and _anio_ok(a, rango):
            return _completa(texto, fecha)
        invertida = _fecha_valida(mes, d, a)
        if invertida and _anio_ok(a, rango):
            return _completa(
                texto, invertida, alerta=f"«{texto}» parece estar en formato mes/día; se leyó {invertida.isoformat()}",
                tipo_alerta="fecha_formato",
            )

    # Rango: dos fechas separadas por guion con espacio
    partes = re.split(r"\s+-\s*|\s*-\s+", t)
    if len(partes) == 2:
        f1, f2 = parsear_fecha(partes[0], rango), parsear_fecha(partes[1], rango)
        if f1.anio_inicial and f2.anio_inicial:
            return Fecha(
                texto=texto, inicial=f1.inicial, final=f2.inicial or f2.final,
                anio_inicial=f1.anio_inicial, anio_final=f2.anio_inicial,
                iso_inicial=f1.iso_inicial, iso_final=f2.iso_inicial,
            )

    # Último recurso: rescatar el año y avisar
    anios = [int(x) for x in RE_ANIO.findall(t) if _anio_ok(int(x), rango)]
    if anios:
        a1, a2 = min(anios), max(anios)
        return Fecha(
            texto=texto, anio_inicial=a1, anio_final=a2, iso_inicial=str(a1), iso_final=str(a2) if a2 != a1 else "",
            alerta=f"Fecha con formato no estándar «{texto}»; se conservó solo el año", tipo_alerta="fecha_formato",
        )
    return Fecha(texto=texto, alerta=f"Fecha ilegible o fuera de rango: «{texto}»", tipo_alerta="fecha_ilegible")


def fecha_iso_valida(valor: str) -> bool:
    """AAAA, AAAA-MM o AAAA-MM-DD (P16)."""
    m = re.fullmatch(r"(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?", valor or "")
    if not m:
        return False
    if m.group(3):
        return _fecha_valida(int(m.group(3)), int(m.group(2)), int(m.group(1))) is not None
    return not m.group(2) or 1 <= int(m.group(2)) <= 12


def fecha_de_iso(valor: str) -> dt.date | None:
    if valor and len(valor) == 10 and fecha_iso_valida(valor):
        return dt.date.fromisoformat(valor)
    return None


# ---------------------------------------------------------------------------
# Folios
# ---------------------------------------------------------------------------
@dataclass
class Folios:
    inicial: int | None = None
    cara_inicial: str = ""
    final: int | None = None
    cara_final: str = ""
    numero: int | None = None
    texto: str = ""
    alerta: str = ""


_CARA = {"r": "R", "v": "V", "b": "V"}
RE_FOLIOS = re.compile(r"(\d+)\s*([rvb])?(?:\s*[-–]\s*(\d+)\s*([rvb])?)?", re.I)


def parsear_folios(rango, volumen=None) -> Folios:
    """Rango de folios con recto y vuelto (P20). «122B-123» → 122V a 123R."""
    if isinstance(rango, float) and rango.is_integer():
        rango = int(rango)
    texto = limpiar_espacios(rango)
    vol = int(volumen) if isinstance(volumen, (int, float)) and volumen else None
    if not texto:
        return Folios(numero=vol, alerta="Sin rango de folios")
    m = RE_FOLIOS.fullmatch(texto)
    if not m:
        return Folios(numero=vol, texto=texto, alerta=f"Rango de folios no reconocido «{texto}»; se conserva tal cual")
    ini, ci = int(m.group(1)), _CARA.get((m.group(2) or "r").lower(), "R")
    if m.group(3) is None:
        return Folios(ini, ci, ini, ci, 1, f"{ini}{ci}")
    fin, cf = int(m.group(3)), _CARA.get((m.group(4) or "r").lower(), "R")
    if fin < ini:
        return Folios(ini, ci, fin, cf, vol, f"{ini}{ci}-{fin}{cf}", f"Rango de folios invertido «{texto}»")
    n = fin - ini + 1
    alerta = ""
    if vol is not None and abs(n - vol) > 1:
        alerta = f"Volumen ({vol}) no coincide con el rango de folios {texto} ({n} folios)"
    return Folios(ini, ci, fin, cf, n, f"{ini}{ci}-{fin}{cf}", alerta)


# ---------------------------------------------------------------------------
# Personas
# ---------------------------------------------------------------------------
# Raíces de roles y cargos frecuentes. Solo sirven para reconocer dónde termina el
# nombre en «Apellido Nombre, Rol»; el rol se guarda tal como está escrito (P26).
RAICES_ROL = (
    "sindicad", "ofendid", "querellant", "querellad", "denuncian", "denunciad", "solicitant", "testig",
    "declarant", "fiador", "occis", "comprador", "vendedor", "herede", "propietari", "apoderad", "demandant",
    "demandad", "sumariad", "acusad", "victim", "procesad", "reo", "detenid", "agraviad", "lesionad", "herid",
    "menor", "agente", "personero", "tesorer", "alcalde", "secretari", "inspector", "juez", "notari", "perit",
    "alguacil", "comisari", "concejal", "presidente", "gobernador", "jefe", "director", "rector", "maestr",
    "cura", "parroc", "medic", "contratista", "deudor", "acreedor", "arrendad", "arrendatari", "peticionari",
    "remitente", "destinatari", "firmante", "interesad", "implicad", "culpable", "infractor", "contraventor",
    "padre", "madre", "espos", "hij", "vecin", "duen", "otorgante", "beneficiari", "fallecid", "difunt",
    "sindico", "regidor", "escribien", "fiscal", "abogad", "defensor", "curador", "tutor", "albacea",
)


def _es_rol(texto: str) -> bool:
    palabras = normalizar(texto).split()
    return bool(palabras) and len(palabras) <= 5 and palabras[0].startswith(RAICES_ROL)


def _partir_fuera_de_parentesis(texto: str, separador: str = "/") -> list[str]:
    """Parte en `separador` solo fuera de paréntesis: «(Sindicado / Ofendido)» queda entero."""
    piezas, actual, nivel = [], [], 0
    for ch in texto:
        if ch == "(":
            nivel += 1
        elif ch == ")":
            nivel = max(0, nivel - 1)
        if ch == separador and nivel == 0:
            piezas.append("".join(actual))
            actual = []
        else:
            actual.append(ch)
    piezas.append("".join(actual))
    return piezas


def parsear_personas(texto) -> list[dict]:
    """Una persona por línea con la forma «Apellidos, Nombres (Rol)» (P26).

    Acepta las formas de las matrices: «Apellidos, Nombres (Rol)», «Apellido
    Nombre, Rol», separadas por salto de línea, «;» o «/» (la plantilla del equipo
    del 2026-11-23 separa con «/»). El «/» dentro de paréntesis es parte del rol.
    Un rol suelto después de «/» («Pérez, Juan/ Ofendido») se une a la persona
    anterior. No invierte nombres ni estandariza roles. Marca para revisión las
    líneas con varias personas.
    """
    if texto in (None, ""):
        return []
    piezas = [p for linea in re.split(r"[\r\n;]+", str(texto)) for p in _partir_fuera_de_parentesis(linea)]
    salida = []
    for pieza in piezas:
        linea = limpiar_espacios(pieza)
        if not linea:
            continue
        if salida and not salida[-1]["rol"] and _es_rol(linea.strip(" .")):
            previa = salida[-1]
            previa["rol"] = limpiar_espacios(linea.strip(" ."))
            previa["texto"] = f"{previa['nombre']} ({previa['rol']})"
            previa["original"] += f"/ {linea}"
            continue
        nombre, rol = linea, ""
        m = re.fullmatch(r"(.*?)\s*\(([^()]*)\)\s*[.,;]?", linea)
        if m and m.group(1).strip(" ,"):
            nombre, rol = m.group(1).strip(" ,"), limpiar_espacios(m.group(2))
        elif "," in linea:
            cabeza, cola = linea.rsplit(",", 1)
            if cabeza.strip() and _es_rol(cola):
                nombre, rol = cabeza.strip(" ,"), limpiar_espacios(cola)
        nombre = limpiar_espacios(nombre)
        revisar = " y " in f" {normalizar(nombre)} " or not nombre
        salida.append({
            "nombre": nombre, "rol": rol, "texto": f"{nombre} ({rol})" if rol else nombre,
            "original": linea, "revisar": revisar,
        })
    return salida


def personas_texto(personas: list[dict]) -> str:
    return "\n".join(p["texto"] for p in personas)


# ---------------------------------------------------------------------------
# Lugares
# ---------------------------------------------------------------------------
def _tramos(linea: str) -> list[str]:
    return [limpiar_espacios(t) for t in linea.split("/") if limpiar_espacios(t)]


def formato_ruta(tramos: list[str]) -> str:
    """Ruta en la forma del equipo: «El Carmen de Viboral/ La Chapa/ Santo Domingo» (P27)."""
    return "/ ".join(tramos)


def parsear_lugares(texto, lineas_como_ruta: bool = False) -> tuple[list[list[str]], bool]:
    """Rutas de lugares (P27). Devuelve (rutas, se_propuso_ruta).

    Cada línea es una ruta separada por «/». Con `lineas_como_ruta` (matrices
    anteriores a la regla, sin «/»), las líneas de una celda se leen como una sola
    ruta de lo general a lo particular, y quien llama deja una alerta para que
    el equipo la confirme.
    """
    if texto in (None, ""):
        return [], False
    lineas = [limpiar_espacios(x) for x in re.split(r"[\r\n;]+", str(texto)) if limpiar_espacios(x)]
    if not lineas:
        return [], False
    if lineas_como_ruta and len(lineas) > 1 and not any("/" in x for x in lineas):
        return [lineas], True
    return [t for t in (_tramos(x) for x in lineas) if t], False


def lugares_texto(rutas: list[list[str]]) -> str:
    return "\n".join(formato_ruta(r) for r in rutas)


# ---------------------------------------------------------------------------
# Temas
# ---------------------------------------------------------------------------
def entradas_tema(texto) -> list[str]:
    """Entradas del índice de temas: el texto se conserva junto (P28); el índice separa.

    Separa por línea, «;», «,» y «/» (la plantilla del equipo escribe «Etiqueta/ Etiqueta/ Etiqueta»).
    """
    salida, vistos = [], set()
    for p in re.split(r"[\r\n;,/]+", str(texto or "")):
        p = limpiar_espacios(p).strip(" -")
        clave = normalizar(p)
        if len(clave) > 2 and clave not in vistos:
            vistos.add(clave)
            salida.append(p[:1].upper() + p[1:])
    return salida


# ---------------------------------------------------------------------------
# Índices de una unidad
# ---------------------------------------------------------------------------
def clave_ruta(tramos: list[str]) -> str:
    """Clave normalizada de una ruta que conserva los tramos: «el carmen de viboral/vallejuelo»."""
    return "/".join(t for t in (normalizar(x) for x in tramos) if t)


def tramos_de_clave(clave: str) -> list[str]:
    return [t for t in (clave or "").split("/") if t]


def columnas_busqueda(u) -> dict:
    """Columnas normalizadas por campo para la búsqueda avanzada (B-02). Lee solo atributos de la unidad."""
    return {
        "n_titulo": normalizar(u.titulo),
        "n_alcance": normalizar(u.alcance_contenido),
        "n_personas": normalizar(u.nombres),
        "n_lugares": normalizar(u.lugares),
        "n_temas": normalizar(u.temas),
        "n_productor": normalizar(u.productor),
        "n_notas": normalizar(" ".join(x for x in (u.notas, u.nota_archivero) if x)),
        "n_codigo": normalizar(" ".join(x for x in (u.codigo_referencia, u.codigo_anterior, u.codigo_ccd) if x)),
    }


def puntos_de_acceso(unidad) -> list[dict]:
    """Entradas de PuntoAcceso para una unidad (personas, lugares y temas)."""
    salida = []
    for p in parsear_personas(unidad.nombres):
        salida.append({"tipo": "persona", "texto": p["texto"][:500], "nombre": p["nombre"][:500],
                       "rol": p["rol"][:160], "clave": normalizar(p["nombre"])[:500]})
    rutas, _ = parsear_lugares(unidad.lugares)
    for r in rutas:
        ruta = formato_ruta(r)
        salida.append({"tipo": "lugar", "texto": ruta[:500], "nombre": ruta[:500], "rol": "",
                       "clave": clave_ruta(r)[:500]})
    for t in entradas_tema(unidad.temas):
        salida.append({"tipo": "tema", "texto": t[:500], "nombre": t[:500], "rol": "", "clave": normalizar(t)[:500]})
    return [p for p in salida if p["clave"]]
