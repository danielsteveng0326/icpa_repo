from __future__ import annotations

import functools
import tempfile
import threading
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.core.cache import cache
from django.db import transaction
from django.db.models import Count, ProtectedError, Q
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import forms as F
from .models import (Caja, Configuracion, Consulta, Deposito, Estado, Estante, EventoAuditoria, LoteImportacion,
                     Nivel, NivelAcceso, ObjetoDigital, UnidadDescripcion)
from .services import auditoria, busqueda, estadisticas, exportador, ia, led, plano, respaldo
from .services.importador import importar_matriz
from .services.intencion import FONDOS_CONOCIDOS

MAX_INTENTOS = 5


# ---------------------------------------------------------------------------
# Permisos: un único perfil administrador + consulta pública de solo lectura
# ---------------------------------------------------------------------------
def _es_admin(request) -> bool:
    return request.user.is_authenticated and request.user.is_superuser


def requiere_admin(vista):
    @functools.wraps(vista)
    def envoltura(request, *a, **kw):
        if not _es_admin(request):
            messages.info(request, "Esta sección requiere iniciar sesión como administrador.")
            return redirect(f"{reverse('acervo:ingresar')}?next={request.get_full_path()}")
        return vista(request, *a, **kw)

    return envoltura


def consulta(vista):
    @functools.wraps(vista)
    def envoltura(request, *a, **kw):
        if not _es_admin(request) and not Configuracion.actual().consulta_publica:
            return redirect(f"{reverse('acervo:ingresar')}?next={request.get_full_path()}")
        return vista(request, *a, **kw)

    return envoltura


def _puede_iluminar(request) -> bool:
    return _es_admin(request) or Configuracion.actual().led_en_consulta_publica


def _ip(request) -> str:
    return request.META.get("REMOTE_ADDR", "local")


# ---------------------------------------------------------------------------
# Instalación y sesión
# ---------------------------------------------------------------------------
def instalacion(request):
    User = get_user_model()
    if User.objects.filter(is_superuser=True).exists():
        return redirect("acervo:inicio")
    form = F.InstalacionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            cfg = Configuracion.actual()
            cfg.nombre_institucion = form.cleaned_data["institucion"]
            cfg.save()
            usuario = User.objects.create_superuser(form.cleaned_data["usuario"], "", form.cleaned_data["clave"])
            auditoria.registrar("instalacion", "Sistema instalado y administrador creado", usuario=usuario)
        if form.cleaned_data.get("cargar_demo"):
            matriz = Path(settings.BASE_DIR) / "datos" / "matriz_fondo_alcaldia.xlsx"
            if matriz.exists():
                inf = importar_matriz(matriz, usuario=usuario)
                messages.success(request, f"Se cargaron {inf.creados} unidades documentales del {inf.fondo}.")
        login(request, usuario)
        return redirect("acervo:inicio")
    return render(request, "acervo/instalacion.html", {"form": form})


def ingresar(request):
    clave_bloqueo = f"intentos:{_ip(request)}"
    error = ""
    if request.method == "POST":
        if (cache.get(clave_bloqueo) or 0) >= MAX_INTENTOS:
            error = "Demasiados intentos. Espere 10 minutos."
        else:
            u = authenticate(request, username=request.POST.get("usuario", ""), password=request.POST.get("clave", ""))
            if u is not None and u.is_superuser:
                login(request, u)
                cache.delete(clave_bloqueo)
                auditoria.registrar("sesion", "Inicio de sesión", usuario=u, datos={"ip": _ip(request)})
                destino = request.GET.get("next") or reverse("acervo:inicio")
                return redirect(destino if destino.startswith("/") and not destino.startswith("//") else "/")
            cache.set(clave_bloqueo, (cache.get(clave_bloqueo) or 0) + 1, 600)
            auditoria.registrar("sesion_fallida", "Intento de ingreso fallido", datos={"ip": _ip(request)})
            error = "Usuario o contraseña incorrectos."
    return render(request, "acervo/ingresar.html", {"error": error})


@require_POST
def salir(request):
    if request.user.is_authenticated:
        auditoria.registrar("sesion", "Cierre de sesión", usuario=request.user)
    logout(request)
    return redirect("acervo:inicio")


# ---------------------------------------------------------------------------
# Consulta
# ---------------------------------------------------------------------------
@consulta
def inicio(request):
    return render(request, "acervo/inicio.html", {
        "resumen": estadisticas.resumen(),
        "decadas": estadisticas.por_decada(),
        "series": estadisticas.por_serie(8),
        "fondos": UnidadDescripcion.objects.filter(nivel=Nivel.FONDO),
        "estantes": _mapa_estanteria(),
        "recientes": UnidadDescripcion.objects.filter(nivel=Nivel.UNIDAD).order_by("-modificado")[:5] if _es_admin(request) else [],
        "sugerencias": [
            "querellas por camino de servidumbre",
            "decretos de 1950",
            "sumarios por abigeato",
            "actas de la junta de caminos",
            "Vallejuelo",
        ],
    })


def _fondo_por_clave(clave: str | None):
    if not clave:
        return None
    sigla = FONDOS_CONOCIDOS.get(clave, clave).upper()
    return UnidadDescripcion.objects.filter(nivel=Nivel.FONDO, codigo_referencia__icontains=sigla).first()


def _resumen_respuesta(intencion, total: int, grupos: list[dict]) -> str:
    """Respuesta corta y verificable construida desde la base de datos (no desde el modelo)."""
    if total == 0:
        return "Sin coincidencias. Pruebe con menos palabras o sin años."
    if intencion.accion == "contar":
        return f"{total} documento{'s' if total != 1 else ''}" + (
            f" en {len(grupos)} caja{'s' if len(grupos) != 1 else ''}." if grupos else ".")
    if grupos:
        c = grupos[0]["caja"]
        base = f"Caja {c.numero}, entrepaño {c.entrepano}, estante {c.estante.numero}{c.estante.cara}"
        if len(grupos) > 1:
            otras = len(grupos) - 1
            return f"{base}. También hay coincidencias en {otras} caja{'s' if otras > 1 else ''} más ({total} documentos)."
        return f"{base} ({total} documento{'s' if total != 1 else ''})."
    return f"{total} resultado{'s' if total != 1 else ''} sin ubicación física registrada."


@consulta
def buscar(request):
    cfg = Configuracion.actual()
    q = request.GET.get("q", "").strip()
    modo_natural = request.GET.get("modo") != "exacto"
    intencion, meta = (ia.interpretar_pregunta(q, cfg) if (q and modo_natural) else (None, {"motor": "directo", "ms": 0, "error": ""}))

    filtros = busqueda.Filtros(solo_publicos=not _es_admin(request))
    texto_busqueda = q
    if intencion is not None:
        texto_busqueda = " ".join(intencion.palabras_clave)
        filtros.anio_desde, filtros.anio_hasta = intencion.anio_desde, intencion.anio_hasta
        fondo = _fondo_por_clave(intencion.fondo)
        filtros.fondo_id = fondo.pk if fondo else None
    # Filtros explícitos del formulario prevalecen
    if request.GET.get("fondo"):
        filtros.fondo_id = int(request.GET["fondo"]) if request.GET["fondo"].isdigit() else None
    if request.GET.get("desde", "").isdigit():
        filtros.anio_desde = int(request.GET["desde"])
    if request.GET.get("hasta", "").isdigit():
        filtros.anio_hasta = int(request.GET["hasta"])
    if request.GET.get("nivel"):
        filtros.niveles = [request.GET["nivel"]]
    if request.GET.get("estado"):
        filtros.estado = request.GET["estado"]

    resultados, total, terminos = ([], 0, [])
    if q or any([filtros.fondo_id, filtros.anio_desde, filtros.anio_hasta, filtros.niveles, filtros.estado]):
        resultados, total, terminos = busqueda.buscar(texto_busqueda, filtros, limite=60)
        # Si el modelo fue demasiado estricto, reintenta con la pregunta literal.
        if total == 0 and intencion is not None and q:
            resultados, total, terminos = busqueda.buscar(q, filtros, limite=60)

    grupos = busqueda.cajas_de(resultados, cfg.led_max_cajas)
    estado_led = None
    guiar = request.GET.get("luz", "1") == "1"
    if q and grupos and guiar and cfg.led_driver != "desactivado":
        if _puede_iluminar(request):
            estado_led = led.iluminar(cfg, grupos, mensaje=q[:120])
        else:
            # El público ve la caja señalada en su pantalla aunque no pueda encender la estantería.
            estado_led = led.vista_previa(cfg, grupos, mensaje=q[:120])

    if q:
        auditoria_de_busqueda = request.session.get("ultimas_busquedas", [])
        request.session["ultimas_busquedas"] = ([q] + [x for x in auditoria_de_busqueda if x != q])[:8]

    return render(request, "acervo/buscar.html", {
        "q": q, "resultados": resultados, "total": total, "terminos": terminos, "grupos": grupos,
        "intencion": intencion, "meta": meta, "respuesta": _resumen_respuesta(intencion, total, grupos) if q else "",
        "estado_led": estado_led, "fondos": UnidadDescripcion.objects.filter(nivel=Nivel.FONDO), "filtros": filtros,
        "niveles": Nivel.choices, "estados": Estado.choices, "puede_iluminar": _puede_iluminar(request),
        "estantes": _mapa_estanteria(resaltar={g["caja"].pk for g in grupos}),
        "modo_natural": modo_natural, "guiar": guiar,
    })


@consulta
def unidad(request, pk):
    u = get_object_or_404(UnidadDescripcion.objects.select_related("caja__estante__deposito", "padre", "fondo"), pk=pk)
    restringida = u.es_restringida and not _es_admin(request)
    hijos = u.hijos.all().select_related("caja").order_by("orden", "id")
    if not _es_admin(request):
        hijos = hijos.filter(nivel_acceso=NivelAcceso.PUBLICO)
    return render(request, "acervo/unidad.html", {
        "u": u, "restringida": restringida, "ancestros": u.ancestros(), "hijos": hijos[:300],
        "total_hijos": hijos.count(), "consultas": u.consultas.all()[:20] if _es_admin(request) else [],
        "objetos": u.objetos.all() if not restringida else [], "form_consulta": F.ConsultaForm(),
        "form_objeto": F.ObjetoDigitalForm(), "puede_iluminar": _puede_iluminar(request),
        "estados": Estado.choices, "areas": _areas_ficha(u) if not restringida else [],
    })


def _areas_ficha(u: UnidadDescripcion) -> list[tuple[str, list[tuple[str, str]]]]:
    salida = []
    for area, campos in F.AREAS_ISADG:
        filas = []
        for c in campos:
            if c in ("padre", "caja", "clasificacion_propuesta", "anio_inicial", "anio_final", "legajo", "folios_rango"):
                continue
            campo = u._meta.get_field(c)
            valor = getattr(u, f"get_{c}_display")() if campo.choices else getattr(u, c)
            if hasattr(valor, "strftime"):
                valor = valor.strftime("%d/%m/%Y")
            if valor not in (None, ""):
                filas.append((campo.verbose_name[:1].upper() + campo.verbose_name[1:], valor))
        if filas:
            salida.append((area, filas))
    return salida


@consulta
def explorar(request):
    fondos = UnidadDescripcion.objects.filter(nivel=Nivel.FONDO).order_by("codigo_referencia")
    arbol = []
    conteo_series = dict(
        UnidadDescripcion.objects.filter(nivel__in=[Nivel.SERIE, Nivel.SUBSERIE]).annotate(n=Count("hijos")).values_list("pk", "n")
    )
    for f in fondos:
        secciones = []
        for s in f.hijos.filter(nivel__in=[Nivel.SECCION, Nivel.SUBSECCION]).order_by("codigo_ccd"):
            series = [(x, conteo_series.get(x.pk, 0)) for x in s.hijos.filter(nivel__in=[Nivel.SERIE]).order_by("codigo_ccd")]
            secciones.append((s, series, sum(n for _, n in series)))
        arbol.append((f, secciones, sum(t for _, _, t in secciones)))
    return render(request, "acervo/explorar.html", {"arbol": arbol})


def _mapa_estanteria(resaltar: set | None = None) -> list[dict]:
    resaltar = resaltar or set()
    conteos = dict(Caja.objects.annotate(n=Count("unidades")).values_list("pk", "n"))
    # Como en la foto de la sala: una posición sin caja registrada se dibuja como caja sin número.
    sin_registro_como_caja = plano.dibujar_sin_registro()
    salida = []
    for e in Estante.objects.select_related("deposito").prefetch_related("cajas"):
        cajas = {(c.entrepano, c.posicion): c for c in e.cajas.all()}
        filas = []
        orden = range(1, e.entrepanos + 1) if e.entrepano_1_arriba else range(e.entrepanos, 0, -1)
        for ent in orden:
            celdas = []
            for pos in range(1, e.cajas_por_entrepano + 1):
                c = cajas.get((ent, pos))
                celdas.append({"caja": c, "n": conteos.get(c.pk, 0) if c else 0, "on": bool(c and c.pk in resaltar),
                               "entrepano": ent, "posicion": pos, "sin_registro": not c and sin_registro_como_caja})
            filas.append({"entrepano": ent, "celdas": celdas})
        salida.append({"estante": e, "filas": filas, "tiene_cajas": bool(cajas)})
    return salida


@consulta
def estanteria(request):
    # «Ver en la estantería» desde una caja o un documento: la vista de sala hace
    # el recorrido hasta esa caja solo en la pantalla de quien consulta.
    estado_led = None
    pk = request.GET.get("caja", "")
    if pk.isdigit():
        c = Caja.objects.select_related("estante").filter(pk=int(pk)).first()
        if c:
            estados = set(c.unidades.values_list("estado", flat=True))
            if c.unidades.exclude(nivel_acceso=NivelAcceso.PUBLICO).exists():
                estados.add("restringido")
            estado_led = led.vista_previa(Configuracion.actual(), [{"caja": c, "estados": estados}], mensaje=f"Caja {c.numero}")
    return render(request, "acervo/estanteria.html", {
        "estantes": _mapa_estanteria(), "depositos": Deposito.objects.all(),
        "puede_iluminar": _puede_iluminar(request), "estado_led": estado_led,
    })


@consulta
def caja(request, pk):
    c = get_object_or_404(Caja.objects.select_related("estante__deposito", "fondo"), pk=pk)
    unidades = c.unidades.select_related("padre").order_by("orden", "id")
    if not _es_admin(request):
        unidades = unidades.filter(nivel_acceso=NivelAcceso.PUBLICO)
    return render(request, "acervo/caja.html", {
        "c": c, "unidades": unidades, "puede_iluminar": _puede_iluminar(request), "leds": c.indices_led(),
    })


def led_estado(request):
    return JsonResponse(led.estado_actual())


@require_POST
def iluminar(request):
    if not _puede_iluminar(request):
        return JsonResponse({"error": "No autorizado"}, status=403)
    cfg = Configuracion.actual()
    ids = [int(x) for x in request.POST.getlist("caja") if x.isdigit()]
    if request.POST.get("unidad", "").isdigit():
        u = get_object_or_404(UnidadDescripcion, pk=int(request.POST["unidad"]))
        if u.caja_id:
            ids = [u.caja_id]
    cajas = {c.pk: c for c in Caja.objects.filter(pk__in=ids).select_related("estante")}
    grupos = []
    for i in ids:
        c = cajas.get(i)
        if c:
            estados = set(c.unidades.values_list("estado", flat=True))
            if c.unidades.exclude(nivel_acceso=NivelAcceso.PUBLICO).exists():
                estados.add("restringido")
            grupos.append({"caja": c, "estados": estados if request.POST.get("con_estado") else set()})
    estado = led.iluminar(cfg, grupos, mensaje=request.POST.get("mensaje", "")[:120])
    if request.headers.get("x-requested-with") == "fetch":
        return JsonResponse(estado)
    return redirect(request.POST.get("volver") or "acervo:estanteria")


@require_POST
def apagar(request):
    if not _puede_iluminar(request):
        return JsonResponse({"error": "No autorizado"}, status=403)
    estado = led.apagar(Configuracion.actual())
    if request.headers.get("x-requested-with") == "fetch":
        return JsonResponse(estado)
    return redirect(request.POST.get("volver") or "acervo:estanteria")


# ---------------------------------------------------------------------------
# Gestión de descripciones (administrador)
# ---------------------------------------------------------------------------
@requiere_admin
def unidad_editar(request, pk=None):
    u = get_object_or_404(UnidadDescripcion, pk=pk) if pk else None
    inicial = {}
    if u is None and request.GET.get("padre", "").isdigit():
        padre = get_object_or_404(UnidadDescripcion, pk=int(request.GET["padre"]))
        orden = [n.value for n in Nivel]
        inicial = {"padre": padre, "nivel": orden[min(orden.index(padre.nivel) + 1, len(orden) - 1)],
                   "productor": padre.productor, "caja": None}
    form = F.UnidadForm(request.POST or None, instance=u, initial=inicial)
    if request.method == "POST" and form.is_valid():
        antes = {c: str(getattr(u, c)) for c in form.changed_data} if u else {}
        obj = form.save()
        auditoria.registrar(
            "edicion" if u else "creacion", f"{'Editó' if u else 'Creó'}: {obj.titulo[:120]}", usuario=request.user,
            objeto=obj, datos={"campos": form.changed_data, "antes": antes},
        )
        messages.success(request, "Descripción guardada.")
        return redirect(obj)
    return render(request, "acervo/unidad_form.html", {"form": form, "u": u})


@requiere_admin
@require_POST
def unidad_eliminar(request, pk):
    u = get_object_or_404(UnidadDescripcion, pk=pk)
    destino = u.padre.get_absolute_url() if u.padre else reverse("acervo:explorar")
    try:
        titulo = u.titulo
        u.delete()
        auditoria.registrar("eliminacion", f"Eliminó: {titulo[:120]}", usuario=request.user, datos={"id": pk})
        messages.success(request, "Descripción eliminada.")
    except ProtectedError:
        messages.error(request, "No se puede eliminar: tiene descripciones dependientes.")
        destino = u.get_absolute_url()
    return redirect(destino)


@requiere_admin
@require_POST
def unidad_estado(request, pk):
    u = get_object_or_404(UnidadDescripcion, pk=pk)
    nuevo = request.POST.get("estado")
    if nuevo in Estado.values:
        anterior = u.estado
        u.estado = nuevo
        u.save(update_fields=["estado", "modificado"])
        auditoria.registrar("estado", f"Estado {anterior} → {nuevo}: {u.titulo[:100]}", usuario=request.user, objeto=u)
    return redirect(u)


@requiere_admin
@require_POST
def consulta_registrar(request, pk):
    u = get_object_or_404(UnidadDescripcion, pk=pk)
    form = F.ConsultaForm(request.POST)
    if form.is_valid():
        c = form.save(commit=False)
        c.unidad = u
        c.save()
        u.estado = Estado.EN_CONSULTA
        u.save(update_fields=["estado", "modificado"])
        auditoria.registrar("consulta", f"Salida a consulta: {u.titulo[:100]}", usuario=request.user, objeto=c,
                            datos={"solicitante": c.solicitante})
        messages.success(request, "Consulta registrada. El documento queda «en consulta».")
    return redirect(u)


@requiere_admin
@require_POST
def consulta_cerrar(request, pk):
    c = get_object_or_404(Consulta, pk=pk)
    c.devolucion = timezone.now()
    c.save()
    if not c.unidad.consultas.filter(devolucion__isnull=True).exists():
        c.unidad.estado = Estado.DISPONIBLE
        c.unidad.save(update_fields=["estado", "modificado"])
    auditoria.registrar("devolucion", f"Devolución: {c.unidad.titulo[:100]}", usuario=request.user, objeto=c)
    return redirect(c.unidad)


@requiere_admin
@require_POST
def objeto_subir(request, pk):
    u = get_object_or_404(UnidadDescripcion, pk=pk)
    form = F.ObjetoDigitalForm(request.POST, request.FILES)
    if form.is_valid():
        o = form.save(commit=False)
        o.unidad = u
        o.save()
        auditoria.registrar("objeto_digital", f"Objeto digital agregado a {u.codigo_referencia}", usuario=request.user,
                            objeto=o, datos={"sha256": o.sha256, "tamano": o.tamano})
        messages.success(request, "Archivo digital agregado (huella SHA-256 registrada).")
    else:
        messages.error(request, "Archivo no válido.")
    return redirect(u)


@consulta
def objeto_ver(request, pk):
    o = get_object_or_404(ObjetoDigital.objects.select_related("unidad"), pk=pk)
    if o.unidad.es_restringida and not _es_admin(request):
        raise Http404
    return FileResponse(o.archivo.open("rb"), filename=Path(o.archivo.name).name)


@requiere_admin
def calidad(request):
    tipo = request.GET.get("tipo", "")
    qs = UnidadDescripcion.objects.exclude(alertas_calidad=[]).select_related("caja").order_by("orden", "id")
    filas = []
    for u in qs:
        alertas = [a for a in u.alertas_calidad if not tipo or a.get("tipo") == tipo]
        if alertas:
            filas.append((u, alertas))
    return render(request, "acervo/calidad.html", {
        "filas": filas[:400], "total": len(filas), "tipos": estadisticas.alertas_por_tipo().most_common(), "tipo": tipo,
        "informe": estadisticas.ultimo_informe(),
    })


@requiere_admin
@require_POST
def calidad_resolver(request, pk):
    u = get_object_or_404(UnidadDescripcion, pk=pk)
    indice = request.POST.get("indice", "")
    if indice.isdigit() and int(indice) < len(u.alertas_calidad):
        resuelta = u.alertas_calidad.pop(int(indice))
        u.save(update_fields=["alertas_calidad", "modificado"])
        auditoria.registrar("calidad", f"Observación resuelta en {u.codigo_referencia}: {resuelta.get('tipo')}",
                            usuario=request.user, objeto=u, datos=resuelta)
    return redirect(request.POST.get("volver") or "acervo:calidad")


@requiere_admin
@require_POST
def validar_clasificacion(request, pk):
    nodo = get_object_or_404(UnidadDescripcion, pk=pk)
    ids = [nodo.pk]
    frontera = [nodo.pk]
    while frontera:
        hijos = list(UnidadDescripcion.objects.filter(padre_id__in=frontera).values_list("pk", flat=True))
        ids += hijos
        frontera = hijos
    n = UnidadDescripcion.objects.filter(pk__in=ids).update(clasificacion_propuesta=False)
    auditoria.registrar("validacion_ccd", f"Clasificación validada: {nodo.titulo} ({n} descripciones)", usuario=request.user, objeto=nodo)
    messages.success(request, f"Clasificación validada para {n} descripciones.")
    return redirect(nodo)


# ---------------------------------------------------------------------------
# Importar / exportar / respaldo / auditoría
# ---------------------------------------------------------------------------
@requiere_admin
def importar(request):
    form = F.ImportarForm(request.POST or None, request.FILES or None)
    informe = None
    if request.method == "POST" and form.is_valid():
        f = form.cleaned_data["archivo"]
        with tempfile.NamedTemporaryFile(suffix=".xlsx", dir=settings.INSTANCIA_DIR / "tmp", delete=False) as tmp:
            for bloque in f.chunks():
                tmp.write(bloque)
            ruta = tmp.name
        try:
            informe = importar_matriz(ruta, nombre_archivo=f.name, usuario=request.user,
                                      reemplazar=form.cleaned_data["reemplazar"], fondo_clave=form.cleaned_data["fondo"] or None)
            messages.success(request, f"Importación terminada: {informe.creados} unidades.")
            informe = informe.como_dict()
        except Exception as exc:  # noqa: BLE001
            messages.error(request, f"No se pudo importar: {exc}")
        finally:
            Path(ruta).unlink(missing_ok=True)
    return render(request, "acervo/importar.html", {"form": form, "informe": informe, "lotes": LoteImportacion.objects.all()[:10]})


@requiere_admin
def exportar(request, formato=None):
    fondos = UnidadDescripcion.objects.filter(nivel=Nivel.FONDO)
    if formato is None:
        return render(request, "acervo/exportar.html", {"fondos": fondos})
    fondo = fondos.filter(pk=request.GET.get("fondo")).first() if request.GET.get("fondo", "").isdigit() else None
    marca = timezone.localtime().strftime("%Y%m%d")
    sufijo = f"_{fondo.codigo_referencia.split('-')[3].lower()}" if fondo and fondo.codigo_referencia.count("-") >= 3 else ""
    if formato == "fuid":
        datos, nombre, tipo = exportador.fuid_xlsx(fondo), f"FUID{sufijo}_{marca}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    elif formato == "ccd":
        datos, nombre, tipo = exportador.ccd_xlsx(fondo), f"CCD{sufijo}_{marca}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    elif formato == "atom":
        datos, nombre, tipo = exportador.atom_csv(fondo), f"atom_isadg{sufijo}_{marca}.csv", "text/csv"
    elif formato == "json":
        datos, nombre, tipo = exportador.json_completo(), f"acervo_completo_{marca}.json", "application/json"
    elif formato == "catalogo":
        datos, nombre, tipo = exportador.catalogo_html(), f"catalogo_publico_{marca}.html", "text/html"
    else:
        raise Http404
    auditoria.registrar("exportacion", f"Exportó {formato.upper()} ({nombre})", usuario=request.user)
    r = HttpResponse(datos, content_type=tipo)
    r["Content-Disposition"] = f'attachment; filename="{nombre}"'
    return r


@requiere_admin
def respaldos(request):
    cfg = Configuracion.actual()
    form = F.RespaldoForm(request.POST or None, instance=cfg)
    verificacion = None
    if request.method == "POST":
        accion = request.POST.get("accion")
        try:
            if accion == "configurar" and form.is_valid():
                form.save()
                respaldo.carpeta_destino(cfg)
                messages.success(request, "Destino de respaldo guardado.")
            elif accion == "crear":
                ruta = respaldo.crear_respaldo(cfg, usuario=request.user, conservar=cfg.respaldos_a_conservar)
                messages.success(request, f"Respaldo creado: {ruta.name}")
            elif accion == "verificar":
                ruta = respaldo.carpeta_destino(cfg) / Path(request.POST.get("nombre", "")).name
                verificacion = respaldo.verificar(ruta) | {"nombre": ruta.name}
            elif accion == "restaurar":
                if request.POST.get("confirmar") != "RESTAURAR":
                    messages.error(request, "Escriba RESTAURAR para confirmar.")
                else:
                    if request.FILES.get("archivo"):
                        destino = Path(settings.INSTANCIA_DIR) / "tmp" / "restaurar.zip"
                        with open(destino, "wb") as fh:
                            for b in request.FILES["archivo"].chunks():
                                fh.write(b)
                    else:
                        destino = respaldo.carpeta_destino(cfg) / Path(request.POST.get("nombre", "")).name
                    r = respaldo.restaurar(destino, usuario=request.user.username)
                    logout(request)
                    messages.success(request, f"Restauración completa. Copia previa: {r['respaldo_previo']}. Ingrese de nuevo.")
                    return redirect("acervo:ingresar")
        except Exception as exc:  # noqa: BLE001
            messages.error(request, f"Error: {exc}")
        if accion != "verificar":
            return redirect("acervo:respaldos")
    return render(request, "acervo/respaldos.html", {
        "form": form, "lista": respaldo.listar(cfg), "destino": respaldo.carpeta_destino(cfg), "verificacion": verificacion,
    })


@requiere_admin
def respaldo_descargar(request, nombre):
    ruta = respaldo.carpeta_destino(Configuracion.actual()) / Path(nombre).name
    if not ruta.exists():
        raise Http404
    return FileResponse(open(ruta, "rb"), as_attachment=True, filename=ruta.name)


@requiere_admin
def auditoria_vista(request):
    verificacion = auditoria.verificar_cadena() if request.GET.get("verificar") else None
    eventos = EventoAuditoria.objects.all()
    if request.GET.get("accion"):
        eventos = eventos.filter(accion=request.GET["accion"])
    return render(request, "acervo/auditoria.html", {
        "eventos": eventos[:300], "verificacion": verificacion,
        "acciones": EventoAuditoria.objects.values_list("accion", flat=True).distinct().order_by("accion"),
    })


# ---------------------------------------------------------------------------
# Configuración, LED e IA
# ---------------------------------------------------------------------------
@requiere_admin
def configuracion(request):
    cfg = Configuracion.actual()
    form = F.ApariencaForm(request.POST or None, request.FILES or None, instance=cfg)
    if request.method == "POST":
        if request.POST.get("quitar") in ("logo", "fondo"):
            campo = request.POST["quitar"]
            getattr(cfg, campo).delete(save=False)
            setattr(cfg, campo, "")
            cfg.save()
            return redirect("acervo:configuracion")
        if form.is_valid():
            form.save()
            auditoria.registrar("configuracion", "Apariencia actualizada", usuario=request.user, datos={"campos": form.changed_data})
            messages.success(request, "Apariencia guardada.")
            return redirect("acervo:configuracion")
    return render(request, "acervo/configuracion.html", {"form": form})


@requiere_admin
def panel_led(request):
    cfg = Configuracion.actual()
    form = F.LedForm(request.POST or None, instance=cfg)
    prueba = ""
    if request.method == "POST":
        accion = request.POST.get("accion", "guardar")
        if accion == "guardar" and form.is_valid():
            obj = form.save(commit=False)
            colores = {k: request.POST.get(f"color_{k}") for k in Configuracion.COLORES_LED_DEFECTO}
            obj.led_colores = {k: v for k, v in colores.items() if v and len(v) == 7 and v.startswith("#")}
            obj.save()
            auditoria.registrar("configuracion", "Navegación lumínica actualizada", usuario=request.user)
            messages.success(request, "Configuración LED guardada.")
            return redirect("acervo:panel_led")
        if accion == "probar":
            try:
                prueba = led.obtener_driver(cfg).probar() or "Sin respuesta."
            except Exception as exc:  # noqa: BLE001
                prueba = f"Error: {exc}"
        if accion == "recorrido":
            cajas = list(Caja.objects.select_related("estante").order_by("estante", "entrepano", "posicion"))
            threading.Thread(target=led.recorrido_prueba, args=(cfg, cajas), daemon=True).start()
            prueba = f"Recorrido iniciado sobre {len(cajas)} cajas."
    estantes = Estante.objects.select_related("deposito").annotate(n=Count("cajas"))
    return render(request, "acervo/panel_led.html", {
        "form": form, "prueba": prueba, "estantes": estantes, "colores": cfg.colores_led(),
        "etiquetas_color": {
            "ubicacion": "Ubicación principal", "varias": "Otras coincidencias", "en_consulta": "Documento en consulta",
            "restringido": "Acceso restringido (parpadea)", "intervencion": "Restauración / digitalización",
        },
    })


@requiere_admin
def panel_ia(request):
    cfg = Configuracion.actual()
    form = F.IAForm(request.POST or None, instance=cfg)
    prueba = None
    if request.method == "POST":
        if request.POST.get("accion") == "guardar" and form.is_valid():
            form.save()
            auditoria.registrar("configuracion", "IA local actualizada", usuario=request.user)
            messages.success(request, "Configuración de IA guardada.")
            return redirect("acervo:panel_ia")
        if request.POST.get("accion") == "probar":
            pregunta = request.POST.get("pregunta") or "¿Dónde están las querellas por caminos de servidumbre de 1910?"
            it, meta = ia.interpretar_pregunta(pregunta, cfg)
            prueba = {"pregunta": pregunta, "intencion": it.como_dict(), "meta": meta}
    return render(request, "acervo/panel_ia.html", {"form": form, "estado": ia.estado_motor(cfg), "prueba": prueba})


@requiere_admin
def estante_editar(request, pk=None):
    e = get_object_or_404(Estante, pk=pk) if pk else None
    form = F.EstanteForm(request.POST or None, instance=e)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        auditoria.registrar("estanteria", f"Estante guardado: {obj}", usuario=request.user, objeto=obj)
        messages.success(request, "Estante guardado.")
        return redirect("acervo:estanteria")
    return render(request, "acervo/form_simple.html", {
        "form": form, "titulo": "Editar estante" if e else "Nuevo estante",
        "ayuda": "Defina la geometría del estante y cómo recorre la tira LED. El sistema calcula el LED de cada caja.",
        "volver": reverse("acervo:estanteria"),
    })


@requiere_admin
def caja_editar(request, pk=None):
    c = get_object_or_404(Caja, pk=pk) if pk else None
    inicial = {k: request.GET[k] for k in ("estante", "entrepano", "posicion") if request.GET.get(k, "").isdigit()}
    form = F.CajaForm(request.POST or None, instance=c, initial=inicial)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        auditoria.registrar("estanteria", f"Caja guardada: {obj.ubicacion_texto}", usuario=request.user, objeto=obj)
        messages.success(request, "Caja guardada.")
        return redirect("acervo:caja", pk=obj.pk)
    return render(request, "acervo/form_simple.html", {
        "form": form, "titulo": "Editar caja" if c else "Nueva caja", "volver": reverse("acervo:estanteria"),
    })


# ---------------------------------------------------------------------------
# Documentación integrada
# ---------------------------------------------------------------------------
DOCS = [
    ("manual", "Manual de uso", "01-manual-de-uso.md", False),
    ("analisis", "Análisis del acervo", "02-analisis-del-acervo.md", False),
    ("arquitectura", "Arquitectura", "03-arquitectura.md", True),
    ("normativa", "Marco normativo", "04-marco-normativo.md", False),
    ("instalacion", "Instalación y operación", "05-instalacion.md", True),
    ("led", "Navegación lumínica (pantalla y luces)", "06-hardware-led.md", True),
    ("ia", "IA local", "07-ia-local.md", True),
    ("diccionario", "Diccionario de datos", None, True),
    ("pruebas", "Registro de pruebas", "08-registro-de-pruebas.md", True),
]


@consulta
def docs(request, slug="manual"):
    import markdown

    visibles = [d for d in DOCS if _es_admin(request) or not d[3]]
    doc = next((d for d in visibles if d[0] == slug), None)
    if doc is None:
        raise Http404
    contexto = {"docs": visibles, "actual": doc}
    if slug == "diccionario":
        contexto["modelos"] = _diccionario()
    else:
        texto = (Path(settings.SGD_DOCS_DIR) / doc[2]).read_text(encoding="utf-8")
        contexto["html"] = markdown.markdown(texto, extensions=["tables", "toc", "fenced_code", "sane_lists"])
    if slug == "analisis":
        contexto.update({
            "resumen": estadisticas.resumen(), "decadas": estadisticas.por_decada(), "series": estadisticas.por_serie(40),
            "lugares": estadisticas.top_terminos("lugares"), "temas": estadisticas.top_terminos("temas"),
            "alertas": estadisticas.alertas_por_tipo().most_common(), "informe": estadisticas.ultimo_informe(),
            "cajas": estadisticas.ocupacion_cajas(),
        })
    return render(request, "acervo/docs.html", contexto)


def _diccionario() -> list[dict]:
    from django.apps import apps

    salida = []
    for m in apps.get_app_config("acervo").get_models():
        campos = []
        for f in m._meta.get_fields():
            if not getattr(f, "concrete", False):
                continue
            tipo = f.get_internal_type()
            if f.is_relation and f.related_model:
                tipo = f"→ {f.related_model._meta.verbose_name}"
            campos.append({
                "nombre": f.name, "etiqueta": str(getattr(f, "verbose_name", f.name)), "tipo": tipo,
                "nulo": getattr(f, "null", False), "opciones": ", ".join(str(c[1]) for c in (f.choices or [])),
                "ayuda": str(getattr(f, "help_text", "") or ""),
            })
        salida.append({"tabla": m._meta.db_table, "nombre": str(m._meta.verbose_name).capitalize(), "campos": campos})
    return salida
