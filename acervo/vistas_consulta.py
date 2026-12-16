"""Consulta del banco, equivalencias aprobadas y seguimiento del depósito."""
from collections import defaultdict
from io import BytesIO

from django import forms
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .forms import _Base
from .models import Configuracion, EquivalenciaIndice, MedicionAmbiental, Nivel, NivelAcceso, UnidadDescripcion
from .permisos import puede_describir, requiere_admin, requiere_descriptor
from .services import auditoria, banter, equivalencias as vocabulario, instrumentos
from .services.normalizar import normalizar
from .views import consulta


@consulta
def banco(request):
    texto = request.GET.get("q", "").strip()[:200]
    terminos = normalizar(texto).split()
    unidades = UnidadDescripcion.objects.filter(nivel__in=[Nivel.UNIDAD, Nivel.EXPEDIENTE])
    if not puede_describir(request.user):
        unidades = unidades.filter(nivel_acceso=NivelAcceso.PUBLICO)
    ids = defaultdict(list)
    for nivel, nombre, superior, tipo, pk in unidades.values_list(
            "padre__nivel", "padre__titulo", "padre__padre__titulo", "tipo_documental", "pk"):
        if nivel in (Nivel.SERIE, Nivel.SUBSERIE):
            serie, subserie = (superior, nombre) if nivel == Nivel.SUBSERIE else (nombre, "")
            for clave in banter.claves_de(serie, subserie, tipo):
                ids[clave].append(pk)

    nodos, raices = {}, []
    for fila in banter.arbol():
        t = fila["t"]
        if not (t.activo and t.validado) or (t.padre_id and t.padre_id not in nodos):
            continue
        nodo = {"t": t, "hijos": [], "cantidad": len(ids[t.normalizado])}
        nodos[t.pk] = nodo
        (nodos[t.padre_id]["hijos"] if t.padre_id else raices).append(nodo)

    def coincide(nodo):
        t = nodo["t"]
        valor = normalizar(f"{t.ruta} {t.definicion} {t.variantes}")
        nodo["hijos"] = [h for h in nodo["hijos"] if coincide(h)]
        return bool(nodo["hijos"]) or all(p in valor for p in terminos)

    seleccion = pagina = None
    if request.GET.get("termino"):
        try:
            seleccion = nodos[int(request.GET["termino"])]["t"]
        except (ValueError, KeyError):
            raise Http404
        resultados = unidades.filter(pk__in=ids[seleccion.normalizado]).order_by("anio_inicial", "pk")
        pagina = Paginator(resultados, 40).get_page(request.GET.get("pagina"))
    return render(request, "acervo/banco.html", {
        "arbol": [n for n in raices if coincide(n)], "q": texto, "seleccion": seleccion, "pagina": pagina,
        "parametros": f"termino={seleccion.pk}" if seleccion else "",
        "fuente": instrumentos.publicados(["banter"]).first(),
    })


class EquivalenciaForm(_Base):
    class Meta:
        model = EquivalenciaIndice
        fields = ["tipo", "variante", "autorizada"]

    def clean(self):
        datos = super().clean()
        clave, destino = (normalizar(datos.get(k)) for k in ("variante", "autorizada"))
        if not clave or not destino:
            raise forms.ValidationError("Escriba la variante y la forma autorizada.")
        reglas = EquivalenciaIndice.objects.filter(tipo=datos.get("tipo"))
        if reglas.filter(clave=clave).exists() or reglas.filter(destino=clave).exclude(destino=destino).exists():
            raise forms.ValidationError("Esta forma ya tiene una equivalencia. Retírela antes de cambiarla.")
        if reglas.filter(clave=destino).exclude(destino=destino).exists():
            raise forms.ValidationError("Elija directamente la forma autorizada final.")
        if reglas.filter(destino=destino).exclude(autorizada=datos["autorizada"]).exists():
            raise forms.ValidationError("Use la misma escritura de la forma autorizada que ya figura en la lista.")
        return datos


@requiere_admin
def equivalencias(request):
    form = EquivalenciaForm(request.POST or None, initial={k: request.GET.get(k, "")
                            for k in ("tipo", "variante", "autorizada")})
    if request.method == "POST":
        retirar = request.POST.get("retirar")
        if retirar or form.is_valid():
            with transaction.atomic():
                obj = get_object_or_404(EquivalenciaIndice, pk=retirar) if retirar else form.save()
                accion = "Retiró" if retirar else "Aprobó"
                auditoria.registrar("indices", f"{accion} equivalencia de {obj.get_tipo_display()}", request.user,
                                    obj, {"variante": obj.variante, "autorizada": obj.autorizada})
                if retirar:
                    obj.delete()
            messages.success(request, "Índices actualizados. Se conservan las transcripciones originales.")
            return redirect("acervo:equivalencias")
    return render(request, "acervo/equivalencias.html", {"form": form, "reglas": EquivalenciaIndice.objects.all(),
                                                        "sugerencias": vocabulario.propuestas()})


class MedicionForm(_Base):
    class Meta:
        model = MedicionAmbiental
        fields = ["fecha", "hora", "ubicacion", "temperatura", "humedad", "responsable", "hallazgos",
                  "observaciones", "acciones", "motivo"]
        widgets = {"hora": forms.TimeInput(format="%H:%M", attrs={"type": "time"}),
                   "fecha": forms.DateInput(format="%Y-%m-%d")}


class FiltroMediciones(forms.Form):
    desde = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date", "class": "campo"}))
    hasta = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date", "class": "campo"}))
    ubicacion = forms.CharField(label="Ubicación", required=False, widget=forms.TextInput(attrs={"class": "campo"}))
    historial = forms.BooleanField(required=False, label="Incluir registros corregidos")

    def clean(self):
        datos = super().clean()
        if datos.get("desde") and datos.get("hasta") and datos["desde"] > datos["hasta"]:
            raise forms.ValidationError("La fecha inicial debe ser anterior o igual a la final.")
        return datos

    def registros(self):
        if not self.is_valid():
            return MedicionAmbiental.objects.none()
        qs = MedicionAmbiental.objects.select_related("correccion")
        if not self.cleaned_data["historial"]:
            qs = qs.filter(correccion__isnull=True)
        for campo, filtro in [("desde", "fecha__gte"), ("hasta", "fecha__lte"), ("ubicacion", "ubicacion__icontains")]:
            if valor := self.cleaned_data[campo]:
                qs = qs.filter(**{filtro: valor})
        return qs


@consulta
def conservacion(request):
    contexto = {"documentos": instrumentos.publicados(["diagnostico", "sic"])}
    if puede_describir(request.user):
        filtro = FiltroMediciones(request.GET)
        parametros = request.GET.copy()
        parametros.pop("pagina", None)
        contexto.update(filtro=filtro, parametros=parametros.urlencode(),
                        pagina=Paginator(filtro.registros(), 30).get_page(request.GET.get("pagina")))
    return render(request, "acervo/conservacion.html", contexto)


@requiere_descriptor
def medicion(request, pk=None):
    anterior = get_object_or_404(MedicionAmbiental, pk=pk, correccion__isnull=True) if pk else None
    inicial = {"hora": timezone.localtime().time(), "responsable": request.user.get_full_name() or request.user.username}
    if anterior:
        inicial = {k: getattr(anterior, k) for k in MedicionForm.Meta.fields if k != "motivo"}
    form = MedicionForm(request.POST or None, initial=inicial)
    if anterior:
        form.fields["motivo"].required = True
    else:
        form.fields.pop("motivo")
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                registro = form.save(commit=False)
                registro.registrado_por = request.user.username
                registro.anterior = anterior
                registro.save()
                auditoria.registrar("conservacion", "Corrección de medición" if anterior else "Medición ambiental",
                                    request.user, registro, {"anterior": pk, "motivo": registro.motivo})
        except IntegrityError:
            form.add_error(None, "Otra persona corrigió este registro. Consulte la versión más reciente.")
        else:
            messages.success(request, "Medición guardada.")
            return redirect("acervo:conservacion")
    return render(request, "acervo/form_simple.html", {
        "form": form, "titulo": "Corregir medición" if anterior else "Registrar medición ambiental",
        "volver": reverse("acervo:conservacion"), "ayuda": "Uso interno. Las correcciones conservan el registro original."})


@requiere_descriptor
def exportar_mediciones(request):
    from openpyxl import Workbook

    filtro = FiltroMediciones(request.GET)
    if not filtro.is_valid():
        return HttpResponse("Revise los filtros de fechas.", status=400)
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Seguimiento ambiental"
    institucion = Configuracion.actual().nombre_institucion
    hoja.oddHeader.center.text = institucion
    hoja.append(["Registro", "Fecha", "Hora", "Ubicación", "Temperatura (°C)", "Humedad relativa (%)",
                 "Hallazgos", "Observaciones", "Acciones", "Responsable", "Registrado por", "Registrado el",
                 "Corrige a", "Motivo", "Estado", "Institución"])
    for m in filtro.registros().iterator():
        hoja.append([m.pk, m.fecha, m.hora, m.ubicacion, m.temperatura, m.humedad, m.hallazgos, m.observaciones,
                     m.acciones, m.responsable, m.registrado_por, timezone.localtime(m.creado).replace(tzinfo=None),
                     m.anterior_id, m.motivo, "Corregido" if hasattr(m, "correccion") else "Vigente", institucion])
        for celda in hoja[hoja.max_row]:
            if isinstance(celda.value, str):
                celda.data_type = "s"
    hoja.auto_filter.ref = hoja.dimensions
    hoja.freeze_panes = "D2"
    for col in hoja.columns:
        hoja.column_dimensions[col[0].column_letter].width = min(55, max(14, max(len(str(c.value)) for c in col) + 2))
    salida = BytesIO()
    libro.save(salida)
    return HttpResponse(salida.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": 'attachment; filename="seguimiento_ambiental.xlsx"'})
