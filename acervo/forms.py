from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

from .models import Caja, Configuracion, Consulta, Cuerpo, Estante, Nivel, ObjetoDigital, Termino, UnidadDescripcion
from .services import reglas_datos

LISTAS_DEFECTO = {
    "soporte": ["Papel", "Pergamino", "Fotografía", "Plano", "Microfilme", "VHS", "Digital", "Otro"],
    "escritura": ["Manuscrita", "Mecanografiada", "Impresa", "Mixta"],
}

AREAS_ISADG = [
    ("Identificación", ["padre", "nivel", "codigo_referencia", "codigo_anterior", "sigla", "provisional", "codigo_ccd",
                        "titulo", "fecha_texto", "fecha_inicial_iso", "fecha_final_iso", "fecha_deducida",
                        "volumen_soporte", "soporte", "folio_inicial", "folio_inicial_cara", "folio_final",
                        "folio_final_cara", "folios"]),
    ("Contexto", ["productor", "historia_institucional", "historia_archivistica", "forma_ingreso"]),
    ("Contenido y estructura", ["alcance_contenido", "valoracion", "nuevos_ingresos", "organizacion"]),
    ("Acceso y utilización", ["nivel_acceso", "fundamento_acceso", "datos_sensibles", "motivo_sensible",
                              "condiciones_acceso", "condiciones_reproduccion", "lengua_escritura", "tipo_escritura",
                              "caracteristicas_fisicas", "conservacion", "instrumentos_descripcion"]),
    ("Documentación asociada", ["originales", "copias", "unidades_relacionadas", "publicaciones"]),
    ("Notas", ["notas"]),
    ("Control de la descripción", ["nota_archivero", "reglas_normas", "fechas_descripcion"]),
    ("Puntos de acceso", ["nombres", "lugares", "temas"]),
    ("Ubicación y estado", ["caja", "legajo", "carpeta", "estado", "disposicion_final", "clasificacion_propuesta"]),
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
            "titulo": forms.TextInput(),
            "fecha_inicial_iso": forms.TextInput(attrs={"placeholder": "AAAA-MM-DD, AAAA-MM o AAAA"}),
            "fecha_final_iso": forms.TextInput(attrs={"placeholder": "Vacía = igual a la inicial"}),
        }

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        agrupadores = UnidadDescripcion.objects.exclude(nivel=Nivel.UNIDAD).order_by("fondo_id", "orden", "id")
        self.fields["padre"].queryset = agrupadores
        self.fields["padre"].label_from_instance = lambda u: f"{u.get_nivel_display()} · {u.titulo}"
        self.fields["caja"].queryset = Caja.objects.select_related("cuerpo__estante", "subseccion").order_by(
            "subseccion__sigla", "numero")
        self.fields["caja"].label_from_instance = lambda c: c.ubicacion_corta
        self.fields["codigo_referencia"].help_text = (
            "Las unidades lo reciben del sistema: cambia si la unidad pasa a otra caja u otro legajo (P12).")
        self.fields["folios"].help_text = "Se calcula con el folio inicial y el final."
        self.fields["codigo_anterior"].disabled = True
        if self.instance.pk and self.instance.es_unidad:
            self.fields["codigo_referencia"].disabled = True
        # Una descripción sin fecha AAAA-MM-DD (anterior a la v2) muestra la que tenía, para no perderla al guardar.
        if self.instance.pk:
            for iso, fecha, anio in (("fecha_inicial_iso", "fecha_inicial", "anio_inicial"),
                                     ("fecha_final_iso", "fecha_final", "anio_final")):
                if not getattr(self.instance, iso):
                    valor_fecha, valor_anio = getattr(self.instance, fecha), getattr(self.instance, anio)
                    if valor_fecha:
                        self.initial[iso] = valor_fecha.isoformat()
                    elif valor_anio:
                        self.initial[iso] = str(valor_anio)
        # Listas controladas editables (RF-05, P21): soporte y tipo de escritura salen de Listas controladas.
        # Un nivel agrupador ya guardado puede no tener soporte: se ofrece «—» para no ponerle «Papel» sin que nadie lo pida.
        soporte_vacio = bool(self.instance.pk and not self.instance.es_unidad)
        for campo, tipo, vacio in (("soporte", Termino.Tipo.SOPORTE, soporte_vacio),
                                   ("tipo_escritura", Termino.Tipo.ESCRITURA, True)):
            anterior = self.fields[campo]
            valores = list(Termino.objects.filter(tipo=tipo, activo=True).order_by("orden", "termino")
                           .values_list("termino", flat=True)) or LISTAS_DEFECTO[tipo]
            actual = getattr(self.instance, campo, "") or self.initial.get(campo, "")
            if actual and actual not in valores:
                valores.append(actual)  # el valor guardado se conserva aunque se haya desactivado
            self.fields[campo] = forms.ChoiceField(
                choices=([("", "—")] if vacio else []) + [(v, v) for v in valores], required=False,
                label=anterior.label, help_text=anterior.help_text or "Lista editable en Listas controladas.",
                widget=forms.Select(attrs={"class": "campo"}),
            )

    def clean(self):
        datos = super().clean()
        for campo in ("fecha_inicial_iso", "fecha_final_iso"):
            valor = (datos.get(campo) or "").strip()
            datos[campo] = valor
            if valor and not reglas_datos.fecha_iso_valida(valor):
                self.add_error(campo, "Use AAAA-MM-DD, AAAA-MM o AAAA (P16).")
        if datos.get("fecha_deducida") and not (datos.get("nota_archivero") or "").strip():
            self.add_error("nota_archivero", "Una fecha deducida lleva nota del archivero que explique de dónde sale (P17).")
        if datos.get("datos_sensibles") and not (datos.get("motivo_sensible") or "").strip():
            self.add_error("motivo_sensible", "Indique el motivo de la marca (requisitos 4.6).")
        ini, fin = datos.get("folio_inicial"), datos.get("folio_final")
        if ini is not None and fin is not None and fin < ini:
            self.add_error("folio_final", "El folio final es menor que el inicial.")
        return datos

    def save(self, commit=True):
        u = super().save(commit=False)
        ini, fin = u.fecha_inicial_iso, u.fecha_final_iso
        if ini and not fin:
            u.fecha_final_iso, u.fecha_final_copiada = ini, True  # P19
        elif fin and fin != ini:
            u.fecha_final_copiada = False
        u.fecha_inicial = reglas_datos.fecha_de_iso(u.fecha_inicial_iso)
        u.fecha_final = reglas_datos.fecha_de_iso(u.fecha_final_iso)
        u.anio_inicial = int(u.fecha_inicial_iso[:4]) if u.fecha_inicial_iso else None
        u.anio_final = int(u.fecha_final_iso[:4]) if u.fecha_final_iso else u.anio_inicial
        if ini and "fecha_inicial_iso" in self.changed_data:
            u.fecha_texto = f"[{ini}]" if u.fecha_deducida else ini
        if u.folio_inicial is not None:
            u.folio_inicial_cara = u.folio_inicial_cara or "R"  # sin letra se entiende recto (P20)
            if u.folio_final is None:
                u.folio_final, u.folio_final_cara = u.folio_inicial, u.folio_inicial_cara
            u.folio_final_cara = u.folio_final_cara or "R"
            u.folios = u.folio_final - u.folio_inicial + 1
            u.folios_rango = f"{u.folio_inicial}{u.folio_inicial_cara}-{u.folio_final}{u.folio_final_cara}"
        if commit:
            u.save()
        return u

    def areas(self):
        for nombre, campos in AREAS_ISADG:
            yield nombre, [self[c] for c in campos]


class ApariencaForm(_Base):
    class Meta:
        model = Configuracion
        fields = ["nombre_institucion", "nombre_sistema", "subtitulo", "codigo_repositorio", "logo", "fondo",
                  "opacidad_fondo", "color_primario", "color_acento", "color_superficie", "tema", "consulta_publica",
                  "led_en_consulta_publica", "dibujar_sin_registro", "direccion_red"]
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
        fields = ["deposito", "numero", "numero_matriz", "cuerpo_inicial_matriz", "sentido", "cara", "nombre", "orden_mapa"]


class CuerpoForm(_Base):
    class Meta:
        model = Cuerpo
        fields = ["estante", "numero", "entrepanos", "cajas_por_entrepano", "entrepano_1_arriba", "led_canal",
                  "led_inicio", "leds_por_caja", "leds_entre_entrepanos", "orden_led", "serpentina", "orden_mapa"]


class CajaForm(_Base):
    class Meta:
        model = Caja
        fields = ["cuerpo", "entrepano", "posicion", "numero", "subseccion", "fondo", "rotulo", "led_inicio_manual",
                  "notas"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["cuerpo"].queryset = Cuerpo.objects.select_related("estante")


class ConsultaForm(_Base):
    class Meta:
        model = Consulta
        fields = ["solicitante", "documento_identidad", "proposito", "observaciones"]


class ObjetoDigitalForm(_Base):
    class Meta:
        model = ObjetoDigital
        fields = ["archivo", "descripcion"]


class ImportarForm(forms.Form):
    archivo = forms.FileField(help_text="Matriz de descripción o plantilla única de carga en Excel (.xlsx).")
    subseccion = forms.ChoiceField(
        required=False, label="Subsección",
        choices=[("", "Detectar automáticamente"), ("alcaldia", "Misceláneo (matriz Alcaldía)"),
                 ("juzgado", "Judicial (matriz Juzgado)"), ("tesoreria", "Tesorería (matriz Tesorería)")],
        help_text="Cada unidad va a la subsección de la matriz de la que viene (decisión 8.7).",
    )
    reemplazar = forms.BooleanField(required=False, initial=True,
                                    label="Reemplazar la descripción existente de esa subsección")

    def clean_archivo(self):
        f = self.cleaned_data["archivo"]
        if not f.name.lower().endswith((".xlsx", ".xlsm")):
            raise forms.ValidationError("Use un archivo de Excel .xlsx")
        return f


class UsuarioForm(forms.Form):
    """Cuenta de descriptor para una persona del equipo (pregunta 8.6)."""

    usuario = forms.RegexField(regex=r"^[\w.@+-]+$", max_length=150, help_text="Sin espacios, p. ej. «pfranco».")
    nombres = forms.CharField(max_length=150)
    apellidos = forms.CharField(max_length=150)
    clave = forms.CharField(widget=forms.PasswordInput, label="Contraseña", min_length=10)
    clave2 = forms.CharField(widget=forms.PasswordInput, label="Repita la contraseña")

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        for campo in self.fields.values():
            campo.widget.attrs.setdefault("class", "campo")

    def clean_usuario(self):
        valor = self.cleaned_data["usuario"]
        if get_user_model().objects.filter(username__iexact=valor).exists():
            raise forms.ValidationError("Ya existe una cuenta con ese usuario.")
        return valor

    def clean(self):
        datos = super().clean()
        if datos.get("clave") != datos.get("clave2"):
            raise forms.ValidationError("Las contraseñas no coinciden.")
        if datos.get("clave"):
            validate_password(datos["clave"], get_user_model()(username=datos.get("usuario"),
                                                                 first_name=datos.get("nombres", ""),
                                                                 last_name=datos.get("apellidos", "")))
        return datos


class ClaveForm(forms.Form):
    clave = forms.CharField(widget=forms.PasswordInput(attrs={"class": "campo", "autocomplete": "new-password"}),
                            label="Nueva contraseña", min_length=10)

    def __init__(self, *a, usuario=None, **kw):
        super().__init__(*a, **kw)
        self.usuario = usuario

    def clean_clave(self):
        valor = self.cleaned_data["clave"]
        validate_password(valor, self.usuario)
        return valor


class RecuperarClaveForm(forms.Form):
    """Restablecer la contraseña del administrador con el código escrito en el disco del servidor."""

    usuario = forms.ModelChoiceField(queryset=None, label="Cuenta de administrador", to_field_name="username",
                                     empty_label=None)
    codigo = forms.CharField(label="Código del archivo RECUPERAR_CLAVE.txt", max_length=40,
                             widget=forms.TextInput(attrs={"autocomplete": "off", "spellcheck": "false",
                                                           "placeholder": "XXXX-XXXX-XXXX"}))
    clave = forms.CharField(widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
                            label="Nueva contraseña", min_length=10)
    clave2 = forms.CharField(widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
                             label="Repita la contraseña")

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["usuario"].queryset = get_user_model().objects.filter(is_superuser=True, is_active=True).order_by("username")

    def clean(self):
        datos = super().clean()
        if datos.get("clave") and datos.get("clave") != datos.get("clave2"):
            raise forms.ValidationError("Las contraseñas no coinciden.")
        if datos.get("clave") and datos.get("usuario"):
            try:
                validate_password(datos["clave"], datos["usuario"])
            except forms.ValidationError as e:
                self.add_error("clave", e)
        return datos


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


class TerminoForm(_Base):
    """Término del BANTER o valor de una lista controlada."""

    class Meta:
        model = Termino
        fields = ["tipo", "termino", "definicion", "variantes", "fuente", "validado", "activo", "orden"]

    def __init__(self, *a, lista=False, **kw):
        super().__init__(*a, **kw)
        tipos = Termino.TIPOS_LISTA if lista else Termino.TIPOS_BANTER
        self.fields["tipo"].choices = [(t.value, t.label) for t in tipos]
        if lista:
            for campo in ("definicion", "variantes", "validado"):
                self.fields.pop(campo)

    def clean(self):
        datos = super().clean()
        from .services.normalizar import normalizar

        repetido = Termino.objects.filter(tipo=datos.get("tipo"), normalizado=normalizar(datos.get("termino", "")))
        if self.instance.pk:
            repetido = repetido.exclude(pk=self.instance.pk)
        if repetido.exists():
            raise forms.ValidationError("Ese término ya existe en esa categoría.")
        return datos

