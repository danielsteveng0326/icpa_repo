"""BANTER (actividad 3.2): banco terminológico de series y tipos documentales.

Decreto 1080 de 2015, art. 2.8.2.5.8, lit. g: bancos terminológicos de tipos, series
y subseries documentales. El sistema PROPONE términos a partir de los datos (las
series del cuadro, los productores autorizados y los tipos documentales con que
empiezan los títulos); quedan en borrador hasta que una persona del equipo escribe
la definición y los valida. Nada se publica como validado sin esa revisión.
"""
from __future__ import annotations

import io
import re
from collections import Counter, defaultdict

from django.db.models import Count
from django.utils import timezone

from ..models import Nivel, Termino, UnidadDescripcion
from . import auditoria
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

    for titulo in UnidadDescripcion.objects.filter(nivel__in=[Nivel.SERIE, Nivel.SUBSERIE]).values_list("titulo", flat=True).distinct():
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
    """Cuántas unidades usan cada término (serie por nombre, productor exacto, tipo documental por inicio del título)."""
    series = dict(UnidadDescripcion.objects.filter(nivel__in=[Nivel.SERIE, Nivel.SUBSERIE]).values("titulo")
                  .annotate(n=Count("hijos")).values_list("titulo", "n"))
    productores = Counter(UnidadDescripcion.objects.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE])
                          .values_list("productor", flat=True))
    tipos = Counter(normalizar(tipo_documental(t)) for t in UnidadDescripcion.objects.filter(
        nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE]).values_list("titulo", flat=True))
    salida = {}
    for t in Termino.objects.filter(tipo__in=Termino.TIPOS_BANTER):
        if t.tipo == Termino.Tipo.SERIE:
            salida[t.pk] = series.get(t.termino, 0)
        elif t.tipo == Termino.Tipo.PRODUCTOR:
            salida[t.pk] = productores.get(t.termino, 0)
        else:
            salida[t.pk] = tipos.get(t.normalizado, 0)
    return salida


def xlsx() -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font

    from ..models import Configuracion
    from .exportador import _estilo_tabla

    cfg = Configuracion.actual()
    wb = Workbook()
    ws = wb.active
    ws.title = "BANTER"
    ws["A1"] = "BANCO TERMINOLÓGICO DE SERIES Y TIPOS DOCUMENTALES (BANTER)"
    ws["A1"].font = Font(bold=True, size=13)
    ws["A2"] = f"{cfg.nombre_institucion} · generado {timezone.localdate().isoformat()} · Decreto 1080 de 2015, art. 2.8.2.5.8, lit. g"
    enc = 4
    cabe = ["TÉRMINO", "CATEGORÍA", "DEFINICIÓN", "VARIANTES (FORMAS NO AUTORIZADAS)", "FUENTE", "N.º UNIDADES", "ESTADO"]
    for i, c in enumerate(cabe, start=1):
        ws.cell(row=enc, column=i, value=c)
    conteo = unidades_por_termino()
    fila = enc + 1
    for t in Termino.objects.filter(tipo__in=Termino.TIPOS_BANTER).order_by("tipo", "termino"):
        valores = [t.termino, t.get_tipo_display(), t.definicion, "; ".join(t.variantes.splitlines()), t.fuente,
                   conteo.get(t.pk, 0), "Validado" if t.validado else "Borrador (sin validar)"]
        for i, v in enumerate(valores, start=1):
            ws.cell(row=fila, column=i, value=v)
        fila += 1
    _estilo_tabla(ws, enc, len(cabe), {"A": 34, "B": 22, "C": 60, "D": 40, "E": 36, "F": 12, "G": 20})
    salida = io.BytesIO()
    wb.save(salida)
    return salida.getvalue()
