"""BANTER (3.2), instrumentos archivísticos, listas controladas (RF-05, P21) y rótulos de caja (RF-20)."""
from __future__ import annotations

import mimetypes
from pathlib import Path

from django.contrib import messages
from django.db.models import Count
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import forms as F
from . import permisos
from .models import Caja, Instrumento, Nivel, Termino, UnidadDescripcion, VersionInstrumento
from .permisos import requiere_admin, requiere_descriptor
from .services import auditoria, banter, instrumentos as srv_instrumentos, rotulos, tca
from .views import consulta, volver_seguro


# ---------------------------------------------------------------------------
# BANTER
# ---------------------------------------------------------------------------
@requiere_descriptor
def banter_vista(request):
    tipo = request.GET.get("tipo", "")
    estado = request.GET.get("estado", "")
    terminos = Termino.objects.filter(tipo__in=Termino.TIPOS_BANTER)
    if tipo in {t.value for t in Termino.TIPOS_BANTER}:
        terminos = terminos.filter(tipo=tipo)
    if estado == "borrador":
        terminos = terminos.filter(validado=False)
    elif estado == "validado":
        terminos = terminos.filter(validado=True)
    conteo = banter.unidades_por_termino()
    filas = [(t, conteo.get(t.pk, 0)) for t in terminos.exclude(banter.en_arbol()).order_by("tipo", "termino")]
    resumen = Termino.objects.filter(tipo__in=Termino.TIPOS_BANTER).exclude(banter.en_arbol()).values(
        "tipo", "validado").annotate(n=Count("id"))
    instructivo = Instrumento.objects.filter(modulo=Instrumento.Modulo.BANTER, activo=True).first()
    return render(request, "acervo/banter.html", {
        "filas": filas, "tipo": tipo, "estado": estado, "tipos": [(t.value, t.label) for t in Termino.TIPOS_BANTER],
        "borradores": sum(r["n"] for r in resumen if not r["validado"]),
        "validados": sum(r["n"] for r in resumen if r["validado"]),
        "arbol": banter.arbol(), "instructivo": instructivo,
        "tca_instrumento": tca.instrumento_tca(),
    })


@requiere_descriptor
@require_POST
def banter_proponer(request):
    creados = banter.proponer(usuario=request.user)
    total = sum(creados.values())
    messages.success(request, f"{total} término{'s' if total != 1 else ''} propuesto{'s' if total != 1 else ''} en borrador."
                     if total else "No hay términos nuevos para proponer.")
    return redirect("acervo:banter")


@requiere_descriptor
@require_POST
def banter_validar(request, pk):
    t = get_object_or_404(Termino, pk=pk, tipo__in=Termino.TIPOS_BANTER)
    if not t.definicion.strip():
        messages.error(request, f"Escriba la definición de «{t.termino}» antes de validarlo.")
        return redirect("acervo:termino_editar", pk=t.pk)
    t.validado = True
    t.save(update_fields=["validado"])
    auditoria.registrar("banter", f"Validó el término «{t.termino}» ({t.get_tipo_display()})", usuario=request.user, objeto=t)
    messages.success(request, f"«{t.termino}» validado.")
    return volver_seguro(request, "acervo:banter")


@requiere_descriptor
def termino_editar(request, pk=None, lista=False):
    t = get_object_or_404(Termino, pk=pk) if pk else None
    if t is not None:
        lista = t.tipo in {x.value for x in Termino.TIPOS_LISTA}
    elif request.GET.get("tipo") in {x.value for x in Termino.TIPOS_LISTA}:
        lista = True
    inicial = {"tipo": request.GET.get("tipo")} if request.GET.get("tipo") else {}
    form = F.TerminoForm(request.POST or None, instance=t, initial=inicial, lista=lista)
    volver = reverse("acervo:listas" if lista else "acervo:banter")
    if request.method == "POST" and form.is_valid():
        antes = {c: str(getattr(t, c)) for c in form.changed_data} if t else {}
        obj = form.save()
        auditoria.registrar("listas" if lista else "banter",
                            f"{'Editó' if t else 'Agregó'} «{obj.termino}» ({obj.get_tipo_display()})",
                            usuario=request.user, objeto=obj, datos={"campos": form.changed_data, "antes": antes})
        messages.success(request, "Término guardado.")
        if not lista and {"acceso", "padre", "termino", "activo"} & set(form.changed_data):
            res = tca.aplicar(usuario=request.user)
            if res["marcadas"] or res["quitadas"]:
                messages.info(request, f"TCA aplicada: {res['marcadas']} unidades en versión pública, "
                                       f"{res['quitadas']} marcas retiradas.")
        return redirect(volver)
    return render(request, "acervo/form_simple.html", {
        "form": form, "titulo": ("Editar " if t else "Nuevo ") + ("valor de lista" if lista else "término del BANTER"),
        "ayuda": ("Los valores no se borran: desactívelos para que no aparezcan en el formulario (las unidades que ya "
                  "los usan los conservan)." if lista else
                  "El término queda en borrador hasta que una persona del equipo escribe la definición y lo valida."),
        "volver": volver,
    })


# ---------------------------------------------------------------------------
# Listas controladas
# ---------------------------------------------------------------------------
@requiere_descriptor
def listas(request):
    grupos = []
    for tipo in Termino.TIPOS_LISTA:
        valores = list(Termino.objects.filter(tipo=tipo).order_by("orden", "termino"))
        campo = "soporte" if tipo == Termino.Tipo.SOPORTE else "tipo_escritura"
        uso = dict(UnidadDescripcion.objects.exclude(**{campo: ""}).values(campo).annotate(n=Count("id"))
                   .values_list(campo, "n"))
        grupos.append({"tipo": tipo.value, "titulo": tipo.label, "valores": [(v, uso.get(v.termino, 0)) for v in valores]})
    return render(request, "acervo/listas.html", {"grupos": grupos})


@requiere_descriptor
@require_POST
def lista_activar(request, pk):
    t = get_object_or_404(Termino, pk=pk, tipo__in=Termino.TIPOS_LISTA)
    t.activo = not t.activo
    t.save(update_fields=["activo"])
    auditoria.registrar("listas", f"{'Activó' if t.activo else 'Desactivó'} «{t.termino}» en {t.get_tipo_display()}",
                        usuario=request.user, objeto=t)
    return redirect("acervo:listas")


# ---------------------------------------------------------------------------
# Rótulos de caja (RF-20, actividad 5.3)
# ---------------------------------------------------------------------------
@requiere_descriptor
def rotulos_vista(request):
    cajas = Caja.objects.select_related("cuerpo__estante__deposito", "subseccion", "fondo")
    sub = request.GET.get("subseccion", "")
    if sub.isdigit():
        cajas = cajas.filter(subseccion_id=int(sub))
    seleccion = rotulos.rango(request.GET.get("cajas", ""))
    if seleccion:
        cajas = cajas.filter(numero__in=seleccion)
    if request.GET.get("caja", "").isdigit():
        cajas = cajas.filter(pk=int(request.GET["caja"]))
    cajas = sorted(cajas, key=lambda c: (c.subseccion.orden if c.subseccion else 99, c.numero))
    base, fijada = rotulos.direccion_base(request)
    datos = [rotulos.datos_rotulo(c, base) for c in cajas] if request.GET.get("generar") or request.GET.get("caja") else []
    if datos:
        auditoria.registrar("rotulos", f"Generó {len(datos)} rótulo(s) de caja", usuario=request.user,
                            datos={"cajas": [d["codigo_caja"] for d in datos][:200], "direccion": base})
    hojas = [datos[i:i + 2] for i in range(0, len(datos), 2)]  # media carta: dos rótulos por hoja
    return render(request, "acervo/rotulos.html", {
        "hojas": hojas, "total": len(datos), "base": base, "fijada": fijada, "hoy": timezone.localdate(),
        "subsecciones": UnidadDescripcion.objects.filter(nivel=Nivel.SUBSECCION).order_by("orden"),
        "sub": sub, "seleccion": request.GET.get("cajas", ""), "n_cajas": len(cajas),
    })


# ---------------------------------------------------------------------------
# Instrumentos archivísticos (registro con versiones; Acuerdo AGN 001 de 2024)
# ---------------------------------------------------------------------------
def _visibles(request):
    qs = Instrumento.objects.all().prefetch_related("versiones")
    if not permisos.puede_describir(request.user):
        qs = qs.filter(publico=True, activo=True).exclude(estado=Instrumento.Estado.DEROGADO)
    return qs


@consulta
def instrumentos_lista(request):
    archivados = request.GET.get("ver") == "archivados" and permisos.puede_describir(request.user)
    qs = _visibles(request).filter(activo=not archivados).order_by("codigo")
    filas = [{"i": i, "vigente": i.vigente, "n_versiones": i.versiones.count()} for i in qs]
    return render(request, "acervo/instrumentos.html", {
        "filas": filas, "archivados": archivados, "hoy": timezone.localdate(),
        "n_archivados": Instrumento.objects.filter(activo=False).count(),
    })


@consulta
def instrumento_ficha(request, pk):
    i = get_object_or_404(_visibles(request), pk=pk)
    equipo = permisos.puede_describir(request.user)
    versiones = list(i.versiones.order_by("-cargado_el", "-pk"))
    if not equipo:
        versiones = [v for v in versiones if v.vigente]
    relacionados = {}
    if i.modulo == Instrumento.Modulo.BANTER:
        relacionados["terminos"] = Termino.objects.filter(instrumento=i, activo=True).count()
    if i.modulo == Instrumento.Modulo.TCA:
        relacionados["clasificadas"] = Termino.objects.filter(activo=True, acceso__in=tca.RESTRINGE).count()
        relacionados["en_version_publica"] = UnidadDescripcion.objects.filter(origen_sensible="tca").count()
    return render(request, "acervo/instrumento.html", {
        "i": i, "versiones": versiones, "vigente": i.vigente, "relacionados": relacionados,
        "form_version": F.VersionInstrumentoForm(instrumento=i) if permisos.es_admin(request.user) else None,
        "actualizable": i.modulo in srv_instrumentos.MODULOS_ACTUALIZABLES, "hoy": timezone.localdate(),
        "eventos": auditoria_de(i) if equipo else [],
    })


def auditoria_de(i: Instrumento, limite: int = 15):
    from .models import EventoAuditoria

    return list(EventoAuditoria.objects.filter(accion__in=["instrumentos", "banter", "tca"],
                                               descripcion__icontains=i.codigo).order_by("-id")[:limite])


@requiere_admin
def instrumento_editar(request, pk=None):
    i = get_object_or_404(Instrumento, pk=pk) if pk else None
    form = F.InstrumentoForm(request.POST or None, instance=i)
    if request.method == "POST" and form.is_valid():
        antes = {c: str(getattr(i, c)) for c in form.changed_data if c != "nodos"} if i else {}
        obj = form.save()
        auditoria.registrar("instrumentos", f"{'Editó' if i else 'Registró'} el instrumento {obj.codigo} · {obj.nombre}",
                            usuario=request.user, objeto=obj, datos={"campos": form.changed_data, "antes": antes})
        messages.success(request, "Instrumento guardado." + ("" if i else " Cargue ahora el documento como versión 1."))
        return redirect("acervo:instrumento", pk=obj.pk)
    return render(request, "acervo/form_simple.html", {
        "form": form, "titulo": f"Editar {i.codigo}" if i else "Nuevo instrumento archivístico",
        "ayuda": ("Registre el instrumento con su código (p. ej. INS.06), objetivo y normas de referencia. El documento "
                  "se carga después como versión: cada versión nueva deja la anterior en el historial."),
        "volver": reverse("acervo:instrumento", args=[i.pk]) if i else reverse("acervo:instrumentos"),
    })


@requiere_admin
@require_POST
def instrumento_version(request, pk):
    i = get_object_or_404(Instrumento, pk=pk)
    form = F.VersionInstrumentoForm(request.POST, request.FILES, instrumento=i)
    if form.is_valid():
        d = form.cleaned_data
        v = srv_instrumentos.nueva_version(i, d["archivo"], d["numero"], d.get("fecha_documento"), d.get("cambios", ""),
                                           usuario=request.user, vigente=d.get("vigente", True))
        messages.success(request, f"Versión {v.numero} cargada." + (
            " Para que el sistema la use, pulse «Actualizar el sistema desde esta versión»."
            if v.vigente and i.modulo in srv_instrumentos.MODULOS_ACTUALIZABLES else ""))
    else:
        messages.error(request, "No se cargó la versión: " + " ".join(e for errores in form.errors.values() for e in errores))
    return redirect("acervo:instrumento", pk=i.pk)


@requiere_admin
@require_POST
def instrumento_vigente(request, pk, version):
    i = get_object_or_404(Instrumento, pk=pk)
    v = get_object_or_404(VersionInstrumento, pk=version, instrumento=i)
    i.versiones.exclude(pk=v.pk).update(vigente=False)
    v.vigente = True
    v.save(update_fields=["vigente"])
    auditoria.registrar("instrumentos", f"{i.codigo}: la versión {v.numero} queda como vigente", usuario=request.user,
                        objeto=v)
    messages.success(request, f"La versión {v.numero} es ahora la vigente.")
    return redirect("acervo:instrumento", pk=i.pk)


@requiere_admin
@require_POST
def instrumento_estado(request, pk):
    """Derogar, archivar o reactivar. Los instrumentos no se borran."""
    i = get_object_or_404(Instrumento, pk=pk)
    accion = request.POST.get("accion")
    if accion == "derogar":
        i.estado = Instrumento.Estado.DEROGADO
        texto = "derogado"
    elif accion == "vigente":
        i.estado = Instrumento.Estado.VIGENTE
        texto = "vigente"
    elif accion == "archivar":
        i.activo = False
        texto = "archivado"
    elif accion == "reactivar":
        i.activo = True
        texto = "reactivado"
    else:
        raise Http404
    i.save(update_fields=["estado", "activo", "modificado"])
    auditoria.registrar("instrumentos", f"Instrumento {i.codigo} {texto}", usuario=request.user, objeto=i,
                        datos={"motivo": request.POST.get("motivo", "")[:500]})
    messages.success(request, f"Instrumento {i.codigo} {texto}.")
    return redirect("acervo:instrumento", pk=i.pk)


@requiere_admin
@require_POST
def instrumento_actualizar(request, pk, version):
    """«Actualizar el sistema desde esta versión» (BANTER o TCA)."""
    i = get_object_or_404(Instrumento, pk=pk)
    v = get_object_or_404(VersionInstrumento, pk=version, instrumento=i)
    try:
        res = srv_instrumentos.actualizar_modulo(v, usuario=request.user)
    except ValueError as exc:
        messages.error(request, str(exc))
        return redirect("acervo:instrumento", pk=i.pk)
    if i.modulo == Instrumento.Modulo.BANTER:
        rc = res.get("reclasificacion", {})
        messages.success(request, (
            f"BANTER actualizado desde {v}: {res['creados']} términos nuevos, {res['actualizados']} actualizados, "
            f"{len(res['retirados'])} retirados. Clasificación propuesta: {rc.get('movidas', 0)} unidades movidas."))
    else:
        ap = res.get("aplicacion", {})
        messages.success(request, (
            f"TCA actualizada desde {v}: {res['asignados']} categorías clasificadas. {ap.get('marcadas', 0)} unidades "
            f"pasaron a versión pública y {ap.get('quitadas', 0)} dejaron de estarlo."))
    for aviso in res.get("avisos", [])[:10]:
        messages.warning(request, aviso)
    return redirect("acervo:instrumento", pk=i.pk)


@consulta
def version_descargar(request, version):
    v = get_object_or_404(VersionInstrumento.objects.select_related("instrumento"), pk=version)
    i = v.instrumento
    if not permisos.puede_describir(request.user) and not (
            i.publico and i.activo and v.vigente and i.estado != Instrumento.Estado.DEROGADO):
        raise Http404
    if not v.archivo or not Path(v.archivo.path).exists():
        raise Http404
    extension = Path(v.archivo.name).suffix.lower()
    nombre = f"{i.codigo}_v{v.numero}{extension}".replace(" ", "_")
    tipo = mimetypes.guess_type(nombre)[0] or "application/octet-stream"
    return FileResponse(v.archivo.open("rb"), as_attachment=True, filename=nombre, content_type=tipo)
