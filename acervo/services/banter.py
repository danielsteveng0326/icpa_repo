"""BANTER (actividad 3.2): banco terminológico de series y tipos documentales.

Decreto 1080 de 2015, art. 2.8.2.5.8, lit. g: bancos terminológicos de tipos, series
y subseries documentales.

* El BANTER del equipo (instructivo INS.03) es la fuente: se carga desde el documento
  de Word con `cargar_del_instructivo` y forma el árbol serie › subserie › unidad
  documental, con su definición. Esos términos quedan validados: los validó el equipo.
* El sistema PROPONE además términos a partir de los datos (productores autorizados y
  tipos documentales con que empiezan los títulos); quedan en borrador hasta que una
  persona del equipo escribe la definición y los valida.
"""
from __future__ import annotations

import io
import re
from collections import Counter, defaultdict

from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone

from ..models import Nivel, Termino, UnidadDescripcion
from . import auditoria, instructivos
from .normalizar import limpiar_espacios, normalizar

MINIMO_APARICIONES = 3
RE_CORTE = re.compile(r",|;|\s(?:sobre|por|contra|ante|entre|para|a favor de|de\s+(?:la|el|los|las|un|una))\s", re.I)
RE_NUMERO = re.compile(r"\s+(?:#|n\.?\s*[°º]|no\.?\s+\d|\d).*$", re.I)


def tipo_documental(titulo: str) -> str:
    """Tipo documental con que empieza un título: «Querella de policía, sobre…» → «Querella de policía»."""
    texto = limpiar_espacios(titulo)
    m = RE_CORTE.search(f"{texto} ")
    base = texto[:m.start()] if m else texto
    base = RE_NUMERO.sub("", base).strip(" ,.;:-")
    palabras = base.split()
    if not palabras or len(palabras) > 4:
        return ""
    base = " ".join(palabras)
    return base[:1].upper() + base[1:]


def proponer(usuario="") -> dict:
    """Crea en borrador los términos que faltan. No toca los que ya existen."""
    existentes = set(Termino.objects.values_list("tipo", "normalizado"))
    creados = Counter()

    def crear(tipo, termino, fuente, variantes=()):
        clave = (tipo, normalizar(termino))
        if not clave[1] or clave in existentes:
            return
        Termino.objects.create(tipo=tipo, termino=termino[:200], fuente=fuente[:200], validado=False,
                               variantes="\n".join(sorted(set(variantes)))[:4000])
        existentes.add(clave)
        creados[tipo] += 1

    # Las series y subseries del cuadro que ya están en el árbol del equipo (INS.03) no se proponen otra vez.
    del_equipo = {normalizar(t) for t in Termino.objects.filter(en_arbol()).values_list("termino", flat=True)}
    del_equipo.add(normalizar("Documentos sin serie asignada (revisar)"))
    for titulo in UnidadDescripcion.objects.filter(nivel__in=[Nivel.SERIE, Nivel.SUBSERIE]).values_list("titulo", flat=True).distinct():
        if normalizar(titulo) not in del_equipo:
            crear(Termino.Tipo.SERIE, titulo, "Cuadro de clasificación (serie propuesta por el sistema)")
    for productor in UnidadDescripcion.objects.exclude(productor="").values_list("productor", flat=True).distinct():
        crear(Termino.Tipo.PRODUCTOR, productor, "Forma autorizada del productor (P22)")
    formas = defaultdict(Counter)
    for titulo in UnidadDescripcion.objects.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE]).values_list("titulo", flat=True):
        tipo = tipo_documental(titulo)
        if tipo:
            formas[normalizar(tipo)][tipo] += 1
    for _, conteo in formas.items():
        if sum(conteo.values()) >= MINIMO_APARICIONES:
            termino = conteo.most_common(1)[0][0]
            crear(Termino.Tipo.TIPOLOGIA, termino, "Títulos de las unidades (propuesta del sistema)", conteo.keys())
    if creados:
        auditoria.registrar("banter", f"BANTER: {sum(creados.values())} términos propuestos en borrador",
                            usuario=usuario, datos=dict(creados))
    return dict(creados)


def unidades_por_termino() -> dict[int, int]:
    """Cuántas unidades usan cada término.

    Árbol del equipo: por la ruta serie › subserie › unidad documental del cuadro. Fuera del árbol: serie por
    nombre, productor exacto y tipo documental por el inicio del título.
    """
    por_ruta = conteo_por_ruta()
    series = dict(UnidadDescripcion.objects.filter(nivel__in=[Nivel.SERIE, Nivel.SUBSERIE]).values("titulo")
                  .annotate(n=Count("hijos")).values_list("titulo", "n"))
    productores = Counter(UnidadDescripcion.objects.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE])
                          .values_list("productor", flat=True))
    tipos = Counter(normalizar(tipo_documental(t)) for t in UnidadDescripcion.objects.filter(
        nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE]).values_list("titulo", flat=True))
    salida = {}
    for t in Termino.objects.filter(tipo__in=Termino.TIPOS_BANTER):
        if t.padre_id or t.instrumento_id:
            salida[t.pk] = por_ruta.get(t.normalizado, 0)
        elif t.tipo == Termino.Tipo.SERIE:
            salida[t.pk] = series.get(t.termino, 0)
        elif t.tipo == Termino.Tipo.PRODUCTOR:
            salida[t.pk] = productores.get(t.termino, 0)
        else:
            salida[t.pk] = tipos.get(t.normalizado, 0)
    return salida


# ---------------------------------------------------------------------------
# BANTER del equipo (INS.03): árbol serie › subserie › unidad documental
# ---------------------------------------------------------------------------
def en_arbol():
    """Términos del árbol del equipo: los que vienen de un instructivo o cuelgan de otro término."""
    return Q(instrumento__isnull=False) | Q(padre__isnull=False)


def claves_de(serie: str, subserie: str = "", tipo: str = "") -> list[str]:
    """Claves de ruta del BANTER para una unidad, de la más específica a la más general.

    El cuadro no repite una subserie que se llama igual que su serie («BOLETINES › BOLETINES»): la unidad
    cuelga de la serie y aquí se busca también con la subserie repetida.
    """
    sub = subserie or serie
    claves = []
    if tipo:
        claves.append(Termino.clave_ruta(serie, sub, tipo))
    claves.append(Termino.clave_ruta(serie, sub))
    claves.append(Termino.clave_ruta(serie))
    return list(dict.fromkeys(claves))


def ruta_de(unidad) -> tuple[str, str, str] | None:
    """(serie, subserie, unidad documental) de una unidad según su lugar en el cuadro, o None."""
    padre = unidad.padre
    if padre is None:
        return None
    if padre.nivel == Nivel.SUBSERIE and padre.padre_id:
        return padre.padre.titulo, padre.titulo, unidad.tipo_documental
    if padre.nivel == Nivel.SERIE:
        return padre.titulo, "", unidad.tipo_documental
    return None


def conteo_por_ruta() -> Counter:
    """Unidades por clave de ruta del BANTER (cada unidad cuenta en su unidad documental, subserie y serie)."""
    c = Counter()
    filas = UnidadDescripcion.objects.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE]).values_list(
        "padre__nivel", "padre__titulo", "padre__padre__titulo", "tipo_documental")
    for nivel, titulo, titulo_padre, tipo in filas:
        if nivel == Nivel.SUBSERIE:
            serie, sub = titulo_padre or "", titulo
        elif nivel == Nivel.SERIE:
            serie, sub = titulo, ""
        else:
            continue
        for k in claves_de(serie, sub, tipo):
            c[k] += 1
    return c


def arbol() -> list[dict]:
    """Árbol del equipo en orden de lectura: [{termino, nivel (0 serie, 1 subserie, 2 unidad), hoja, unidades}]."""
    terminos = list(Termino.objects.filter(tipo__in=[Termino.Tipo.SERIE, Termino.Tipo.TIPOLOGIA])
                    .filter(en_arbol()).select_related("instrumento"))
    hijos: dict = {}
    for t in terminos:
        hijos.setdefault(t.padre_id, []).append(t)
    for lista in hijos.values():
        lista.sort(key=lambda t: (not t.activo, t.orden or 9999, t.termino))
    conteo = conteo_por_ruta()
    salida = []

    def recorrer(padre_id, nivel):
        for t in hijos.get(padre_id, []):
            salida.append({"t": t, "nivel": nivel, "hoja": t.pk not in hijos, "unidades": conteo.get(t.normalizado, 0)})
            recorrer(t.pk, nivel + 1)

    recorrer(None, 0)
    return salida


def _termino_equipo(tipo, nombre, padre, no, definicion, instrumento, fuente, vistos, resumen) -> Termino:
    partes = (padre.partes if padre else []) + [nombre]
    t = Termino.objects.filter(tipo=tipo, normalizado=Termino.clave_ruta(*partes)[:200]).first()
    nuevo = t is None
    if nuevo:
        t = Termino(tipo=tipo)
    antes = (t.termino, t.padre_id, t.definicion, t.validado, t.activo, t.orden, t.fuente, t.instrumento_id)
    t.termino, t.padre = nombre[:200], padre
    if definicion:
        t.definicion = definicion
    if t.pk not in vistos:
        t.orden = no
    t.validado, t.activo = True, True
    t.fuente, t.instrumento = fuente[:200], instrumento
    if nuevo:
        resumen["creados"] += 1
    elif antes != (t.termino, t.padre_id, t.definicion, t.validado, t.activo, t.orden, t.fuente, t.instrumento_id):
        resumen["actualizados"] += 1 if t.pk not in vistos else 0
    t.save()
    vistos.add(t.pk)
    return t


def cargar_del_instructivo(version, usuario="") -> dict:
    """Crea o actualiza el árbol del BANTER del equipo desde una versión del instructivo (INS.03).

    Los términos del equipo quedan validados, con su definición y la fuente («INS.03 v1»). Los que estaban en
    una versión anterior y ya no aparecen se desactivan (no se borran). Los que propuso el sistema siguen en
    borrador. La TCA (INS.05) se aplica sobre este árbol: si cambia, conviene volver a cargarla.
    """
    ins = instructivos.leer(version.archivo.path)
    if ins.tipo != "banter":
        raise ValueError("El documento no tiene la tabla del BANTER (No · Serie · Subserie · Unidad documental · "
                         "Definición).")
    instrumento = version.instrumento
    fecha = f" ({version.fecha_documento.isoformat()[:7]})" if version.fecha_documento else ""
    fuente = f"{instrumento.codigo} v{version.numero}{fecha} · {instrumento.nombre}"
    resumen = {"filas": len(ins.filas), "creados": 0, "actualizados": 0, "retirados": [], "avisos": list(ins.avisos),
               "version": str(version)}
    if ins.codigo and ins.codigo != instrumento.codigo:
        resumen["avisos"].append(f"El documento dice «{ins.codigo}» y el instrumento es {instrumento.codigo}.")
    vistos: set = set()
    with transaction.atomic():
        for fila in ins.filas:
            no = int(fila["no"]) if str(fila["no"]).isdigit() else 0
            niveles = [(Termino.Tipo.SERIE, fila["serie"]), (Termino.Tipo.SERIE, fila.get("subserie", "")),
                       (Termino.Tipo.TIPOLOGIA, fila.get("unidad", ""))]
            niveles = [(tipo, nombre) for tipo, nombre in niveles if nombre]
            padre = None
            for i, (tipo, nombre) in enumerate(niveles):
                hoja = i == len(niveles) - 1
                padre = _termino_equipo(tipo, nombre, padre, no, fila.get("definicion", "") if hoja else "",
                                        instrumento, fuente, vistos, resumen)
        retirados = Termino.objects.filter(instrumento=instrumento, activo=True).exclude(pk__in=vistos)
        resumen["retirados"] = [t.ruta for t in retirados]
        retirados.update(activo=False)
        auditoria.registrar(
            "banter", f"BANTER del equipo cargado desde {version}: {resumen['creados']} términos nuevos, "
                      f"{resumen['actualizados']} actualizados, {len(resumen['retirados'])} retirados",
            usuario=usuario, objeto=version, datos=resumen)
    return resumen


def xlsx() -> bytes:
    """BANTER en Excel: el árbol del equipo con las columnas del instructivo y, aparte, los demás términos."""
    from openpyxl import Workbook
    from openpyxl.styles import Font

    from ..models import Configuracion
    from .exportador import _estilo_tabla
    from .tca import ETIQUETA

    cfg = Configuracion.actual()
    wb = Workbook()
    ws = wb.active
    ws.title = "BANTER"
    ws["A1"] = "BANCO TERMINOLÓGICO DE SERIES Y TIPOS DOCUMENTALES (BANTER)"
    ws["A1"].font = Font(bold=True, size=13)
    filas = arbol()
    fuentes = sorted({f["t"].fuente.split(" · ")[0] for f in filas if f["t"].fuente and f["t"].activo})
    ws["A2"] = (f"{cfg.nombre_institucion} · generado {timezone.localdate().isoformat()} · Decreto 1080 de 2015, "
                f"art. 2.8.2.5.8, lit. g" + (f" · fuente: {', '.join(fuentes)}" if fuentes else ""))
    enc = 4
    cabe = ["No", "SERIE DOCUMENTAL", "SUBSERIE DOCUMENTAL", "UNIDAD DOCUMENTAL", "DEFINICIÓN", "ACCESO (TCA)",
            "N.º UNIDADES"]
    for i, c in enumerate(cabe, start=1):
        ws.cell(row=enc, column=i, value=c)
    fila = enc + 1
    for f in filas:
        t = f["t"]
        if not f["hoja"] or not t.activo:
            continue
        partes = t.partes + ["", "", ""]
        serie, sub, unidad = partes[0], partes[1], partes[2]
        valores = [t.orden or "", serie, sub, unidad, t.definicion, ETIQUETA.get(t.acceso, "") if t.acceso else "",
                   f["unidades"]]
        for i, v in enumerate(valores, start=1):
            ws.cell(row=fila, column=i, value=v)
        fila += 1
    _estilo_tabla(ws, enc, len(cabe), {"A": 6, "B": 28, "C": 32, "D": 34, "E": 70, "F": 14, "G": 12})

    otros = wb.create_sheet("Otros términos")
    cabe2 = ["TÉRMINO", "CATEGORÍA", "DEFINICIÓN", "VARIANTES (FORMAS NO AUTORIZADAS)", "FUENTE", "N.º UNIDADES",
             "ESTADO"]
    for i, c in enumerate(cabe2, start=1):
        otros.cell(row=1, column=i, value=c)
    conteo = unidades_por_termino()
    fila = 2
    for t in Termino.objects.filter(tipo__in=Termino.TIPOS_BANTER).exclude(en_arbol()).order_by("tipo", "termino"):
        valores = [t.termino, t.get_tipo_display(), t.definicion, "; ".join(t.variantes.splitlines()), t.fuente,
                   conteo.get(t.pk, 0), "Validado" if t.validado else "Borrador (sin validar)"]
        for i, v in enumerate(valores, start=1):
            otros.cell(row=fila, column=i, value=v)
        fila += 1
    _estilo_tabla(otros, 1, len(cabe2), {"A": 34, "B": 22, "C": 60, "D": 40, "E": 36, "F": 12, "G": 20})
    salida = io.BytesIO()
    wb.save(salida)
    return salida.getvalue()
