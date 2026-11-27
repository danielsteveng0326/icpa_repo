"""BANTER (3.2), listas controladas editables (RF-05, P21) y rótulos de caja (RF-20)."""
from __future__ import annotations

from django.contrib import messages
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import forms as F
from .models import Caja, Nivel, Termino, UnidadDescripcion
from .permisos import requiere_descriptor
from .services import auditoria, banter, rotulos
from .views import volver_seguro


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
    filas = [(t, conteo.get(t.pk, 0)) for t in terminos.order_by("tipo", "termino")]
    resumen = Termino.objects.filter(tipo__in=Termino.TIPOS_BANTER).values("tipo", "validado").annotate(n=Count("id"))
    return render(request, "acervo/banter.html", {
        "filas": filas, "tipo": tipo, "estado": estado, "tipos": [(t.value, t.label) for t in Termino.TIPOS_BANTER],
        "borradores": sum(r["n"] for r in resumen if not r["validado"]),
        "validados": sum(r["n"] for r in resumen if r["validado"]),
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
