"""Motor de búsqueda local (requisitos v2, sección 5.2: B-01 a B-08).

Todo se busca sobre texto normalizado (minúsculas, sin tildes ni signos), con
coincidencia por subcadena de cada término, y se ordena en Python. Funciona igual
en SQLite y en PostgreSQL y responde en milisegundos con miles de
registros.

* Búsqueda rápida (B-01): una caja de texto, opcionalmente limitada a un ámbito.
* Búsqueda avanzada (B-02): filas campo + valor combinadas de izquierda a derecha
  con Y / O / NO, sobre las columnas normalizadas por campo (n_titulo, n_personas...).
* Búsqueda por número (B-03): código de referencia, signatura o caja y legajo.
* Resultados paginados con facetas que se suman (B-04, B-05). La consulta entera
  viaja en la URL: el botón Atrás funciona y la búsqueda se puede compartir.

Consulta pública: busca en `texto_publico` y nunca encuentra unidades con datos
sensibles por los campos que se ocultan (personas, alcance y contenido, notas; 4.6).
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from django.db.models import Q, Subquery

from ..models import Nivel, NivelAcceso, PuntoAcceso, UnidadDescripcion
from . import equivalencias
from .normalizar import normalizar, tokens

LIMITE_CANDIDATOS = 3000
POR_PAGINA = 50
MAX_FACETA = 12

# clave: (etiqueta, columna normalizada, se oculta en unidades con datos sensibles)
CAMPOS = {
    "todo": ("Todo", None, False),
    "titulo": ("Título", "n_titulo", False),
    "alcance": ("Alcance y contenido", "n_alcance", True),
    "personas": ("Personas", "n_personas", True),
    "lugares": ("Lugares", "n_lugares", False),
    "temas": ("Temas", "n_temas", False),
    "productor": ("Productor", "n_productor", False),
    "notas": ("Notas", "n_notas", True),
    "codigo": ("Código de referencia", "n_codigo", False),
}
OPERADORES = {"y": "Y", "o": "O", "no": "NO"}
ORDENES = {
    "pertinencia": "Pertinencia", "titulo": "Título", "fecha": "Fecha (más antigua primero)",
    "fecha_desc": "Fecha (más reciente primero)",
}
FACETAS = {
    "f_sub": "Subsección", "f_dec": "Década", "f_tema": "Tema", "f_lugar": "Lugar", "f_persona": "Persona",
    "f_nivel": "Nivel", "f_soporte": "Soporte",
}
RE_SIGNATURA = re.compile(r"^ES(\d+)([A-Z]?)-?CU(\d+)(?:-?EN(\d+))?$", re.I)
UNIDADES = (Nivel.UNIDAD, Nivel.EXPEDIENTE)


# ---------------------------------------------------------------------------
# Compatibilidad: búsqueda simple usada por el intérprete y las pruebas
# ---------------------------------------------------------------------------
@dataclass
class Filtros:
    fondo_id: int | None = None
    subseccion_id: int | None = None
    anio_desde: int | None = None
    anio_hasta: int | None = None
    niveles: list[str] = field(default_factory=list)
    estado: str | None = None
    solo_publicos: bool = False


@dataclass
class Resultado:
    unidad: UnidadDescripcion
    puntaje: float


def descendientes_agrupadores(raiz_id: int) -> list[int]:
    """La raíz y sus descendientes que pueden tener unidades colgando (todo menos unidades simples)."""
    ids, frontera = [raiz_id], [raiz_id]
    while frontera:
        frontera = list(UnidadDescripcion.objects.filter(padre_id__in=frontera).exclude(nivel=Nivel.UNIDAD)
                        .values_list("pk", flat=True))
        ids += frontera
    return ids


def _en_ambito(raiz_id: int) -> Q:
    raiz = UnidadDescripcion.objects.filter(pk=raiz_id).values_list("nivel", flat=True).first()
    if raiz == Nivel.FONDO:
        return Q(fondo_id=raiz_id) | Q(pk=raiz_id)
    ids = descendientes_agrupadores(raiz_id)
    return Q(padre_id__in=ids) | Q(pk__in=ids)


def _puntaje(fila: dict, terminos: list[str], frase: str, publico: bool) -> float:
    """Pertinencia: el título pesa más que los temas, y estos más que personas y lugares."""
    titulo = fila["n_titulo"]
    personas = "" if (publico and fila["datos_sensibles"]) else fila["n_personas"]
    otros = f"{personas} {fila['n_lugares']}"
    p = 0.0
    for t in terminos:
        if t in titulo:
            p += 3.0
            if titulo.startswith(t):
                p += 1.0
        if t in fila["n_temas"]:
            p += 2.0
        if t in otros:
            p += 1.5
        p += 0.5
    if frase and len(terminos) > 1 and frase in fila.get("texto", ""):
        p += 4.0
    if fila["nivel"] in (Nivel.SERIE, Nivel.SUBSERIE):
        p += 1.0
    return p


def buscar(consulta: str, filtros: Filtros | None = None, limite: int = 50) -> tuple[list[Resultado], int, list[str]]:
    """Búsqueda simple: (resultados por pertinencia, total, términos). Conservada para compatibilidad."""
    filtros = filtros or Filtros()
    c = Consulta(q=consulta, desde=filtros.anio_desde, hasta=filtros.anio_hasta,
                 ambito=filtros.subseccion_id or filtros.fondo_id, estado=filtros.estado or "")
    if filtros.niveles:
        c.facetas["f_nivel"] = list(filtros.niveles)
    r = ejecutar(c, publico=filtros.solo_publicos, por_pagina=limite)
    return r.resultados, r.total, r.terminos


def cajas_de(resultados: list[Resultado], maximo: int) -> list[dict]:
    """Agrupa resultados por caja física, en orden de relevancia."""
    vistas: dict[int, dict] = {}
    for r in resultados:
        caja = r.unidad.caja
        if caja is None:
            continue
        if caja.pk not in vistas:
            vistas[caja.pk] = {"caja": caja, "unidades": [], "puntaje": r.puntaje, "estados": set()}
        vistas[caja.pk]["unidades"].append(r.unidad)
        vistas[caja.pk]["estados"].add(r.unidad.estado)
        if r.unidad.es_restringida:
            vistas[caja.pk]["estados"].add("restringido")
    grupos = sorted(vistas.values(), key=lambda g: (-g["puntaje"], -len(g["unidades"])))
    return grupos[:maximo]


# ---------------------------------------------------------------------------
# Consulta completa (B-01 a B-05)
# ---------------------------------------------------------------------------
@dataclass
class Fila:
    campo: str = "todo"
    valor: str = ""
    operador: str = "y"


def _entero(valor) -> int | None:
    try:
        return int(str(valor).strip())
    except (TypeError, ValueError):
        return None


@dataclass
class Consulta:
    q: str = ""
    filas: list[Fila] = field(default_factory=list)
    ambito: int | None = None
    desde: int | None = None
    hasta: int | None = None
    orden: str = "pertinencia"
    facetas: dict[str, list[str]] = field(default_factory=dict)
    dentro: list[str] = field(default_factory=list)
    num: str = ""
    caja: int | None = None
    legajo: str = ""
    sub: int | None = None
    estado: str = ""
    pagina: int = 1
    # Lo que aporta el intérprete de la pregunta (no viaja en la URL)
    terminos_q: list[str] | None = None

    @classmethod
    def desde_get(cls, get) -> "Consulta":
        filas = []
        for c, v, o in zip(get.getlist("c"), get.getlist("v"), get.getlist("o") + ["y"] * len(get.getlist("c"))):
            if v.strip():
                filas.append(Fila(c if c in CAMPOS else "todo", v.strip()[:200], o if o in OPERADORES else "y"))
        facetas = {k: [v for v in get.getlist(k) if v.strip()] for k in FACETAS if get.getlist(k)}
        # Parámetros de la versión anterior del buscador
        ambito = _entero(get.get("ambito")) or _entero(get.get("subseccion")) or _entero(get.get("fondo"))
        if get.get("nivel"):
            facetas.setdefault("f_nivel", []).append(get["nivel"])
        return cls(
            q=get.get("q", "").strip()[:300], filas=filas, ambito=ambito,
            desde=_entero(get.get("desde")), hasta=_entero(get.get("hasta")),
            orden=get.get("orden") if get.get("orden") in ORDENES else "pertinencia",
            facetas={k: v for k, v in facetas.items() if v},
            dentro=[x.strip()[:120] for x in get.getlist("dentro") if x.strip()],
            num=get.get("num", "").strip()[:120], caja=_entero(get.get("caja")), legajo=get.get("legajo", "").strip()[:20],
            sub=_entero(get.get("sub")), estado=get.get("estado", "").strip(),
            pagina=max(1, _entero(get.get("pagina")) or 1),
        )

    def hay_criterios(self) -> bool:
        return bool(self.q or self.filas or self.ambito or self.desde or self.hasta or self.facetas or self.dentro
                    or self.num or self.caja or self.sub or self.legajo or self.estado)

    def terminos(self) -> list[str]:
        """Términos para la pertinencia y el resaltado (no incluye las filas con NO)."""
        salida = list(self.terminos_q if self.terminos_q is not None else tokens(self.q))
        for f in self.filas:
            if f.operador != "no":
                salida += tokens(f.valor)
        for d in self.dentro:
            salida += tokens(d)
        vistos, unicos = set(), []
        for t in salida:
            if t not in vistos:
                vistos.add(t)
                unicos.append(t)
        return unicos


@dataclass
class Respuesta:
    total: int = 0
    pagina: int = 1
    paginas: int = 0
    primero: int = 0
    ultimo: int = 0
    resultados: list[Resultado] = field(default_factory=list)
    facetas: list[dict] = field(default_factory=list)
    terminos: list[str] = field(default_factory=list)
    exacta: UnidadDescripcion | None = None


def _q_texto(campo_texto: str, valor_tokens: list[str]) -> Q:
    q = Q()
    for t in valor_tokens:
        q &= Q(**{f"{campo_texto}__contains": t})
    return q


def _q_fila(f: Fila, publico: bool) -> Q | None:
    terminos = tokens(f.valor)
    if not terminos:
        return None
    _, columna, oculto = CAMPOS[f.campo]
    columna = columna or ("texto_publico" if publico else "texto_busqueda")
    q = equivalencias.ampliar(_q_texto(columna, terminos), f.valor, publico, f.campo)
    if publico and oculto:
        q &= Q(datos_sensibles=False)
    return q


def _q_lugar(tramo: str) -> Q:
    return Q(clave=tramo) | Q(clave__startswith=f"{tramo}/") | Q(clave__endswith=f"/{tramo}") | Q(clave__contains=f"/{tramo}/")


def _filtrar(c: Consulta, publico: bool):
    qs = UnidadDescripcion.objects.all()
    if publico:
        qs = qs.filter(nivel_acceso=NivelAcceso.PUBLICO)
    texto = "texto_publico" if publico else "texto_busqueda"
    terminos_q = c.terminos_q if c.terminos_q is not None else tokens(c.q)
    if terminos_q:
        qs = qs.filter(equivalencias.ampliar(_q_texto(texto, terminos_q), c.q, publico))
    acumulado = None
    for f in c.filas:
        qf = _q_fila(f, publico)
        if qf is None:
            continue
        if acumulado is None:
            acumulado = ~qf if f.operador == "no" else qf
        elif f.operador == "o":
            acumulado = acumulado | qf
        elif f.operador == "no":
            acumulado = acumulado & ~qf
        else:
            acumulado = acumulado & qf
    if acumulado is not None:
        qs = qs.filter(acumulado)
    for d in c.dentro:
        qs = qs.filter(equivalencias.ampliar(_q_texto(texto, tokens(d)), d, publico))
    # Sin palabras (explorar un ámbito, filtrar por caja o por faceta) se listan documentos, no series.
    if not (terminos_q or c.filas or c.dentro or c.num) and not c.facetas.get("f_nivel"):
        qs = qs.filter(nivel__in=UNIDADES)
    if c.ambito:
        qs = qs.filter(_en_ambito(c.ambito))
    if c.desde:
        qs = qs.filter(Q(anio_final__gte=c.desde) | Q(anio_final__isnull=True, anio_inicial__gte=c.desde))
    if c.hasta:
        qs = qs.filter(anio_inicial__lte=c.hasta)
    if c.desde or c.hasta:
        qs = qs.exclude(anio_inicial__isnull=True)
    if c.estado:
        qs = qs.filter(estado=c.estado)
    # Búsqueda por número (B-03)
    if c.num:
        m = RE_SIGNATURA.match(c.num.replace(" ", "").upper())
        if m:
            qs = qs.filter(caja__cuerpo__estante__numero=int(m.group(1)), caja__cuerpo__numero=int(m.group(3)))
            if m.group(2):
                qs = qs.filter(caja__cuerpo__estante__cara=m.group(2))
            if m.group(4):
                qs = qs.filter(caja__entrepano=int(m.group(4)))
        else:
            qs = qs.filter(n_codigo__contains=normalizar(c.num))
    if c.caja:
        qs = qs.filter(caja__numero=c.caja)
    if c.sub:
        qs = qs.filter(caja__subseccion_id=c.sub)
    if c.legajo:
        n = _entero(c.legajo)
        qs = qs.filter(Q(legajo=c.legajo) | Q(legajo=str(n))) if n is not None else qs.filter(legajo=c.legajo)
    # Facetas (B-05): cada etiqueta restringe los resultados
    for valor in c.facetas.get("f_sub", []):
        if _entero(valor):
            qs = qs.filter(_en_ambito(_entero(valor)))
    for valor in c.facetas.get("f_dec", []):
        d = _entero(valor)
        if d is not None:
            qs = qs.filter(anio_inicial__gte=d, anio_inicial__lte=d + 9)
    for valor in c.facetas.get("f_nivel", []):
        qs = qs.filter(nivel=valor)
    for valor in c.facetas.get("f_soporte", []):
        qs = qs.filter(soporte=valor)
    for clave_url, tipo in (("f_tema", "tema"), ("f_persona", "persona")):
        for valor in c.facetas.get(clave_url, []):
            sub = PuntoAcceso.objects.filter(tipo=tipo, clave__in=equivalencias.claves(tipo, valor)).values("unidad_id")
            qs = qs.filter(pk__in=Subquery(sub))
            if publico and tipo == "persona":
                qs = qs.filter(datos_sensibles=False)
    for valor in c.facetas.get("f_lugar", []):
        sub = PuntoAcceso.objects.filter(tipo="lugar").filter(_q_lugar(valor)).values("unidad_id")
        qs = qs.filter(pk__in=Subquery(sub))
    return qs


def mapa_subsecciones() -> dict[int, int]:
    """Para cada descripción agrupadora o compuesta, la subsección a la que pertenece."""
    nodos = dict(UnidadDescripcion.objects.exclude(nivel=Nivel.UNIDAD).values_list("pk", "padre_id"))
    niveles = dict(UnidadDescripcion.objects.exclude(nivel=Nivel.UNIDAD).values_list("pk", "nivel"))
    salida = {}
    for pk in nodos:
        nodo, vistos = pk, set()
        while nodo is not None and nodo not in vistos:
            vistos.add(nodo)
            if niveles.get(nodo) == Nivel.SUBSECCION:
                salida[pk] = nodo
                break
            nodo = nodos.get(nodo)
    return salida


def _facetas(c: Consulta, qs, filas: list[dict], publico: bool) -> list[dict]:
    activas = {k: set(v) for k, v in c.facetas.items()}
    salida = []

    def agregar(clave, conteo: Counter, etiquetas: dict, ordenar_por_etiqueta=False):
        valores = [{"valor": str(v), "etiqueta": etiquetas.get(v, str(v)), "n": n,
                    "activa": str(v) in activas.get(clave, set())}
                   for v, n in conteo.most_common() if v not in (None, "")]
        if ordenar_por_etiqueta:
            valores.sort(key=lambda x: x["etiqueta"])
        if valores:
            salida.append({"clave": clave, "titulo": FACETAS[clave], "valores": valores[:MAX_FACETA],
                           "mas": max(0, len(valores) - MAX_FACETA)})

    subs = mapa_subsecciones()
    conteo_sub = Counter(subs.get(f["padre_id"]) or subs.get(f["pk"]) for f in filas)
    titulos = dict(UnidadDescripcion.objects.filter(pk__in=[k for k in conteo_sub if k]).values_list("pk", "titulo"))
    agregar("f_sub", conteo_sub, titulos)
    agregar("f_dec", Counter(f["anio_inicial"] // 10 * 10 for f in filas if f["anio_inicial"]),
            {d: f"{d}–{d + 9}" for d in range(1500, 2100, 10)}, ordenar_por_etiqueta=True)
    for clave_url, tipo in (("f_tema", "tema"), ("f_persona", "persona")):
        pa = PuntoAcceso.objects.filter(tipo=tipo, unidad__in=qs)
        if publico and tipo == "persona":
            pa = pa.filter(unidad__datos_sensibles=False)
        filas_pa = equivalencias.agrupar(pa, tipo)
        conteo = Counter({x["clave"]: x["n"] for x in filas_pa})
        agregar(clave_url, conteo, {x["clave"]: x["nombre"] for x in filas_pa})
    tramos, nombres = defaultdict(set), {}
    for clave, nombre, unidad in PuntoAcceso.objects.filter(tipo="lugar", unidad__in=qs).values_list(
            "clave", "nombre", "unidad_id"):
        partes_n = [p.strip() for p in nombre.split("/")]
        for i, t in enumerate(clave.split("/")):
            if t:
                tramos[t].add(unidad)
                if i < len(partes_n):
                    nombres.setdefault(t, partes_n[i])
    agregar("f_lugar", Counter({t: len(u) for t, u in tramos.items()}), nombres)
    agregar("f_nivel", Counter(f["nivel"] for f in filas), dict(Nivel.choices))
    agregar("f_soporte", Counter(f["soporte"] for f in filas), {})
    # Las etiquetas activas que ya no aparecen (p. ej. con cero resultados) se muestran igual para poder quitarlas
    return salida


def ejecutar(c: Consulta, publico: bool, por_pagina: int = POR_PAGINA, con_facetas: bool = True) -> Respuesta:
    r = Respuesta(terminos=c.terminos())
    if c.num:
        exacta = UnidadDescripcion.objects.filter(codigo_referencia__iexact=c.num.strip())
        if publico:
            exacta = exacta.filter(nivel_acceso=NivelAcceso.PUBLICO)
        r.exacta = exacta.first()
    qs = _filtrar(c, publico)
    texto = "texto_publico" if publico else "texto_busqueda"
    columnas = ["pk", "nivel", "padre_id", "anio_inicial", "fecha_inicial_iso", "soporte", "n_titulo", "n_temas",
                "n_lugares", "n_personas", "datos_sensibles"]
    if r.terminos:
        columnas.append(texto)
    filas = list(qs.values(*columnas))
    for f in filas:
        f["texto"] = f.pop(texto, "")
    r.total = len(filas)

    frase = " ".join(normalizar(c.q).split()) if c.q else ""
    if c.orden == "titulo":
        filas.sort(key=lambda f: (f["n_titulo"], f["pk"]))
    elif c.orden in ("fecha", "fecha_desc"):
        filas.sort(key=lambda f: (f["anio_inicial"] or 0, f["fecha_inicial_iso"] or "", f["pk"]),
                   reverse=c.orden == "fecha_desc")
        if c.orden == "fecha":
            filas.sort(key=lambda f: f["anio_inicial"] is None)  # sin fecha al final
    elif r.terminos:
        for f in filas:
            f["puntaje"] = _puntaje(f, r.terminos, frase, publico)
        filas.sort(key=lambda f: (-f["puntaje"], f["anio_inicial"] or 9999, f["pk"]))
    else:
        filas.sort(key=lambda f: (f["nivel"] in UNIDADES, f["anio_inicial"] or 9999, f["fecha_inicial_iso"] or "", f["pk"]))

    r.paginas = max(1, math.ceil(r.total / por_pagina)) if r.total else 0
    r.pagina = min(c.pagina, r.paginas) if r.paginas else 1
    inicio = (r.pagina - 1) * por_pagina
    pagina = filas[inicio: inicio + por_pagina]
    objetos = UnidadDescripcion.objects.select_related(
        "caja__cuerpo__estante__deposito", "caja__subseccion", "padre", "fondo").in_bulk([f["pk"] for f in pagina])
    r.resultados = [Resultado(objetos[f["pk"]], f.get("puntaje", 0.0)) for f in pagina if f["pk"] in objetos]
    r.primero = inicio + 1 if pagina else 0
    r.ultimo = inicio + len(pagina)
    if con_facetas and r.total:
        r.facetas = _facetas(c, qs, filas, publico)
    return r
