from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

from .models import Caja, Configuracion, Consulta, Estante, Nivel, ObjetoDigital, UnidadDescripcion

AREAS_ISADG = [
    ("Identificación", ["padre", "nivel", "codigo_referencia", "codigo_ccd", "titulo", "fecha_texto", "fecha_inicial",
                        "fecha_final", "anio_inicial", "anio_final", "volumen_soporte", "soporte", "folios", "folios_rango"]),
    ("Contexto", ["productor", "historia_institucional", "historia_archivistica", "forma_ingreso"]),
    ("Contenido y estructura", ["alcance_contenido", "valoracion", "nuevos_ingresos", "organizacion"]),
    ("Acceso y utilización", ["nivel_acceso", "fundamento_acceso", "condiciones_acceso", "condiciones_reproduccion",
                              "lengua_escritura", "caracteristicas_fisicas", "conservacion", "instrumentos_descripcion"]),
    ("Documentación asociada", ["originales", "copias", "unidades_relacionadas", "publicaciones"]),
    ("Notas", ["notas"]),
    ("Control de la descripción", ["nota_archivero", "reglas_normas", "fechas_descripcion"]),
    ("Puntos de acceso", ["temas", "lugares", "nombres"]),
    ("Ubicación y estado", ["caja", "legajo", "estado", "disposicion_final", "clasificacion_propuesta"]),
]


class _Base(forms.ModelForm):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        for nombre, campo in self.fields.items():
            w = campo.widget
            if isinstance(w, forms.Textarea):
                w.attrs.setdefault("rows", 3)
            if isinstance(w, forms.DateInput):
                w.input_type = "date"
            if isinstance(w, (forms.CheckboxInput,)):
                continue
            w.attrs.setdefault("class", "campo")


class UnidadForm(_Base):
    class Meta:
        model = UnidadDescripcion
        fields = [c for _, cs in AREAS_ISADG for c in cs]
        widgets = {
            "fecha_inicial": forms.DateInput(format="%Y-%m-%d"),
            "fecha_final": forms.DateInput(format="%Y-%m-%d"),
            "titulo": forms.TextInput(),
        }

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        agrupadores = UnidadDescripcion.objects.exclude(nivel=Nivel.UNIDAD).order_by("fondo_id", "codigo_ccd", "id")
        self.fields["padre"].queryset = agrupadores
        self.fields["padre"].label_from_instance = lambda u: f"{u.get_nivel_display()} · {u.codigo_ccd + ' ' if u.codigo_ccd else ''}{u.titulo}"
        self.fields["caja"].queryset = Caja.objects.select_related("estante").order_by("estante", "numero")
        self.fields["caja"].label_from_instance = lambda c: c.ubicacion_corta

    def areas(self):
        for nombre, campos in AREAS_ISADG:
            yield nombre, [self[c] for c in campos]


class ApariencaForm(_Base):
    class Meta:
        model = Configuracion
        fields = ["nombre_institucion", "nombre_sistema", "subtitulo", "codigo_repositorio", "logo", "fondo",
                  "opacidad_fondo", "color_primario", "color_acento", "color_superficie", "tema", "consulta_publica",
                  "led_en_consulta_publica"]
        widgets = {
            "color_primario": forms.TextInput(attrs={"type": "color"}),
            "color_acento": forms.TextInput(attrs={"type": "color"}),
            "color_superficie": forms.TextInput(attrs={"type": "color"}),
            "opacidad_fondo": forms.NumberInput(attrs={"type": "range", "min": 0, "max": 60}),
        }


class LedForm(_Base):
    colores_json = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = Configuracion
        fields = ["led_driver", "led_puerto", "led_url", "led_brillo", "led_segundos", "led_max_cajas"]
        widgets = {"led_brillo": forms.NumberInput(attrs={"type": "range", "min": 5, "max": 255})}


class IAForm(_Base):
    class Meta:
        model = Configuracion
        fields = ["ia_motor", "ia_url", "ia_modelo", "ia_tiempo_max"]


class RespaldoForm(_Base):
    class Meta:
        model = Configuracion
        fields = ["ruta_respaldo", "respaldos_a_conservar"]


class EstanteForm(_Base):
    class Meta:
        model = Estante
        fields = ["deposito", "numero", "cara", "nombre", "entrepanos", "cajas_por_entrepano", "entrepano_1_arriba",
                  "led_canal", "led_inicio", "leds_por_caja", "leds_entre_entrepanos", "orden_led", "serpentina", "orden_mapa"]


class CajaForm(_Base):
    class Meta:
        model = Caja
        fields = ["estante", "entrepano", "posicion", "numero", "fondo", "rotulo", "led_inicio_manual", "notas"]


class ConsultaForm(_Base):
    class Meta:
        model = Consulta
        fields = ["solicitante", "documento_identidad", "proposito", "observaciones"]


class ObjetoDigitalForm(_Base):
    class Meta:
        model = ObjetoDigital
        fields = ["archivo", "descripcion"]


class ImportarForm(forms.Form):
    archivo = forms.FileField(help_text="Matriz de descripción en Excel (.xlsx).")
    fondo = forms.ChoiceField(
        required=False,
        choices=[("", "Detectar automáticamente"), ("alcaldia", "Fondo Alcaldía"), ("juzgado", "Fondo Juzgado"),
                 ("tesoreria", "Fondo Tesorería")],
    )
    reemplazar = forms.BooleanField(required=False, initial=True, label="Reemplazar la descripción existente de ese fondo")

    def clean_archivo(self):
        f = self.cleaned_data["archivo"]
        if not f.name.lower().endswith((".xlsx", ".xlsm")):
            raise forms.ValidationError("Use un archivo de Excel .xlsx")
        return f


class InstalacionForm(forms.Form):
    institucion = forms.CharField(initial="Instituto de Cultura de El Carmen de Viboral", max_length=160)
    usuario = forms.CharField(initial="administrador", max_length=150)
    clave = forms.CharField(widget=forms.PasswordInput, label="Contraseña", min_length=10)
    clave2 = forms.CharField(widget=forms.PasswordInput, label="Repita la contraseña")
    cargar_demo = forms.BooleanField(required=False, initial=True, label="Cargar la matriz del Fondo Alcaldía incluida")

    def clean(self):
        datos = super().clean()
        if datos.get("clave") != datos.get("clave2"):
            raise forms.ValidationError("Las contraseñas no coinciden.")
        if datos.get("clave"):
            validate_password(datos["clave"], get_user_model()(username=datos.get("usuario")))
        return datos
