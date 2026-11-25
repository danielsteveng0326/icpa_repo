"""Vistas del buscador, los índices y «mi lista» (requisitos v2, sección 5.2: B-01 a B-08)."""
from __future__ import annotations

import copy
from collections import defaultdict

from django.contrib import messages
from django.db.models import Count, Min
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Configuracion, Estado, Nivel, NivelAcceso, PuntoAcceso, UnidadDescripcion
from .services import busqueda, exportador, ia, led
from .services.busqueda import CAMPOS, FACETAS, OPERADORES, ORDENES, Consulta
from .services.normalizar import tokens
from .services.reglas_datos import tramos_de_clave
from .views import _describe, _mapa_estanteria, _nodo_por_clave, _puede_iluminar, _resumen_respuesta, consulta

CLAVE_LISTA = "mi_lista"
MAX_LISTA = 300


# ---------------------------------------------------------------------------
# Utilidades de URL: la consulta completa viaja en la dirección (B-05)
# ---------------------------------------------------------------------------
def _url(get, **cambios) -> str:
    q = get.copy()
    q.pop("pagina", None)
    for clave, valor in cambios.items():
        if valor is None:
            q.pop(clave, None)
        else:
            q[clave] = valor
    texto = q.urlencode()
    return f"{reverse('acervo:buscar')}?{texto}" if texto else reverse("acervo:buscar")


def _url_sin(get, clave: str, valor: str | None = None) -> str:
    q = get.copy()
    q.pop("pagina", None)
    if valor is None:
        q.pop(clave, None)
    else:
        valores = q.getlist(clave)
        if valor in valores:
            valores.remove(valor)
        q.setlist(clave, valores)
    return f"{reverse('acervo:buscar')}?{q.urlencode()}"


def _url_sin_fila(get, indice: int) -> str:
    q = get.copy()
    q.pop("pagina", None)
    cs, vs, os_ = q.getlist("c"), q.getlist("v"), q.getlist("o")
    vivos = [i for i, v in enumerate(vs) if v.strip()]
    if indice < len(vivos):
        i = vivos[indice]
        for lista in (cs, vs, os_):
            if i < len(lista):
                lista.pop(i)
    q.setlist("c", cs)
    q.setlist("v", vs)
    q.setlist("o", os_)
    return f"{reverse('acervo:buscar')}?{q.urlencode()}"


def _url_con(get, clave: str, valor: str) -> str:
    q = get.copy()
    q.pop("pagina", None)
    if valor not in q.getlist(clave):
        q.appendlist(clave, valor)
    return f"{reverse('acervo:buscar')}?{q.urlencode()}"


def _parametros(get, excluir=("pagina",)) -> list[tuple[str, str]]:
    return [(k, v) for k in get for v in get.getlist(k) if k not in excluir]


def opciones_ambito() -> list[tuple[int, str]]:
    """Fondo, sección y subsecciones para limitar la búsqueda (B-01, B-02)."""
    sangria = {Nivel.FONDO: "", Nivel.SECCION: "— ", Nivel.SUBSECCION: "— — "}
    nodos = UnidadDescripcion.objects.filter(nivel__in=list(sangria)).order_by("fondo_id", "orden", "id")
    orden = {Nivel.FONDO: 0, Nivel.SECCION: 1, Nivel.SUBSECCION: 2}
    nodos = sorted(nodos, key=lambda n: (n.fondo_id or n.pk, orden[n.nivel], n.orden, n.pk))
    return [(n.pk, f"{sangria[n.nivel]}{'Fondo ' if n.nivel == Nivel.FONDO else ''}{n.titulo}") for n in nodos]


def _etiqueta_faceta(clave: str, valor: str) -> str:
    if clave == "f_sub" or clave == "ambito":
        return UnidadDescripcion.objects.filter(pk=busqueda._entero(valor)).values_list("titulo", flat=True).first() or valor
    if clave == "f_dec" and valor.isdigit():
        return f"{valor}–{int(valor) + 9}"
    if clave == "f_nivel":
        return dict(Nivel.choices).get(valor, valor)
    if clave in ("f_tema", "f_persona"):
        tipo = "tema" if clave == "f_tema" else "persona"
        return PuntoAcceso.objects.filter(tipo=tipo, clave=valor).values_list("nombre", flat=True).first() or valor
    if clave == "f_lugar":
        for nombre, clave_pa in PuntoAcceso.objects.filter(tipo="lugar", clave__contains=valor).values_list("nombre", "clave")[:20]:
            tramos, partes = tramos_de_clave(clave_pa), [p.strip() for p in nombre.split("/")]
            if valor in tramos and len(partes) == len(tramos):
                return partes[tramos.index(valor)]
        return valor
    return valor


def _chips(c: Consulta, get) -> list[dict]:
    """Etiquetas de todo lo que restringe la búsqueda; cada una se quita con una «x» (B-05)."""
    chips = []
    for i, f in enumerate(c.filas):
        prefijo = "" if i == 0 and f.operador != "no" else f"{OPERADORES[f.operador]} "
        chips.append({"texto": f"{prefijo}{CAMPOS[f.campo][0]}: «{f.valor}»", "quitar": _url_sin_fila(get, i)})
    if c.ambito:
        chips.append({"texto": f"En: {_etiqueta_faceta('ambito', str(c.ambito))}", "quitar": _url_sin(get, "ambito")})
    if c.desde:
        chips.append({"texto": f"Desde {c.desde}", "quitar": _url_sin(get, "desde")})
    if c.hasta:
        chips.append({"texto": f"Hasta {c.hasta}", "quitar": _url_sin(get, "hasta")})
    for clave, valores in c.facetas.items():
        for v in valores:
            chips.append({"texto": f"{FACETAS[clave]}: {_etiqueta_faceta(clave, v)}", "quitar": _url_sin(get, clave, v)})
    for d in c.dentro:
        chips.append({"texto": f"Dentro: «{d}»", "quitar": _url_sin(get, "dentro", d)})
    if c.num:
        chips.append({"texto": f"Número: {c.num}", "quitar": _url_sin(get, "num")})
    if c.sub:
        chips.append({"texto": f"Cajas de {_etiqueta_faceta('ambito', str(c.sub))}", "quitar": _url_sin(get, "sub")})
    if c.caja:
        chips.append({"texto": f"Caja {c.caja}", "quitar": _url_sin(get, "caja")})
    if c.legajo:
        chips.append({"texto": f"Legajo {c.legajo}", "quitar": _url_sin(get, "legajo")})
    if c.estado:
        chips.append({"texto": f"Estado: {dict(Estado.choices).get(c.estado, c.estado)}", "quitar": _url_sin(get, "estado")})
    return chips


def _paginacion(r: busqueda.Respuesta, get) -> list[dict]:
    if r.paginas <= 1:
        return []
    numeros = sorted({1, r.paginas, *range(max(1, r.pagina - 2), min(r.paginas, r.pagina + 2) + 1)})
    salida, anterior = [], 0
    for n in numeros:
        if n - anterior > 1:
            salida.append({"hueco": True})
        q = get.copy()
        q["pagina"] = str(n)
        salida.append({"n": n, "url": f"?{q.urlencode()}", "actual": n == r.pagina})
        anterior = n
    return salida


def _lista(request) -> list[int]:
    return [int(x) for x in request.session.get(CLAVE_LISTA, []) if str(x).isdigit()]


# ---------------------------------------------------------------------------
# Buscar (B-01, B-04, B-05)
# ---------------------------------------------------------------------------
@consulta
def buscar(request):
    cfg = Configuracion.actual()
    get = request.GET
    c = Consulta.desde_get(get)
    publico = not _describe(request)
    modo_natural = get.get("modo") != "exacto"
    intencion, meta = None, {"motor": "directo", "ms": 0, "error": ""}
    efectiva = c
    if c.q and modo_natural:
        intencion, meta = ia.interpretar_pregunta(c.q, cfg)
        efectiva = copy.deepcopy(c)
        efectiva.terminos_q = [t for palabra in intencion.palabras_clave for t in tokens(palabra)]
        if c.desde is None and c.hasta is None:
            efectiva.desde, efectiva.hasta = intencion.anio_desde, intencion.anio_hasta
        if not c.ambito:
            nodo = _nodo_por_clave(intencion.fondo)
            efectiva.ambito = nodo.pk if nodo else None

    respuesta = busqueda.Respuesta()
    if c.hay_criterios():
        respuesta = busqueda.ejecutar(efectiva, publico)
        # Si el intérprete fue demasiado estricto, se repite con la pregunta literal.
        if respuesta.total == 0 and intencion is not None:
            respuesta = busqueda.ejecutar(c, publico)
            intencion = None
        if respuesta.exacta is not None and c.num and not (c.q or c.filas):
            return redirect(respuesta.exacta)

    grupos = busqueda.cajas_de(respuesta.resultados, cfg.led_max_cajas)
    estado_led = None
    guiar = get.get("luz", "1") == "1"
    if c.q and grupos and guiar and cfg.led_driver != "desactivado":
        if _puede_iluminar(request):
            estado_led = led.iluminar(cfg, grupos, mensaje=c.q[:120])
        else:
            # El público ve la caja señalada en su pantalla aunque no pueda encender la estantería.
            estado_led = led.vista_previa(cfg, grupos, mensaje=c.q[:120])
    if c.q:
        anteriores = request.session.get("ultimas_busquedas", [])
        request.session["ultimas_busquedas"] = ([c.q] + [x for x in anteriores if x != c.q])[:8]

    for faceta in respuesta.facetas:
        for v in faceta["valores"]:
            v["url"] = _url_sin(get, faceta["clave"], v["valor"]) if v["activa"] else _url_con(get, faceta["clave"], v["valor"])
    return render(request, "acervo/buscar.html", {
        "q": c.q, "c": c, "r": respuesta, "resultados": respuesta.resultados, "total": respuesta.total,
        "terminos": respuesta.terminos, "grupos": grupos, "intencion": intencion, "meta": meta,
        "respuesta": _resumen_respuesta(intencion, respuesta.total, grupos) if c.q else "",
        "chips": _chips(c, get), "paginacion": _paginacion(respuesta, get),
        "parametros": _parametros(get), "parametros_sin_orden": _parametros(get, ("pagina", "orden")),
        "ordenes": ORDENES, "ambitos": opciones_ambito(), "en_lista": set(_lista(request)),
        "estado_led": estado_led, "puede_iluminar": _puede_iluminar(request),
        "estantes": _mapa_estanteria(resaltar={g["caja"].pk for g in grupos}),
        "modo_natural": modo_natural, "guiar": guiar, "publico": publico, "volver": request.get_full_path(),
        "buscado": c.hay_criterios(),
    })


@consulta
def buscar_avanzada(request):
    """Búsqueda avanzada por campos con Y / O / NO (B-02) y por número (B-03)."""
    c = Consulta.desde_get(request.GET)
    filas = list(c.filas) + [busqueda.Fila() for _ in range(max(3 - len(c.filas), 1))]
    return render(request, "acervo/buscar_avanzada.html", {
        "c": c, "filas": filas, "campos": [(k, v[0]) for k, v in CAMPOS.items()], "operadores": OPERADORES,
        "ordenes": ORDENES, "ambitos": opciones_ambito(),
        "subsecciones": UnidadDescripcion.objects.filter(nivel=Nivel.SUBSECCION).order_by("orden"),
    })


# ---------------------------------------------------------------------------
# Índices (B-08)
# ---------------------------------------------------------------------------
TIPOS_INDICE = {"personas": ("persona", "Personas", "f_persona"), "lugares": ("lugar", "Lugares", "f_lugar"),
                "temas": ("tema", "Temas", "f_tema")}


def _puntos_visibles(tipo: str, publico: bool):
    qs = PuntoAcceso.objects.filter(tipo=tipo)
    if publico:
        qs = qs.filter(unidad__nivel_acceso=NivelAcceso.PUBLICO)
        if tipo == "persona":
            qs = qs.filter(unidad__datos_sensibles=False)
    return qs


@consulta
def indices(request, tipo="personas"):
    if tipo not in TIPOS_INDICE:
        tipo = "personas"
    clave_pa, titulo, faceta = TIPOS_INDICE[tipo]
    publico = not _describe(request)
    base = _puntos_visibles(clave_pa, publico)
    contexto = {"tipo": tipo, "titulo": titulo, "tipos": TIPOS_INDICE, "faceta": faceta}
    if tipo == "lugares":
        contexto["arbol"] = _arbol_lugares(base)
        return render(request, "acervo/indices.html", contexto)
    letras = sorted({c[:1] for c in base.values_list("clave", flat=True).distinct() if c[:1].isalpha()})
    letra = request.GET.get("letra", "").lower()[:1] or (letras[0] if letras else "")
    entradas = list(base.filter(clave__startswith=letra).values("clave").annotate(
        n=Count("unidad", distinct=True), nombre=Min("nombre")).order_by("clave"))
    if tipo == "personas":
        roles = defaultdict(set)
        for clave, rol in base.filter(clave__startswith=letra).exclude(rol="").values_list("clave", "rol"):
            roles[clave].add(rol)
        for e in entradas:
            e["roles"] = ", ".join(sorted(roles.get(e["clave"], []))[:6])
    for e in entradas:
        e["url"] = f"{reverse('acervo:buscar')}?{faceta}={e['clave']}"
    contexto.update({"letras": letras, "letra": letra, "entradas": entradas,
                     "total": base.values("clave").distinct().count()})
    return render(request, "acervo/indices.html", contexto)


def _arbol_lugares(puntos) -> list[dict]:
    """Árbol geográfico a partir de las rutas «general/ particular» (P27), con conteo de unidades por tramo."""
    raiz: dict = {}
    for clave, nombre, unidad in puntos.values_list("clave", "nombre", "unidad_id"):
        tramos = tramos_de_clave(clave)
        partes = [p.strip() for p in nombre.split("/")]
        nivel = raiz
        for i, t in enumerate(tramos):
            nodo = nivel.setdefault(t, {"clave": t, "nombre": partes[i] if i < len(partes) else t, "unidades": set(), "hijos": {}})
            nodo["unidades"].add(unidad)
            nivel = nodo["hijos"]

    def convertir(nivel: dict) -> list[dict]:
        salida = []
        for nodo in sorted(nivel.values(), key=lambda x: x["clave"]):
            salida.append({"nombre": nodo["nombre"], "n": len(nodo["unidades"]), "hijos": convertir(nodo["hijos"]),
                           "url": f"{reverse('acervo:buscar')}?f_lugar={nodo['clave']}"})
        return salida

    return convertir(raiz)


# ---------------------------------------------------------------------------
# Mi lista (B-06): selección para preparar una consulta en sala
# ---------------------------------------------------------------------------
def _volver(request, defecto="acervo:mi_lista"):
    destino = request.POST.get("volver", "")
    return redirect(destino if destino.startswith("/") and not destino.startswith("//") else defecto)


@require_POST
@consulta
def mi_lista_agregar(request):
    lista = _lista(request)
    nuevos = [int(x) for x in request.POST.getlist("unidad") if x.isdigit()]
    visibles = UnidadDescripcion.objects.filter(pk__in=nuevos)
    if not _describe(request):
        visibles = visibles.filter(nivel_acceso=NivelAcceso.PUBLICO)
    agregados = [pk for pk in nuevos if pk in set(visibles.values_list("pk", flat=True)) and pk not in lista]
    request.session[CLAVE_LISTA] = (lista + agregados)[:MAX_LISTA]
    if agregados:
        messages.success(request, f"{len(agregados)} documento{'s' if len(agregados) != 1 else ''} agregado"
                                  f"{'s' if len(agregados) != 1 else ''} a mi lista.")
    else:
        messages.info(request, "No se agregó nada: marque los documentos o ya estaban en la lista.")
    return _volver(request)


@require_POST
@consulta
def mi_lista_quitar(request):
    quitar = {int(x) for x in request.POST.getlist("unidad") if x.isdigit()}
    request.session[CLAVE_LISTA] = [pk for pk in _lista(request) if pk not in quitar]
    return _volver(request)


@require_POST
@consulta
def mi_lista_vaciar(request):
    request.session[CLAVE_LISTA] = []
    messages.info(request, "Mi lista quedó vacía.")
    return _volver(request)


def _unidades_lista(request):
    ids = _lista(request)
    qs = UnidadDescripcion.objects.filter(pk__in=ids).select_related(
        "caja__cuerpo__estante__deposito", "caja__subseccion", "padre")
    if not _describe(request):
        qs = qs.filter(nivel_acceso=NivelAcceso.PUBLICO)
    posicion = {pk: i for i, pk in enumerate(ids)}
    return sorted(qs, key=lambda u: posicion.get(u.pk, 0))


@consulta
def mi_lista(request):
    unidades = _unidades_lista(request)
    grupos = defaultdict(list)
    for u in unidades:
        grupos[u.caja].append(u)
    por_caja = sorted(grupos.items(), key=lambda x: (x[0] is None, x[0].signatura if x[0] else "", x[0].numero if x[0] else 0))
    return render(request, "acervo/mi_lista.html", {
        "unidades": unidades, "por_caja": por_caja, "hoy": timezone.localdate(),
        "cajas_ids": [c.pk for c, _ in por_caja if c is not None], "puede_iluminar": _puede_iluminar(request),
        "publico": not _describe(request),
    })


@consulta
def mi_lista_csv(request):
    datos = exportador.csv_unidades(_unidades_lista(request), publico=not _describe(request))
    r = HttpResponse(datos, content_type="text/csv; charset=utf-8")
    r["Content-Disposition"] = f'attachment; filename="mi_lista_{timezone.localdate().isoformat()}.csv"'
    return r


def cuenta_lista(request) -> int:
    return len(request.session.get(CLAVE_LISTA, [])) if hasattr(request, "session") else 0

