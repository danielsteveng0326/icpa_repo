from __future__ import annotations

import functools
import hashlib
import tempfile
import time
import threading
from collections import Counter, defaultdict
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.models import Group
from django.core import signing
from django.core.cache import cache
from django.db import transaction
from django.db.models import Count, ProtectedError
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_POST

from . import forms as F
from . import permisos
from .models import (Caja, Configuracion, Consulta, Cuerpo, Deposito, Estado, Estante, EventoAuditoria,
                     LoteImportacion, Nivel, NivelAcceso, ObjetoDigital, UnidadDescripcion)
from .permisos import puede_describir, requiere_admin, requiere_desarrollador, requiere_descriptor
from .services import (auditoria, busqueda, codigos, estadisticas, exportador, ia, led, plano, recuperacion, respaldo,
                       sensibles, tca)
from .services import verificacion as sitio
from .services.importador import importar_matriz
from .services.intencion import FONDOS_CONOCIDOS

MAX_INTENTOS = 5


# ---------------------------------------------------------------------------
# Permisos: administrador, descriptores (8.6) y consulta pública de solo lectura
# ---------------------------------------------------------------------------
def _es_admin(request) -> bool:
    return permisos.es_admin(request.user)


def _describe(request) -> bool:
    return puede_describir(request.user)


def consulta(vista):
    @functools.wraps(vista)
    def envoltura(request, *a, **kw):
        if not _describe(request) and not Configuracion.actual().consulta_publica:
            return redirect(f"{reverse('acervo:ingresar')}?next={request.get_full_path()}")
        return vista(request, *a, **kw)

    return envoltura


def _puede_iluminar(request) -> bool:
    return _describe(request) or Configuracion.actual().led_en_consulta_publica


def _ip(request) -> str:
    return request.META.get("REMOTE_ADDR", "local")


def volver_seguro(request, defecto: str):
    """Redirige al campo «volver» del formulario solo si es una ruta de este mismo sistema."""
    destino = request.POST.get("volver", "")
    return redirect(destino if destino.startswith("/") and not destino.startswith("//")
                    and "\\" not in destino else defecto)


def _estados_caja(c: Caja) -> set:
    estados = set(c.unidades.values_list("estado", flat=True))
    if c.unidades.exclude(nivel_acceso=NivelAcceso.PUBLICO).exists():
        estados.add("restringido")
    return estados


# ---------------------------------------------------------------------------
# Instalación y sesión
# ---------------------------------------------------------------------------
def instalacion(request):
    User = get_user_model()
    if User.objects.filter(is_superuser=True).exists():
        return redirect("acervo:inicio")
    con_datos = UnidadDescripcion.objects.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE]).exists()
    form = F.InstalacionForm(request.POST or None, con_datos=con_datos)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            cfg = Configuracion.actual()
            cfg.nombre_institucion = form.cleaned_data["institucion"]
            cfg.save()
            usuario = User.objects.create_superuser(form.cleaned_data["usuario"], "", form.cleaned_data["clave"])
            auditoria.registrar("instalacion", "Sistema instalado y cuenta de desarrollador creada", usuario=usuario)
        if form.cleaned_data.get("cargar_demo"):
            from .services import corte

            res = corte.cargar(usuario=usuario)
            if res.get("unidades"):
                messages.success(request, f"{res['nombre']}: {res['unidades']} unidades documentales, BANTER y TCA del "
                                          "equipo cargados.")
        login(request, usuario)
        messages.info(request, "Siguiente paso: cree en Usuarios la cuenta de administrador para el archivista "
                               "(manual del desarrollador, sección 5).")
        return redirect("acervo:usuarios")
    return render(request, "acervo/instalacion.html", {"form": form})


def ingresar(request):
    clave_bloqueo = f"intentos:{_ip(request)}"
    error = ""
    if request.method == "POST":
        if (cache.get(clave_bloqueo) or 0) >= MAX_INTENTOS:
            error = "Demasiados intentos. Espere 10 minutos."
        else:
            u = authenticate(request, username=request.POST.get("usuario", ""), password=request.POST.get("clave", ""))
            if u is not None and permisos.puede_ingresar(u):
                login(request, u)
                cache.delete(clave_bloqueo)
                auditoria.registrar("sesion", "Inicio de sesión", usuario=u, datos={"ip": _ip(request)})
                destino = request.GET.get("next") or reverse("acervo:inicio")
                return redirect(destino if destino.startswith("/") and not destino.startswith("//") else "/")
            cache.set(clave_bloqueo, (cache.get(clave_bloqueo) or 0) + 1, 600)
            auditoria.registrar("sesion_fallida", "Intento de ingreso fallido", datos={"ip": _ip(request)})
            error = "Usuario o contraseña incorrectos."
    from .services import fotografias

    return render(request, "acervo/ingresar.html", {"error": error, "foto": fotografias.elegir()})


def recuperar_clave(request):
    """Restablecer la contraseña del administrador sin consola: solo desde el propio servidor y con el
    código de un solo uso que el sistema escribe en su disco (ver services/recuperacion.py)."""
    local = recuperacion.es_local(request)
    ip = _ip(request)
    form = None
    if not local:
        return render(request, "acervo/recuperar_clave.html", {"local": False}, status=403)
    if not F.cuentas_con_recuperacion().exists():
        return redirect("acervo:instalacion")
    if request.method == "POST":
        accion = request.POST.get("accion")
        if accion == "codigo":
            ruta = recuperacion.emitir_codigo(ip)
            messages.info(request, f"Código nuevo escrito en {ruta}. Vence en {recuperacion.MINUTOS_VIGENCIA} minutos.")
            return redirect("acervo:recuperar_clave")
        if accion == "restablecer":
            form = F.RecuperarClaveForm(request.POST)
            if form.is_valid():
                if recuperacion.comprobar_codigo(form.cleaned_data["codigo"], ip):
                    recuperacion.restablecer(form.cleaned_data["usuario"], form.cleaned_data["clave"], ip)
                    cache.delete(f"intentos:{ip}")  # también levanta el bloqueo del ingreso en este equipo
                    messages.success(request, "Contraseña restablecida. Ingrese con la nueva.")
                    return redirect("acervo:ingresar")
                form.add_error("codigo", "El código no es válido o ya no sirve. Revise el archivo o genere uno nuevo.")
    vigente = recuperacion.codigo_vigente()
    if vigente and form is None:
        form = F.RecuperarClaveForm()
    return render(request, "acervo/recuperar_clave.html", {
        "local": True, "vigente": vigente, "form": form if vigente else None, "archivo": recuperacion.archivo_codigo(),
        "restantes": recuperacion.MAX_INTENTOS_CODIGO - vigente["intentos"] if vigente else 0,
    })


@require_POST
def salir(request):
    if request.user.is_authenticated:
        auditoria.registrar("sesion", "Cierre de sesión", usuario=request.user)
    logout(request)
    return redirect("acervo:inicio")


# ---------------------------------------------------------------------------
# Consulta
# ---------------------------------------------------------------------------
def bienvenida(request):
    """Bienvenida al abrir el sistema: qué contiene, qué se puede hacer, ingreso del equipo y entrada como invitado.

    Siempre visible (también con la consulta libre desactivada: entonces solo ofrece el ingreso).
    """
    from .models import Instrumento
    from .services import corte, fotografias

    cfg = Configuracion.actual()
    from .services.instrumentos import publicados
    return render(request, "acervo/bienvenida.html", {
        "presentacion_docs": publicados(["valoracion", "historia"]) if cfg.consulta_publica else [],
        "resumen": estadisticas.resumen(), "subsecciones": estadisticas.por_subseccion(),
        "series": estadisticas.series_por_nombre(5), "corte": corte.vigente(), "foto": fotografias.elegir(),
        "fondo": UnidadDescripcion.objects.filter(nivel=Nivel.FONDO).first(),
        "seccion": UnidadDescripcion.objects.filter(nivel=Nivel.SECCION).order_by("orden", "id").first(),
        "instrumentos": publicados(Instrumento.Modulo.values).order_by("codigo") if cfg.consulta_publica else [],
        "consulta_publica": cfg.consulta_publica,
    })


@require_POST
def entrar_invitado(request):
    """«Entrar como invitado»: la visita sigue sin cuenta hasta cerrar el navegador o pulsar «Terminar la visita»."""
    if not Configuracion.actual().consulta_publica:
        messages.info(request, "La consulta libre está desactivada en este equipo: ingrese con su cuenta.")
        return redirect("acervo:bienvenida")
    request.session["invitado"] = True
    request.session.set_expiry(0)
    return redirect("acervo:inicio")


def inicio(request):
    """El buscador. Quien llega sin cuenta y sin haber entrado como invitado ve primero la bienvenida; los enlaces
    directos (QR de los rótulos, fichas, búsquedas) no pasan por ella."""
    from .services import corte

    if not _describe(request) and not (request.session.get("invitado") and Configuracion.actual().consulta_publica):
        return redirect("acervo:bienvenida")
    return render(request, "acervo/inicio.html", {
        "corte": corte.vigente(),
        "resumen": estadisticas.resumen(),
        "decadas": estadisticas.por_decada(),
        "series": estadisticas.por_serie(8),
        "fondos": UnidadDescripcion.objects.filter(nivel=Nivel.FONDO),
        "estantes": _mapa_estanteria(),
        "ambitos": _opciones_ambito(),
        "recientes": UnidadDescripcion.objects.filter(nivel=Nivel.UNIDAD).order_by("-modificado")[:5] if _describe(request) else [],
        "sugerencias": [
            "querellas por camino de servidumbre",
            "decretos de 1950",
            "sumarios por abigeato",
            "actas de la junta de caminos",
            "Vallejuelo",
        ],
    })


def _opciones_ambito():
    from .vistas_busqueda import opciones_ambito

    return opciones_ambito()


def _nodo_por_clave(clave: str | None):
    """Fondo o subsección que nombra el intérprete («juzgado» → subsección Judicial)."""
    if not clave:
        return None
    sigla = FONDOS_CONOCIDOS.get(clave, clave).upper()
    return (UnidadDescripcion.objects.filter(nivel=Nivel.SUBSECCION, sigla=sigla).first()
            or UnidadDescripcion.objects.filter(nivel=Nivel.FONDO, sigla=sigla).first()
            or UnidadDescripcion.objects.filter(nivel=Nivel.FONDO, codigo_referencia__icontains=sigla).first())


def _resumen_respuesta(intencion, total: int, grupos: list[dict]) -> str:
    """Respuesta corta y verificable construida desde la base de datos (no desde el modelo)."""
    if total == 0:
        return "Sin coincidencias. Pruebe con menos palabras o sin años."
    if intencion is not None and intencion.accion == "contar":
        return f"{total} documento{'s' if total != 1 else ''}" + (
            f" en {len(grupos)} caja{'s' if len(grupos) != 1 else ''}." if grupos else ".")
    if grupos:
        c = grupos[0]["caja"]
        base = f"{c.signatura}, caja {c.numero}" + (f" ({c.subseccion.titulo})" if c.subseccion_id else "")
        if len(grupos) > 1:
            otras = len(grupos) - 1
            return f"{base}. También hay coincidencias en {otras} caja{'s' if otras > 1 else ''} más ({total} documentos)."
        return f"{base} ({total} documento{'s' if total != 1 else ''})."
    return f"{total} resultado{'s' if total != 1 else ''} sin ubicación física registrada."


def _visible_o_404(request, u: UnidadDescripcion):
    if u.es_restringida and not _describe(request):
        raise Http404


def enlace_permanente(request, ruta: str) -> str:
    """Enlace estable (el identificador interno no cambia nunca), con la dirección de la red si está fijada."""
    base = Configuracion.actual().direccion_red.strip().rstrip("/")
    return f"{base}{ruta}" if base else request.build_absolute_uri(ruta)


def _indices_ficha(u: UnidadDescripcion, ocultar_personas: bool) -> dict:
    """Índices de descripción como enlaces a la búsqueda (F-05)."""
    from .services.reglas_datos import tramos_de_clave

    buscar = reverse("acervo:buscar")
    salida = {"personas": [], "lugares": [], "temas": []}
    for p in u.puntos.all().order_by("orden"):
        if p.tipo == "persona" and not ocultar_personas:
            salida["personas"].append({"texto": p.texto, "url": f"{buscar}?f_persona={p.clave}"})
        elif p.tipo == "tema":
            salida["temas"].append({"texto": p.nombre, "url": f"{buscar}?f_tema={p.clave}"})
        elif p.tipo == "lugar":
            nombres = [x.strip() for x in p.nombre.split("/")]
            tramos = tramos_de_clave(p.clave)
            salida["lugares"].append([{"texto": n, "url": f"{buscar}?f_lugar={tramos[i]}" if i < len(tramos) else ""}
                                      for i, n in enumerate(nombres)])
    return salida


@consulta
def unidad(request, pk):
    from .vistas_busqueda import _lista

    u = get_object_or_404(UnidadDescripcion.objects.select_related(
        "caja__cuerpo__estante__deposito", "caja__subseccion", "padre", "fondo"), pk=pk)
    publico = not _describe(request)
    restringida = u.es_restringida and publico
    sensible_oculta = u.datos_sensibles and publico
    hijos = u.hijos.all().select_related("caja__cuerpo__estante", "caja__subseccion").order_by("orden", "id")
    if publico:
        hijos = hijos.filter(nivel_acceso=NivelAcceso.PUBLICO)
    return render(request, "acervo/unidad.html", {
        "u": u, "restringida": restringida, "sensible_oculta": sensible_oculta, "ancestros": u.ancestros(),
        "hijos": hijos[:300], "total_hijos": hijos.count(),
        "consultas": u.consultas.all()[:20] if not publico else [],
        "objetos": u.objetos.all() if not (restringida or sensible_oculta) else [], "form_consulta": F.ConsultaForm(),
        "form_objeto": F.ObjetoDigitalForm(), "puede_iluminar": _puede_iluminar(request),
        "estados": Estado.choices, "areas": _areas_ficha(u, ocultar_sensibles=sensible_oculta) if not restringida else [],
        "indices": _indices_ficha(u, sensible_oculta) if not restringida else {},
        "enlace": enlace_permanente(request, u.get_absolute_url()), "en_lista": u.pk in _lista(request),
        "hoy": timezone.localdate(),
        "tca_restringe": (not publico) and u.es_unidad and sensibles.la_tca_restringe(u),
        "instrumentos_nodo": _instrumentos_del_nodo(u, publico),
    })


def _instrumentos_del_nodo(u: UnidadDescripcion, publico: bool) -> list:
    """Instrumentos que se aplican a un nodo del cuadro o a alguno de sus niveles superiores."""
    from .models import Instrumento

    if u.es_unidad:
        return []
    qs = Instrumento.objects.filter(nodos__in=[a.pk for a in u.ancestros()] + [u.pk], activo=True).distinct()
    if publico:
        qs = qs.filter(publico=True, estado=Instrumento.Estado.VIGENTE)
    return list(qs.order_by("codigo"))


@consulta
def unidad_ead(request, pk):
    """EAD 2002 de la descripción y de sus dependientes (F-02, RF-12)."""
    from .services import ead

    u = get_object_or_404(UnidadDescripcion, pk=pk)
    _visible_o_404(request, u)
    r = HttpResponse(ead.generar(u, publico=not _describe(request)), content_type="application/xml; charset=utf-8")
    nombre = (u.codigo_referencia or f"unidad_{u.pk}").replace(" ", "_")
    r["Content-Disposition"] = f'attachment; filename="{nombre}.ead.xml"'
    return r


@consulta
def unidad_csv(request, pk):
    u = get_object_or_404(UnidadDescripcion.objects.select_related("caja__cuerpo__estante", "caja__subseccion", "padre"), pk=pk)
    _visible_o_404(request, u)
    r = HttpResponse(exportador.csv_unidades([u], publico=not _describe(request)), content_type="text/csv; charset=utf-8")
    nombre = (u.codigo_referencia or f"unidad_{u.pk}").replace(" ", "_")
    r["Content-Disposition"] = f'attachment; filename="{nombre}.csv"'
    return r


@consulta
def objeto_visor(request, pk):
    """Visor de objetos digitales (F-08): imagen o PDF en el navegador, con anterior y siguiente."""
    o = get_object_or_404(ObjetoDigital.objects.select_related("unidad"), pk=pk)
    if (o.unidad.es_restringida or o.unidad.datos_sensibles) and not _describe(request):
        raise Http404
    todos = list(o.unidad.objetos.order_by("creado", "pk"))
    i = next(k for k, x in enumerate(todos) if x.pk == o.pk)
    return render(request, "acervo/visor.html", {
        "o": o, "u": o.unidad, "anterior": todos[i - 1] if i > 0 else None,
        "siguiente": todos[i + 1] if i + 1 < len(todos) else None, "posicion": i + 1, "total": len(todos),
    })


OMITIR_EN_FICHA = {"padre", "caja", "clasificacion_propuesta", "legajo", "carpeta", "folio_inicial", "folio_inicial_cara",
                   "folio_final", "folio_final_cara", "fecha_inicial_iso", "fecha_final_iso", "fecha_deducida",
                   "sigla", "provisional", "datos_sensibles", "motivo_sensible", "folios", "soporte", "volumen_soporte",
                   "lengua_escritura", "tipo_escritura", "nivel_acceso", "fundamento_acceso"}
# F-03: siete áreas en la ficha; los índices (F-05) y la ubicación van aparte.
AREAS_FICHA = {"Identificación": "Identificación", "Contexto": "Contexto",
               "Contenido y estructura": "Contenido y estructura", "Acceso y utilización": "Acceso y uso",
               "Documentación asociada": "Documentación asociada", "Notas": "Notas",
               "Control de la descripción": "Control de la descripción"}


def _areas_ficha(u: UnidadDescripcion, ocultar_sensibles: bool = False) -> list[tuple[str, list[tuple[str, str]]]]:
    """Áreas ISAD(G) con los campos que tienen dato (F-03); fechas en AAAA-MM-DD (P16)."""
    salida = []
    ocultos = set(u.CAMPOS_OCULTOS_SI_SENSIBLE) if ocultar_sensibles else set()
    # P23. Los datos comunes se describen una vez y se leen con su procedencia.
    superiores = list(reversed(u.ancestros())) if u.es_unidad else []
    matriz = {"codigo_anterior", "codigo_ccd", "tipo_documental", "productor", "forma_ingreso",
              "alcance_contenido", "organizacion", "caracteristicas_fisicas", "conservacion",
              "notas", "nota_archivero", "reglas_normas", "fechas_descripcion"}
    for area, campos in F.AREAS_ISADG:
        if area not in AREAS_FICHA:
            continue
        filas = []
        for c in campos:
            if c in OMITIR_EN_FICHA or c in ocultos:
                continue
            campo = u._meta.get_field(c)
            valor = getattr(u, f"get_{c}_display")() if campo.choices else getattr(u, c)
            if hasattr(valor, "isoformat"):
                valor = valor.isoformat()
            if isinstance(valor, bool):
                continue
            etiqueta = campo.verbose_name[:1].upper() + campo.verbose_name[1:]
            if u.es_unidad and not valor and c in {"forma_ingreso", "organizacion", "historia_institucional", "reglas_normas"}:
                for nodo in superiores:
                    if nodo.es_restringida or nodo.datos_sensibles:
                        continue
                    comun = getattr(nodo, c)
                    if c == "forma_ingreso" and not comun and nodo.valores_originales.get("forma_ingreso_en_cada_unidad"):
                        comun = nodo.historia_archivistica
                    if comun:
                        valor = comun
                        etiqueta += f" · {nodo.get_nivel_display()} {nodo.titulo}"
                        break
            if valor not in (None, "") or (u.es_unidad and c in matriz):
                filas.append((etiqueta, valor or "Sin dato registrado"))
        if area == "Identificación":
            if u.es_unidad:
                filas.extend((n.get_nivel_display(), n.titulo) for n in reversed(superiores))
                filas.append(("N.º de documento", u.consecutivo or "Sin dato registrado"))
            filas.insert(min(4, len(filas)), ("Fechas", u.fechas + (" (fecha final copiada de la inicial)" if u.fecha_final_copiada else "")))
            # F-04: soporte y volumen en una línea
            linea = u.soporte_volumen if u.es_unidad else u.volumen_soporte
            if linea:
                filas.append(("Volumen y soporte", linea))
        if area == "Acceso y utilización":
            por_tca = u.datos_sensibles and u.origen_sensible == "tca"
            if por_tca:
                condicion = ("Versión pública: la tabla de control de acceso del equipo clasifica esta serie. "
                             "Consulta completa en sala")
            elif u.datos_sensibles:
                condicion = "Contiene datos sensibles: consulta en sala"
            else:
                condicion = ("Pública" if u.nivel_acceso == NivelAcceso.PUBLICO else
                             f"{u.get_nivel_acceso_display()}. {u.fundamento_acceso}".strip(" ."))
            filas.insert(0, ("Condiciones de acceso", condicion))
            if u.datos_sensibles and u.motivo_sensible and (por_tca or not ocultar_sensibles):
                filas.insert(1, ("Fundamento de la versión pública" if por_tca else "Motivo de los datos sensibles",
                                 u.motivo_sensible))
            elif u.origen_sensible == "excepcion" and not ocultar_sensibles and u.motivo_sensible:
                filas.insert(1, ("Excepción a la TCA", u.motivo_sensible))
            # F-07: lengua y tipo de escritura
            lengua = " · ".join(x for x in (u.lengua_escritura, u.tipo_escritura) if x)
            if lengua:
                filas.append(("Lengua y escritura", lengua))
        if area == "Control de la descripción":
            if u.es_unidad:
                filas.append(("Disposición final", u.get_disposicion_final_display() or "Sin dato registrado"))
            if u.descrito_por:
                filas.append(("Descrito por", f"{u.descrito_por}" + (f", {u.descrito_en.isoformat()}" if u.descrito_en else "")))
            if u.actualizado_por:
                filas.append(("Última edición", f"{u.actualizado_por}, {timezone.localtime(u.modificado).date().isoformat()}"))
        if filas:
            salida.append((AREAS_FICHA[area], filas))
    return salida


@consulta
def explorar(request):
    """Cuadro de clasificación: Fondo › Sección › Subsección › Serie, con conteos y marca «Provisional»."""
    unidades = [Nivel.UNIDAD, Nivel.EXPEDIENTE]
    nodos = list(UnidadDescripcion.objects.exclude(nivel__in=unidades).order_by("orden", "titulo", "id"))
    hijos = defaultdict(list)
    for n in nodos:
        hijos[n.padre_id].append(n)
    directos = dict(UnidadDescripcion.objects.filter(nivel__in=unidades).values("padre_id")
                    .annotate(n=Count("id")).values_list("padre_id", "n"))

    def construir(n, profundidad=0):
        sub = [construir(h, profundidad + 1) for h in hijos[n.pk]]
        return {"nodo": n, "hijos": sub, "total": directos.get(n.pk, 0) + sum(s["total"] for s in sub),
                "profundidad": profundidad}

    arbol = [construir(f) for f in hijos[None] if f.nivel == Nivel.FONDO]
    return render(request, "acervo/explorar.html", {"arbol": arbol})


def _mapa_estanteria(resaltar: set | None = None) -> list[dict]:
    """Un módulo por cuerpo, como en la sala (decisión 8.2)."""
    resaltar = resaltar or set()
    conteos = dict(Caja.objects.annotate(n=Count("unidades")).values_list("pk", "n"))
    # Como en la foto de la sala: una posición sin caja registrada se dibuja como caja sin número.
    sin_registro_como_caja = plano.dibujar_sin_registro()
    salida = []
    for cu in Cuerpo.objects.select_related("estante__deposito").prefetch_related("cajas__subseccion"):
        cajas = {(c.entrepano, c.posicion): c for c in cu.cajas.all()}
        filas = []
        orden = range(1, cu.entrepanos + 1) if cu.entrepano_1_arriba else range(cu.entrepanos, 0, -1)
        for ent in orden:
            celdas = []
            for pos in range(1, cu.cajas_por_entrepano + 1):
                c = cajas.get((ent, pos))
                celdas.append({"caja": c, "n": conteos.get(c.pk, 0) if c else 0, "on": bool(c and c.pk in resaltar),
                               "entrepano": ent, "posicion": pos, "sin_registro": not c and sin_registro_como_caja})
            filas.append({"entrepano": ent, "celdas": celdas})
        salida.append({"cuerpo": cu, "estante": cu.estante, "filas": filas, "tiene_cajas": bool(cajas)})
    # Como se ve en la sala: si el cuerpo 1 está a la derecha, los cuerpos de ese estante se dibujan al revés.
    ordenada, i = [], 0
    while i < len(salida):
        j = i
        while j < len(salida) and salida[j]["estante"].pk == salida[i]["estante"].pk:
            j += 1
        grupo = salida[i:j]
        ordenada += list(reversed(grupo)) if grupo[0]["estante"].sentido == Estante.Sentido.DER_IZQ else grupo
        i = j
    return ordenada


@consulta
def estanteria(request):
    # «Ver en la estantería» desde una caja o un documento: la vista de sala hace
    # el recorrido hasta esa caja solo en la pantalla de quien consulta.
    estado_led = None
    pk = request.GET.get("caja", "")
    if pk.isdigit():
        c = Caja.objects.select_related("cuerpo__estante").filter(pk=int(pk)).first()
        if c:
            estado_led = led.vista_previa(Configuracion.actual(), [{"caja": c, "estados": _estados_caja(c)}],
                                          mensaje=f"{c.signatura}, caja {c.numero}")
    return render(request, "acervo/estanteria.html", {
        "estantes": _mapa_estanteria(), "depositos": Deposito.objects.all(),
        "puede_iluminar": _puede_iluminar(request), "estado_led": estado_led,
    })


@requiere_descriptor
def estanteria_verificacion(request):
    """Recorrido digital desde el sistema (requisitos v2, 4.3): el equipo registra lo que encuentra en la sala."""
    if request.method == "POST":
        accion = request.POST.get("accion")
        try:
            if accion == "estante":
                est = get_object_or_404(Estante, pk=request.POST.get("estante"))
                numero_matriz = request.POST.get("numero_matriz", "").strip()
                cambios = sitio.configurar_estante(
                    est, int(request.POST.get("numero") or 0), int(numero_matriz) if numero_matriz.isdigit() else None,
                    request.POST.get("sentido", ""), request.POST.get("nombre", ""), usuario=request.user)
                if cambios:
                    res = plano.aplicar(usuario=request.user)
                    messages.success(request, "Estante guardado: " + "; ".join(cambios) + (
                        f". {len(res['reubicadas'])} cajas se reubicaron con la nueva lectura de la matriz."
                        if res["reubicadas"] else "."))
                else:
                    messages.info(request, "El estante no tenía cambios.")
            elif accion == "guardar":
                lugares, revisados = {}, set()
                for clave, valor in request.POST.items():
                    if clave.startswith("l_"):
                        cu, ent, pos = (int(x) for x in clave[2:].split("_"))
                        lugares[(cu, ent, pos)] = int(valor) if valor.isdigit() else None
                    elif clave.startswith("revisado_") and clave[9:].isdigit():
                        revisados.add(int(clave[9:]))
                inf = sitio.guardar(lugares, revisados, usuario=request.user)
                partes = [f"{len(inf['movidas'])} cajas cambiaron de lugar" if inf["movidas"] else "",
                          f"{len(inf['confirmadas'])} confirmadas" if inf["confirmadas"] else "",
                          f"{len(inf['sin_ubicar'])} quedaron sin ubicar" if inf["sin_ubicar"] else ""]
                partes = [p for p in partes if p]
                if partes:
                    messages.success(request, "Verificación guardada: " + ", ".join(partes) + ".")
                else:
                    messages.info(request, "No hubo cambios. Marque «Revisé este cuerpo» para confirmar lo que coincide.")
        except ValueError as exc:
            messages.error(request, str(exc))
        return redirect("acervo:verificacion")
    return render(request, "acervo/verificacion.html", {
        "estantes": sitio.mapa(), "opciones": sitio.opciones(), "sin_ubicar": sitio.sin_ubicar(),
        "historial": sitio.historial(), "hoy": timezone.localdate(), "sentidos": Estante.Sentido.choices,
    })


@consulta
def caja(request, pk):
    c = get_object_or_404(Caja.objects.select_related("cuerpo__estante__deposito", "fondo", "subseccion"), pk=pk)
    unidades = c.unidades.select_related("padre")
    if not _describe(request):
        unidades = unidades.filter(nivel_acceso=NivelAcceso.PUBLICO)
    # En el orden físico de la caja, como las filas de la matriz: legajo y consecutivo (decisión 8.1).
    unidades = sorted(unidades, key=lambda u: (codigos.numero_legajo(u.legajo), u.consecutivo or 0, u.orden, u.pk))
    destinos = []
    if _describe(request):
        # Solo cajas de la misma subsección: el código de cada documento lleva la suya (decisiones 8.1 y 8.7).
        destinos = (Caja.objects.filter(subseccion_id=c.subseccion_id) if c.subseccion_id
                    else Caja.objects.filter(subseccion__isnull=True))
        destinos = destinos.select_related("cuerpo__estante", "subseccion").order_by("numero")
    return render(request, "acervo/caja.html", {
        "c": c, "unidades": unidades, "destinos": destinos, "puede_iluminar": _puede_iluminar(request),
        "leds": c.indices_led(),
    })


@requiere_descriptor
@require_POST
def caja_mover(request, pk):
    """Pasa varios documentos de una caja a otra caja o a otro legajo. Cada uno recibe su código nuevo (P12)."""
    origen = get_object_or_404(Caja.objects.select_related("subseccion"), pk=pk)
    ids = {int(x) for x in request.POST.getlist("unidad") if x.isdigit()}
    valor = request.POST.get("destino", "")
    destino = (Caja.objects.select_related("cuerpo__estante", "subseccion").filter(pk=int(valor)).first()
               if valor.isdigit() else None)
    legajo = request.POST.get("legajo", "").strip()[:40]
    error = None
    if not ids:
        error = "Marque los documentos que va a mover."
    elif destino is None:
        error = "Elija la caja de destino."
    elif destino.subseccion_id != origen.subseccion_id:
        error = (f"La caja de destino debe ser de {origen.subseccion.titulo if origen.subseccion else 'la misma subsección'}: "
                 f"el código de cada documento lleva su subsección (decisiones 8.1 y 8.7).")
    elif destino.pk == origen.pk and not legajo:
        error = "Para dejarlos en esta misma caja, escriba el legajo de destino."
    if error:
        messages.error(request, error)
        return redirect("acervo:caja", pk=origen.pk)
    unidades = list(origen.unidades.filter(pk__in=ids, nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE]))
    # En su orden dentro de la caja: así toman en el destino los consecutivos siguientes en el mismo orden.
    unidades.sort(key=lambda u: (codigos.numero_legajo(u.legajo), u.consecutivo or 0, u.orden, u.pk))
    quien = permisos.nombre_de(request.user)
    with transaction.atomic():
        for u in unidades:
            antes = {"caja": str(origen), "legajo": u.legajo}
            u.caja = destino
            if legajo:
                u.legajo = legajo
            u.actualizado_por = quien
            u.save(update_fields=["caja", "legajo", "actualizado_por", "modificado"])
            auditoria.registrar(
                "edicion", f"Movió a la caja {destino.numero}, legajo {u.legajo or '—'}: {u.titulo[:100]}",
                usuario=request.user, objeto=u, datos={"campos": ["caja", "legajo"], "antes": antes},
            )
            codigos.recodificar(u, usuario=request.user, motivo="cambio de caja o legajo (P12)")
    n = len(unidades)
    lugar = f"al legajo {legajo} de la caja {destino.numero}" if legajo else f"a la caja {destino.numero}"
    messages.success(request, f"{n} documento{'s' if n != 1 else ''} pas{'aron' if n != 1 else 'ó'} {lugar}. Cada uno "
                              f"recibió su código nuevo y conserva el anterior en la ficha.")
    return redirect("acervo:caja", pk=destino.pk)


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
    cajas = {c.pk: c for c in Caja.objects.filter(pk__in=ids).select_related("cuerpo__estante")}
    grupos = []
    for i in ids:
        c = cajas.get(i)
        if c:
            grupos.append({"caja": c, "estados": _estados_caja(c) if request.POST.get("con_estado") else set()})
    estado = led.iluminar(cfg, grupos, mensaje=request.POST.get("mensaje", "")[:120])
    if request.headers.get("x-requested-with") == "fetch":
        return JsonResponse(estado)
    return volver_seguro(request, "acervo:estanteria")


@require_POST
def apagar(request):
    if not _puede_iluminar(request):
        return JsonResponse({"error": "No autorizado"}, status=403)
    estado = led.apagar(Configuracion.actual())
    if request.headers.get("x-requested-with") == "fetch":
        return JsonResponse(estado)
    return volver_seguro(request, "acervo:estanteria")


# ---------------------------------------------------------------------------
# Descripción (administrador y descriptores)
# ---------------------------------------------------------------------------
def _ultimo_de_la_caja(caja: Caja) -> UnidadDescripcion | None:
    """El último documento de la caja por legajo y consecutivo: la «fila de arriba» del documento que se agrega."""
    unidades = list(caja.unidades.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE]))
    unidades.sort(key=lambda x: (codigos.numero_legajo(x.legajo), x.consecutivo or 0, x.pk))
    return unidades[-1] if unidades else None


def _inicial_nueva(request) -> tuple[dict, str]:
    """Valores iniciales y aviso de una descripción nueva.

    * `?desde=<pk>` (*Registrar otro como este*, *Guardar y registrar otro*): lo que se repite del documento anterior.
    * `?caja=<pk>` (*Agregar documento a esta caja*): lo mismo, a partir del último documento de la caja.
    * `?padre=<pk>` (*Agregar documento a esta serie*): la serie y el nivel; bajo una serie o subserie, la unidad
      documental simple, que es el nivel de todo lo descrito.
    """
    modelo = caja = None
    if request.GET.get("desde", "").isdigit():
        modelo = get_object_or_404(UnidadDescripcion, pk=int(request.GET["desde"]))
    elif request.GET.get("caja", "").isdigit():
        caja = get_object_or_404(Caja.objects.select_related("cuerpo__estante", "subseccion"), pk=int(request.GET["caja"]))
        modelo = _ultimo_de_la_caja(caja)
    if modelo is not None and modelo.es_unidad:
        inicial = {c: getattr(modelo, c) for c in F.CAMPOS_QUE_SE_REPITEN}
        return inicial, (f"Este formulario trae la serie, la caja, el legajo y los datos generales de «{modelo.titulo[:90]}»"
                         f"{f' ({modelo.codigo_referencia})' if modelo.codigo_referencia else ''}. Revíselos y complete el "
                         f"título, las fechas, los folios y el contenido del documento nuevo.")
    if caja is not None:
        return ({"caja": caja, "nivel": Nivel.UNIDAD},
                f"Documento nuevo para la caja {caja.numero} ({caja.signatura}). Elija su serie en «Unidad superior».")
    if request.GET.get("padre", "").isdigit():
        padre = get_object_or_404(UnidadDescripcion, pk=int(request.GET["padre"]))
        if padre.nivel in (Nivel.SERIE, Nivel.SUBSERIE, Nivel.EXPEDIENTE):
            nivel = Nivel.UNIDAD
        else:
            orden = [n.value for n in Nivel]
            nivel = orden[min(orden.index(padre.nivel) + 1, len(orden) - 1)]
        return {"padre": padre, "nivel": nivel, "productor": padre.productor, "caja": None}, ""
    return {}, ""


@requiere_descriptor
def unidad_editar(request, pk=None):
    u = get_object_or_404(UnidadDescripcion, pk=pk) if pk else None
    inicial, aviso = _inicial_nueva(request) if u is None else ({}, "")
    # El estado previo se toma antes de validar: la validación copia los datos nuevos en la instancia.
    previo = ({c: str(getattr(u, c)) for c in F.UnidadForm.Meta.fields} | {"_caja": u.caja_id,
              "_sensible": u.datos_sensibles}) if u else None
    form = F.UnidadForm(request.POST or None, instance=u, initial=inicial)
    if request.method == "POST" and form.is_valid():
        antes = {c: previo[c] for c in form.changed_data} if u else {}
        ubicacion_antes = (previo["_caja"], previo["legajo"]) if u else None
        sensible_antes = previo["_sensible"] if u else False
        quien = permisos.nombre_de(request.user)
        obj = form.save(commit=False)
        if u is None:
            obj.descrito_por, obj.descrito_en = quien, timezone.localdate()  # pregunta 8.5
        obj.actualizado_por = quien
        obj.save()
        auditoria.registrar(
            "edicion" if u else "creacion", f"{'Editó' if u else 'Creó'}: {obj.titulo[:120]}", usuario=request.user,
            objeto=obj, datos={"campos": form.changed_data, "antes": antes},
        )
        cambio_ubicacion = ubicacion_antes is None or ubicacion_antes != (obj.caja_id, obj.legajo)
        # Una serie de otra subsección también cambia el código; dentro de la misma subsección no cambia (P12).
        if obj.es_unidad and (cambio_ubicacion or "padre" in form.changed_data):
            motivo = ("unidad nueva" if u is None else "cambio de caja o legajo (P12)" if cambio_ubicacion
                      else "cambio de subsección (P12)")
            if codigos.recodificar(obj, usuario=request.user, motivo=motivo):
                messages.info(request, f"Código de referencia asignado: {obj.codigo_referencia}.")
        if obj.datos_sensibles != sensible_antes:
            sensibles.marcar(obj, obj.datos_sensibles, obj.motivo_sensible, usuario=request.user, antes=sensible_antes)
        # La TCA del equipo (INS.05) también rige lo que se registra o se reclasifica a mano (4.6): respeta las marcas
        # del archivista y las excepciones.
        if obj.es_unidad and (u is None or {"padre", "tipo_documental"} & set(form.changed_data)):
            res = tca.aplicar(usuario=request.user, unidades=UnidadDescripcion.objects.filter(pk=obj.pk))
            if res["marcadas"]:
                messages.info(request, "La tabla de control de acceso del equipo (INS.05) clasifica esta serie: la unidad "
                                       "queda en versión pública. Si no tiene datos sensibles, haga una excepción con su "
                                       "motivo en la ficha, en «Datos sensibles».")
            elif res["quitadas"]:
                messages.info(request, "La unidad ya no está en una serie que la TCA clasifique: salió de la versión "
                                       "pública.")
        messages.success(request, "Descripción guardada.")
        if request.POST.get("siguiente") == "1":
            return redirect(f"{reverse('acervo:unidad_nueva')}?desde={obj.pk}")
        return redirect(obj)
    return render(request, "acervo/unidad_form.html", {"form": form, "u": u, "aviso": aviso})


@requiere_admin
@require_POST
def unidad_eliminar(request, pk):
    u = get_object_or_404(UnidadDescripcion, pk=pk)
    destino = u.padre.get_absolute_url() if u.padre else reverse("acervo:explorar")
    try:
        titulo, codigo = u.titulo, u.codigo_referencia
        u.delete()
        auditoria.registrar("eliminacion", f"Eliminó: {titulo[:120]}", usuario=request.user,
                            datos={"id": pk, "codigo": codigo})
        messages.success(request, "Descripción eliminada.")
    except ProtectedError:
        messages.error(request, "No se puede eliminar: tiene descripciones dependientes.")
        destino = u.get_absolute_url()
    return redirect(destino)


@requiere_descriptor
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


@requiere_descriptor
@require_POST
def unidad_sensible(request, pk):
    """Marca o quita la marca de datos sensibles (4.6). Solo una persona del equipo la pone."""
    u = get_object_or_404(UnidadDescripcion, pk=pk)
    marcar = request.POST.get("marcar") == "1"
    motivo = request.POST.get("motivo", "").strip()
    excepcion = sensibles.es_excepcion(u, marcar)
    if marcar and not motivo:
        messages.error(request, "Indique el motivo de la marca de datos sensibles.")
    elif excepcion and not motivo:
        messages.error(request, "La TCA del equipo clasifica esta unidad. Para quitar la versión pública, escriba el "
                                "motivo de la excepción.")
    else:
        sensibles.marcar(u, marcar, motivo, usuario=request.user)
        messages.success(request, "Marca de datos sensibles guardada." if marcar else (
            "Excepción a la TCA registrada: la unidad se ve completa en el catálogo." if excepcion
            else "Se quitó la marca de datos sensibles."))
    return volver_seguro(request, u.get_absolute_url())


@requiere_descriptor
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


@requiere_descriptor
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


@requiere_descriptor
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


@xframe_options_sameorigin  # el visor muestra los PDF en un marco de la misma página (F-08)
@consulta
def objeto_ver(request, pk):
    o = get_object_or_404(ObjetoDigital.objects.select_related("unidad"), pk=pk)
    if (o.unidad.es_restringida or o.unidad.datos_sensibles) and not _describe(request):
        raise Http404
    return FileResponse(o.archivo.open("rb"), filename=Path(o.archivo.name).name)


@requiere_descriptor
def calidad(request):
    tipo = request.GET.get("tipo", "")
    qs = UnidadDescripcion.objects.exclude(alertas_calidad=[]).select_related("caja__cuerpo__estante").order_by("orden", "id")
    filas = []
    for u in qs:
        alertas = [a for a in u.alertas_calidad if not tipo or a.get("tipo") == tipo]
        if alertas:
            filas.append((u, alertas))
    return render(request, "acervo/calidad.html", {
        "filas": filas[:400], "total": len(filas), "tipos": estadisticas.alertas_por_tipo().most_common(), "tipo": tipo,
        "informe": estadisticas.ultimo_informe(),
    })


@requiere_descriptor
@require_POST
def calidad_resolver(request, pk):
    u = get_object_or_404(UnidadDescripcion, pk=pk)
    indice = request.POST.get("indice", "")
    if indice.isdigit() and int(indice) < len(u.alertas_calidad):
        resuelta = u.alertas_calidad.pop(int(indice))
        u.save(update_fields=["alertas_calidad", "modificado"])
        auditoria.registrar("calidad", f"Observación resuelta en {u.codigo_referencia}: {resuelta.get('tipo')}",
                            usuario=request.user, objeto=u, datos=resuelta)
    return volver_seguro(request, "acervo:calidad")


@requiere_descriptor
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
DURACION_REVISION = 1800


def _preparar_excel(request, datos):
    archivo = datos["archivo"]
    carpeta = settings.INSTANCIA_DIR / "tmp"
    for viejo in carpeta.glob("revision-excel-*.xlsx"):
        if not viejo.name.endswith(".confirmando.xlsx"):
            try:
                if viejo.stat().st_mtime < time.time() - DURACION_REVISION:
                    viejo.unlink(missing_ok=True)
            except FileNotFoundError:
                pass
    opciones = {"nombre_archivo": archivo.name, "reemplazar": datos["reemplazar"],
                "forzar_reemplazo": datos["reemplazar"] and datos["forzar_reemplazo"],
                "subseccion_clave": datos["subseccion"] or None}
    with tempfile.NamedTemporaryFile(prefix="revision-excel-", suffix=".xlsx", dir=carpeta, delete=False) as tmp:
        ruta = Path(tmp.name)
        for bloque in archivo.chunks():
            tmp.write(bloque)
    try:
        filas = importar_matriz(ruta, vista_previa=True, **opciones)
        if not filas:
            raise ValueError("No se encontraron filas de datos. Reemplace el ejemplo desde la fila 11.")
        resumen = Counter(f["estado"] for f in filas)
        token = signing.dumps({"usuario": request.user.pk, "nombre": ruta.name, "opciones": opciones,
                               "huella": hashlib.sha256(ruta.read_bytes()).hexdigest()}, salt="revision-excel")
        return {"filas": filas, "resumen": dict(resumen), "token": token, "nombre": archivo.name,
                "reemplazar": opciones["reemplazar"], "forzar": opciones["forzar_reemplazo"],
                "nuevas": resumen["Nueva"]}
    except Exception:
        ruta.unlink(missing_ok=True)
        raise


def _confirmar_excel(request):
    try:
        datos = signing.loads(request.POST["token"], salt="revision-excel", max_age=DURACION_REVISION)
    except signing.BadSignature as exc:
        raise ValueError("La revisión venció o es inválida. Vuelva a cargar el Excel.") from exc
    ruta = settings.INSTANCIA_DIR / "tmp" / datos["nombre"]
    if datos["usuario"] != request.user.pk or not ruta.is_file():
        raise ValueError("Esta revisión ya no está disponible. Vuelva a cargar el archivo.")
    if request.POST.get("cancelar"):
        ruta.unlink(missing_ok=True)
        return None
    opciones = datos["opciones"]
    seleccion = {int(f) for f in request.POST.getlist("fila")}
    if opciones["reemplazar"]:
        if request.POST.get("confirmacion") != "REEMPLAZAR":
            raise ValueError("Para sustituir un corte completo debe escribir REEMPLAZAR.")
        seleccion = set()
    elif not seleccion:
        raise ValueError("Seleccione al menos una fila nueva.")
    # Reclamar el archivo una sola vez, también si se duplica el envío del formulario.
    archivo = ruta.with_suffix(".confirmando.xlsx")
    ruta.rename(archivo)
    try:
        if hashlib.sha256(archivo.read_bytes()).hexdigest() != datos["huella"]:
            raise ValueError("El archivo cambió durante la revisión.")
        revisadas = importar_matriz(archivo, vista_previa=True, **opciones)
        if not opciones["reemplazar"] and not seleccion <= {r["fila"] for r in revisadas if r["estado"] == "Nueva"}:
            raise ValueError("Hay coincidencias o errores en la selección. Repita la revisión.")
        copia = respaldo.crear_respaldo(Configuracion.actual(), usuario=request.user)
        if not respaldo.verificar(copia)["ok"]:
            raise ValueError("No se pudo verificar el respaldo previo.")
        informe = importar_matriz(archivo, usuario=request.user, seleccion=seleccion, **opciones)
        resultado = "Se importó 1 unidad" if informe.creados == 1 else f"Se importaron {informe.creados} unidades"
        messages.success(request, f"{resultado}. Respaldo previo {copia.name}.")
        return informe.como_dict()
    finally:
        archivo.unlink(missing_ok=True)


@requiere_admin
def importar(request):
    confirmar = request.method == "POST" and "token" in request.POST
    form = F.ImportarForm() if confirmar else F.ImportarForm(request.POST or None, request.FILES or None)
    informe = revision = None
    try:
        if confirmar:
            informe = _confirmar_excel(request)
        elif request.method == "POST" and form.is_valid():
            revision = _preparar_excel(request, form.cleaned_data)
    except ValueError as exc:
        messages.error(request, f"No se importó: {exc}")
    except Exception as exc:
        messages.error(request, f"No se pudo importar: {exc}")
    return render(request, "acervo/importar.html", {"form": form, "informe": informe, "revision": revision,
                   "lotes": LoteImportacion.objects.all()[:10]})


@requiere_admin
def plantilla_descargar(request):
    from .services import plantilla

    datos = plantilla.generar()
    r = HttpResponse(datos, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    r["Content-Disposition"] = 'attachment; filename="plantilla_carga_sgd_acervo.xlsx"'
    return r


@requiere_admin
def exportar(request, formato=None):
    fondos = UnidadDescripcion.objects.filter(nivel=Nivel.FONDO)
    if formato is None:
        return render(request, "acervo/exportar.html", {
            "fondos": fondos, "subsecciones": UnidadDescripcion.objects.filter(nivel=Nivel.SUBSECCION).order_by("orden")})
    fondo = fondos.filter(pk=request.GET.get("fondo")).first() if request.GET.get("fondo", "").isdigit() else None
    sub = (UnidadDescripcion.objects.filter(nivel=Nivel.SUBSECCION, pk=request.GET["subseccion"]).first()
           if request.GET.get("subseccion", "").isdigit() else None)
    marca = timezone.localtime().strftime("%Y%m%d")
    sufijo = f"_{fondo.sigla.lower()}" if fondo and fondo.sigla else ""
    if sub is not None:
        sufijo += f"_{sub.sigla.lower()}"
    if formato == "fuid":
        datos, nombre, tipo = exportador.fuid_xlsx(fondo, subseccion=sub), f"FUID{sufijo}_{marca}.xlsx", XLSX
    elif formato == "ccd":
        datos, nombre, tipo = exportador.ccd_xlsx(fondo), f"CCD{sufijo}_{marca}.xlsx", XLSX
    elif formato == "tca":
        datos, nombre, tipo = exportador.tca_xlsx(fondo), f"TCA{sufijo}_{marca}.xlsx", XLSX
    elif formato == "banter":
        from .services import banter

        datos, nombre, tipo = banter.xlsx(), f"BANTER_{marca}.xlsx", XLSX
    elif formato == "ead":
        from .services import ead

        raiz = fondo or fondos.first()
        if raiz is None:
            raise Http404
        # Versión pública: sin nombres ni contenido de las unidades con datos sensibles (4.6).
        datos, nombre, tipo = ead.generar(raiz, publico=True), f"EAD{sufijo}_{marca}.xml", "application/xml"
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


XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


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
            elif accion == "probar":
                # Prueba formal de restauración (RNF-04): se restaura en una carpeta aparte, sin tocar los datos.
                nombre = Path(request.POST.get("nombre", "")).name
                ruta = respaldo.carpeta_destino(cfg) / nombre if nombre else None
                ronda = int(request.POST["ronda"]) if request.POST.get("ronda") in ("1", "2") else None
                prueba = respaldo.probar_restauracion(ruta, usuario=request.user, ronda=ronda, config=cfg)
                if prueba["ok"]:
                    messages.success(request, f"Prueba de restauración correcta ({prueba['ronda_texto']}). "
                                              f"Informe: {Path(prueba['informe_html']).name}")
                else:
                    messages.error(request, "La prueba de restauración encontró errores: " + "; ".join(
                        c["nombre"] for c in prueba["comprobaciones"] if not c["ok"]))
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
        "pruebas": respaldo.historial_pruebas(),
    })


@requiere_admin
def respaldo_descargar(request, nombre):
    ruta = respaldo.carpeta_destino(Configuracion.actual()) / Path(nombre).name
    if not ruta.exists():
        raise Http404
    return FileResponse(open(ruta, "rb"), as_attachment=True, filename=ruta.name)


def _etiqueta_campo(nombre: str) -> str:
    """Nombre legible de un campo de la descripción, para la bitácora."""
    try:
        return str(UnidadDescripcion._meta.get_field(nombre).verbose_name)
    except Exception:  # noqa: BLE001 — un campo que ya no existe se muestra con su nombre
        return nombre


@requiere_admin
def auditoria_vista(request):
    verificacion = auditoria.verificar_cadena() if request.GET.get("verificar") else None
    eventos = EventoAuditoria.objects.all()
    if request.GET.get("accion"):
        eventos = eventos.filter(accion=request.GET["accion"])
    if request.GET.get("usuario"):
        eventos = eventos.filter(usuario=request.GET["usuario"])
    eventos = list(eventos[:300])
    for e in eventos:
        # Valores anteriores de una edición: con ellos se deshace un cambio a mano (no hay borrados ni cambios sin rastro).
        antes = (e.datos or {}).get("antes")
        e.anteriores = ([(_etiqueta_campo(c), "" if v in (None, "None") else v) for c, v in antes.items()]
                        if isinstance(antes, dict) else [])
    return render(request, "acervo/auditoria.html", {
        "eventos": eventos, "verificacion": verificacion,
        "acciones": EventoAuditoria.objects.values_list("accion", flat=True).distinct().order_by("accion"),
        "usuarios": EventoAuditoria.objects.exclude(usuario="").values_list("usuario", flat=True).distinct().order_by("usuario"),
    })


# ---------------------------------------------------------------------------
# Usuarios (pregunta 8.6): administrador y una cuenta de descriptor por persona
# ---------------------------------------------------------------------------
def _puede_tocar(request, cuenta) -> bool:
    """El administrador no toca cuentas de desarrollador; nadie se desactiva ni se quita el rol a sí mismo."""
    return permisos.es_desarrollador(request.user) or not cuenta.is_superuser


@requiere_admin
def usuarios(request):
    User = get_user_model()
    roles = permisos.ROLES_ASIGNABLES[permisos.rol(request.user)]
    form = F.UsuarioForm(request.POST or None, roles=roles)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            nuevo = User.objects.create_user(
                form.cleaned_data["usuario"], "", form.cleaned_data["clave"],
                first_name=form.cleaned_data["nombres"], last_name=form.cleaned_data["apellidos"],
            )
            rol = form.cleaned_data["rol"]
            permisos.asignar_rol(nuevo, rol)
            auditoria.registrar("usuarios", f"Creó la cuenta de {permisos.NOMBRES_ROL[rol].lower()} «{nuevo.username}»",
                                usuario=request.user, objeto=nuevo, datos={"nombre": nuevo.get_full_name(), "rol": rol})
        messages.success(request, f"Cuenta «{nuevo.username}» creada con el rol {permisos.NOMBRES_ROL[rol]}.")
        return redirect("acervo:usuarios")
    lista = list(User.objects.order_by("-is_superuser", "-is_active", "username").prefetch_related("groups"))
    if not permisos.es_desarrollador(request.user):
        lista = [x for x in lista if not x.is_superuser]
    for x in lista:
        x.rol_sgd = permisos.rol_de_cuenta(x)
        x.nombre_rol = permisos.NOMBRES_ROL.get(x.rol_sgd, "Sin rol")
        x.tocable = _puede_tocar(request, x) and x.pk != request.user.pk
    return render(request, "acervo/usuarios.html", {
        "form": form, "lista": lista, "form_clave": F.ClaveForm(),
        "roles": [(r, permisos.NOMBRES_ROL[r]) for r in roles],
    })


@requiere_admin
@require_POST
def usuario_estado(request, pk):
    User = get_user_model()
    usuario = get_object_or_404(User, pk=pk)
    if not _puede_tocar(request, usuario) or usuario.pk == request.user.pk:
        messages.error(request, "Esta cuenta no se desactiva desde aquí." if usuario.pk != request.user.pk
                       else "No puede desactivar su propia cuenta.")
        return redirect("acervo:usuarios")
    usuario.is_active = not usuario.is_active
    usuario.save(update_fields=["is_active"])
    auditoria.registrar("usuarios", f"{'Reactivó' if usuario.is_active else 'Desactivó'} la cuenta «{usuario.username}»",
                        usuario=request.user, objeto=usuario)
    messages.success(request, f"Cuenta «{usuario.username}» {'reactivada' if usuario.is_active else 'desactivada'}.")
    return redirect("acervo:usuarios")


@requiere_admin
@require_POST
def usuario_rol(request, pk):
    """Cambia el rol de una cuenta sin borrarla (Descriptor, Administrador; el desarrollador también Desarrollador)."""
    User = get_user_model()
    cuenta = get_object_or_404(User, pk=pk)
    nuevo = request.POST.get("rol", "")
    permitidos = permisos.ROLES_ASIGNABLES[permisos.rol(request.user)]
    if nuevo not in permitidos or not _puede_tocar(request, cuenta) or cuenta.pk == request.user.pk:
        messages.error(request, "No se puede cambiar el rol de esa cuenta." if cuenta.pk != request.user.pk
                       else "No puede cambiar su propio rol.")
        return redirect("acervo:usuarios")
    antes = permisos.rol_de_cuenta(cuenta)
    if antes != nuevo:
        permisos.asignar_rol(cuenta, nuevo)
        auditoria.registrar("usuarios", f"Cambió el rol de «{cuenta.username}»: {permisos.NOMBRES_ROL.get(antes, 'sin rol')} "
                                        f"→ {permisos.NOMBRES_ROL[nuevo]}", usuario=request.user, objeto=cuenta,
                            datos={"antes": antes, "despues": nuevo})
        messages.success(request, f"«{cuenta.username}» ahora tiene el rol {permisos.NOMBRES_ROL[nuevo]}.")
    return redirect("acervo:usuarios")


@requiere_admin
@require_POST
def usuario_clave(request, pk):
    User = get_user_model()
    usuario = get_object_or_404(User, pk=pk)
    if not _puede_tocar(request, usuario):
        messages.error(request, "La contraseña de esa cuenta no se cambia desde aquí.")
        return redirect("acervo:usuarios")
    form = F.ClaveForm(request.POST, usuario=usuario)
    if form.is_valid():
        usuario.set_password(form.cleaned_data["clave"])
        usuario.save(update_fields=["password"])
        auditoria.registrar("usuarios", f"Cambió la contraseña de «{usuario.username}»", usuario=request.user, objeto=usuario)
        messages.success(request, f"Contraseña de «{usuario.username}» cambiada.")
    else:
        messages.error(request, " ".join(e for errores in form.errors.values() for e in errores))
    return redirect("acervo:usuarios")


# ---------------------------------------------------------------------------
# Configuración, LED e IA
# ---------------------------------------------------------------------------
@requiere_admin
def institucion(request):
    """Institución y acceso (administrador): nombres, logo, consulta pública y fotografías."""
    from .services import fotografias

    cfg = Configuracion.actual()
    form = F.InstitucionForm(request.POST or None, request.FILES or None, instance=cfg)
    if request.method == "POST":
        accion = request.POST.get("accion", "guardar")
        if request.POST.get("quitar") == "logo":
            cfg.logo.delete(save=False)
            cfg.logo = ""
            cfg.save()
            auditoria.registrar("configuracion", "Quitó el logo institucional", usuario=request.user)
            return redirect("acervo:institucion")
        if accion == "foto_subir":
            try:
                nombre = fotografias.subir(request.FILES.get("foto"), request.POST.get("credito", ""),
                                           usuario=request.user)
                messages.success(request, f"Fotografía «{nombre}» agregada.")
            except ValueError as exc:
                messages.error(request, str(exc))
            return redirect("acervo:institucion")
        if accion == "foto_retirar":
            try:
                fotografias.retirar(request.POST.get("nombre", ""), usuario=request.user)
                messages.success(request, "Fotografía retirada (queda en la carpeta «retiradas»).")
            except ValueError as exc:
                messages.error(request, str(exc))
            return redirect("acervo:institucion")
        if form.is_valid():
            form.save()
            auditoria.registrar("configuracion", "Institución y acceso actualizados", usuario=request.user,
                                datos={"campos": form.changed_data})
            messages.success(request, "Institución y acceso guardados.")
            return redirect("acervo:institucion")
    return render(request, "acervo/institucion.html", {
        "form": form, "fotos": fotografias.lista(), "carpeta": fotografias.carpeta(),
    })


@requiere_desarrollador
def configuracion(request):
    """Apariencia técnica (modo desarrollador)."""
    cfg = Configuracion.actual()
    form = F.ApariencaForm(request.POST or None, request.FILES or None, instance=cfg)
    if request.method == "POST":
        if request.POST.get("quitar") == "fondo":
            cfg.fondo.delete(save=False)
            cfg.fondo = ""
            cfg.save()
            return redirect("acervo:configuracion")
        if form.is_valid():
            form.save()
            auditoria.registrar("configuracion", "Apariencia técnica actualizada", usuario=request.user,
                                datos={"campos": form.changed_data})
            messages.success(request, "Apariencia guardada.")
            return redirect("acervo:configuracion")
    from .services import diagnostico

    return render(request, "acervo/configuracion.html", {"form": form, "diagnostico": diagnostico.ultimo()})


@requiere_desarrollador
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
            cajas = list(Caja.objects.select_related("cuerpo__estante").order_by("cuerpo", "entrepano", "posicion"))
            threading.Thread(target=led.recorrido_prueba, args=(cfg, cajas), daemon=True).start()
            prueba = f"Recorrido iniciado sobre {len(cajas)} cajas."
    cuerpos = Cuerpo.objects.select_related("estante__deposito").annotate(n=Count("cajas"))
    return render(request, "acervo/panel_led.html", {
        "form": form, "prueba": prueba, "cuerpos": cuerpos, "colores": cfg.colores_led(),
        "total_leds": sum(c.total_leds for c in cuerpos),
        "etiquetas_color": {
            "ubicacion": "Ubicación principal", "varias": "Otras coincidencias", "en_consulta": "Documento en consulta",
            "restringido": "Acceso restringido (parpadea)", "intervencion": "Restauración / digitalización",
        },
    })


@requiere_desarrollador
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


def _guardar_simple(request, form_cls, instancia, titulo_nuevo, titulo_editar, ayuda, accion, volver):
    form = form_cls(request.POST or None, instance=instancia)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        auditoria.registrar("estanteria", f"{accion}: {obj}", usuario=request.user, objeto=obj,
                            datos={"campos": form.changed_data})
        messages.success(request, f"{accion}.")
        return obj, None
    return None, render(request, "acervo/form_simple.html", {
        "form": form, "titulo": titulo_editar if instancia else titulo_nuevo, "ayuda": ayuda, "volver": volver,
    })


@requiere_desarrollador
def estante_editar(request, pk=None):
    e = get_object_or_404(Estante, pk=pk) if pk else None
    obj, respuesta = _guardar_simple(
        request, F.EstanteForm, e, "Nuevo estante", "Editar estante",
        "El estante es el tramo completo de estantería, con el número que usa el equipo en la signatura (decisión 8.2). "
        "La geometría y las luces se definen en cada cuerpo. El número, cómo lo nombra la matriz vieja y el lado del "
        "cuerpo 1 también se ajustan en Estantería → Recorrido digital.", "Estante guardado",
        reverse("acervo:estanteria"))
    return respuesta or redirect("acervo:estanteria")


@requiere_desarrollador
def cuerpo_editar(request, pk=None):
    c = get_object_or_404(Cuerpo, pk=pk) if pk else None
    obj, respuesta = _guardar_simple(
        request, F.CuerpoForm, c, "Nuevo cuerpo", "Editar cuerpo",
        "El cuerpo es cada módulo vertical del estante, numerado de izquierda a derecha. Defina sus entrepaños, las "
        "cajas por entrepaño y cómo pasa la tira LED: el sistema calcula el LED de cada caja.", "Cuerpo guardado",
        reverse("acervo:panel_led"))
    return respuesta or redirect("acervo:panel_led")


@requiere_admin
def caja_editar(request, pk=None):
    c = get_object_or_404(Caja, pk=pk) if pk else None
    numero_antes = c.numero if c else None
    inicial = {k: request.GET[k] for k in ("cuerpo", "entrepano", "posicion") if request.GET.get(k, "").isdigit()}
    form = F.CajaForm(request.POST or None, instance=c, initial=inicial)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if c is None or {"cuerpo", "entrepano", "posicion"} & set(form.changed_data):
            # Quien la ubica a mano sabe dónde está: queda verificada y el plano ya no la mueve.
            obj.ubicacion_estado = Caja.EstadoUbicacion.VERIFICADA
            obj.verificada_el = timezone.localdate()
            obj.verificada_por = (request.user.get_full_name() or request.user.username)[:150]
        obj.save()
        auditoria.registrar("estanteria", f"Caja guardada: {obj.ubicacion_texto}", usuario=request.user, objeto=obj,
                            datos={"campos": form.changed_data, "estado": obj.ubicacion_estado,
                                   **({"numero_anterior": numero_antes} if "numero" in form.changed_data else {})})
        if c is not None and {"cuerpo", "entrepano", "posicion"} & set(form.changed_data):
            messages.info(request, "La caja quedó verificada en su nuevo lugar: el plano ya no la mueve al reimportar.")
        if c is not None and "numero" in form.changed_data:
            # El número de la caja va en el código de sus documentos (P12): cambia esa parte y se guarda el anterior.
            n = codigos.recodificar_caja(obj, usuario=request.user,
                                         motivo=f"la caja {numero_antes} pasó a ser la caja {obj.numero} (P12)")
            if n:
                messages.info(request, f"{n} documento{'s' if n != 1 else ''} de la caja recibi{'eron' if n != 1 else 'ó'} "
                                       f"el código con el número nuevo; el anterior queda en cada ficha. "
                                       f"Imprima de nuevo el rótulo de la caja.")
        messages.success(request, "Caja guardada.")
        return redirect("acervo:caja", pk=obj.pk)
    return render(request, "acervo/form_simple.html", {
        "form": form, "titulo": "Editar caja" if c else "Nueva caja", "volver": reverse("acervo:estanteria"),
    })


# ---------------------------------------------------------------------------
# Documentación integrada
# ---------------------------------------------------------------------------
DOCS = [
    ("analisis", "Análisis del acervo", "02-analisis-del-acervo.md", False),
    ("arquitectura", "Arquitectura", "03-arquitectura.md", True),
    ("normativa", "Marco normativo", "04-marco-normativo.md", False),
    ("instalacion", "Instalación y operación", "05-instalacion.md", True),
    ("led", "Navegación lumínica (pantalla y luces)", "06-hardware-led.md", True),
    ("ia", "IA local", "07-ia-local.md", True),
    ("diccionario", "Diccionario de datos", None, True),
    ("pruebas", "Registro de pruebas", "08-registro-de-pruebas.md", True),
    ("pgd", "Componente tecnológico del PGD", "09-componente-tecnologico-pgd.md", True),
]


MANUALES = [
    # (rol, código, título, archivo)
    (permisos.PUBLICO, "MAN-01", "Manual de consulta libre", "MAN-01_consulta-libre.md"),
    (permisos.DESCRIPTOR, "MAN-02", "Manual del descriptor", "MAN-02_descriptor.md"),
    (permisos.ADMINISTRADOR, "MAN-03", "Manual del administrador", "MAN-03_administrador.md"),
    (permisos.DESARROLLADOR, "MAN-04", "Manual del desarrollador", "MAN-04_desarrollador.md"),
]


@consulta
def manual(request, rol=None):
    """Manual del rol de la sesión, a un clic desde cualquier página; cada rol ve también los de los roles de abajo."""
    import markdown

    propio = permisos.rol(request.user)
    orden = [m[0] for m in MANUALES]
    permitidos = MANUALES[:orden.index(propio) + 1]
    elegido = next((m for m in permitidos if m[0] == (rol or propio)), None)
    if elegido is None:
        raise Http404
    texto = (Path(settings.SGD_DOCS_DIR) / "manuales" / elegido[3]).read_text(encoding="utf-8")
    md = markdown.Markdown(extensions=["tables", "toc", "attr_list", "sane_lists"],
                           extension_configs={"toc": {"toc_depth": "2-3"}})
    html = md.convert(texto)
    return render(request, "acervo/manual.html", {
        "html": html, "toc": md.toc, "actual": elegido, "manuales": permitidos, "propio": propio,
    })


def fotografia(request, nombre):
    """Fotografía de la pantalla de ingreso. Solo sirve imágenes de la carpeta de fotografías."""
    from .services import fotografias

    ruta = fotografias.ruta_segura(nombre)
    if ruta is None:
        raise Http404
    import mimetypes

    respuesta = FileResponse(ruta.open("rb"), content_type=mimetypes.guess_type(ruta.name)[0] or "image/jpeg")
    respuesta["Cache-Control"] = "public, max-age=3600"
    return respuesta


@consulta
def docs(request, slug="analisis"):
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
            "lugares": estadisticas.top_terminos("lugar"), "temas": estadisticas.top_terminos("tema"),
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
