from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

from django.core.validators import FileExtensionValidator

from .models import (EXTENSIONES_INSTRUMENTO, Caja, Configuracion, Consulta, Cuerpo, Estante, Instrumento, Nivel,
                     ObjetoDigital, Termino, UnidadDescripcion, VersionInstrumento)
from .services import reglas_datos

LISTAS_DEFECTO = {
    "soporte": ["Papel", "Pergamino", "Fotografía", "Plano", "Microfilme", "VHS", "Digital", "Otro"],
    "escritura": ["Manuscrita", "Mecanografiada", "Impresa", "Mixta"],
}

AREAS_ISADG = [
    ("Identificación", ["padre", "nivel", "codigo_referencia", "codigo_anterior", "sigla", "provisional", "codigo_ccd",
                        "titulo", "tipo_documental", "fecha_texto", "fecha_inicial_iso", "fecha_final_iso", "fecha_deducida",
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

# «Registrar otro como este» (la fila de abajo en la matriz): lo que suele repetirse entre documentos seguidos de
# una misma caja. No se copian el título, las fechas, los folios, las personas, los lugares, los temas, el contenido,
# las notas ni las marcas de acceso: son de cada documento.
CAMPOS_QUE_SE_REPITEN = (
    "padre", "nivel", "caja", "legajo", "carpeta", "productor", "tipo_documental", "soporte", "lengua_escritura",
    "tipo_escritura", "forma_ingreso", "condiciones_acceso", "condiciones_reproduccion", "instrumentos_descripcion",
    "reglas_normas", "disposicion_final",
)


def etiquetas_unidad_superior() -> dict[int, str]:
    """Etiqueta de cada nivel agrupador con su lugar en el cuadro.

    Distingue las series que se llaman igual en subsecciones distintas: «Serie · SUMARIOS (MIS)»,
    «Subserie · QUERELLAS (MIS › PROCESOS POLICIVOS)». Se arma con una sola consulta.
    """
    filas = {pk: (nivel, titulo, padre_id, sigla) for pk, nivel, titulo, padre_id, sigla in
             UnidadDescripcion.objects.exclude(nivel=Nivel.UNIDAD).values_list("pk", "nivel", "titulo", "padre_id",
                                                                              "sigla")}
    nombres = dict(Nivel.choices)
    salida = {}
    for pk, (nivel, titulo, padre_id, _) in filas.items():
        ruta, nodo, vistos = [], padre_id, set()
        while nodo in filas and nodo not in vistos:
            vistos.add(nodo)
            n_nivel, n_titulo, n_padre, n_sigla = filas[nodo]
            if n_nivel == Nivel.SUBSECCION:
                ruta.insert(0, n_sigla or n_titulo)
                break
            if n_nivel in (Nivel.SERIE, Nivel.SUBSERIE, Nivel.EXPEDIENTE):
                ruta.insert(0, n_titulo)
            nodo = n_padre
        etiqueta = f"{nombres.get(nivel, nivel)} · {titulo}"
        salida[pk] = f"{etiqueta} ({' › '.join(ruta)})" if ruta else etiqueta
    return salida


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
        etiquetas = etiquetas_unidad_superior()
        self.fields["padre"].label_from_instance = lambda u: etiquetas.get(u.pk) or f"{u.get_nivel_display()} · {u.titulo}"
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
        inst = self.instance
        if (inst.pk and inst.datos_sensibles and "datos_sensibles" in datos and not datos.get("datos_sensibles")
                and inst.origen_sensible == "tca"):
            motivo = (datos.get("motivo_sensible") or "").strip()
            if not motivo or motivo == inst.motivo_sensible:
                self.add_error("motivo_sensible", "La TCA del equipo (INS.05) clasifica esta unidad. Para quitar la "
                                                  "versión pública, escriba el motivo de la excepción.")
        ini, fin = datos.get("folio_inicial"), datos.get("folio_final")
        if ini is not None and fin is not None and fin < ini:
            self.add_error("folio_final", "El folio final es menor que el inicial.")
        # La caja es de una subsección y el código del documento lleva la de su serie (decisiones 8.1 y 8.7): una caja
        # de otra subsección daría códigos repetidos («MIS-C0003» para la caja 3 de Judicial).
        nivel, padre, caja = datos.get("nivel"), datos.get("padre"), datos.get("caja")
        if caja is not None and padre is not None and caja.subseccion_id and nivel in (Nivel.UNIDAD, Nivel.EXPEDIENTE):
            sub = padre.obtener_subseccion()
            if sub is not None and sub.pk != caja.subseccion_id:
                self.add_error("caja", f"La caja {caja.numero} es de {caja.subseccion.titulo} y la unidad superior está en "
                                       f"{sub.titulo}. Elija una caja de {sub.titulo} o cambie la unidad superior.")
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


class InstitucionForm(_Base):
    """Institución y acceso (administrador): lo que el archivista puede cambiar sin conocimientos técnicos."""

    class Meta:
        model = Configuracion
        fields = ["nombre_institucion", "nombre_sistema", "subtitulo", "presentacion", "logo", "consulta_publica"]


class ApariencaForm(_Base):
    """Apariencia técnica (modo desarrollador)."""

    class Meta:
        model = Configuracion
        fields = ["codigo_repositorio", "fondo", "opacidad_fondo", "color_primario", "color_acento", "color_superficie",
                  "tema", "led_en_consulta_publica", "dibujar_sin_registro", "direccion_red"]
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
        if self.instance.pk:
            self.fields["numero"].help_text = ("Número de caja rotulado. Si lo cambia, los documentos de la caja reciben "
                                               "el código con el número nuevo y conservan el anterior (P12).")

    def clean(self):
        datos = super().clean()
        caja = self.instance
        if caja.pk and "subseccion" in self.changed_data:
            # La numeración de cajas es por subsección y el código de cada documento lleva la suya (decisiones 8.1 y 8.7).
            n = caja.unidades.count()
            if n:
                self.add_error("subseccion", f"La caja tiene {n} documento{'s' if n != 1 else ''} de "
                                             f"{caja.subseccion.titulo if caja.subseccion else 'otra subsección'}. "
                                             f"Muévalos a una caja de esa subsección antes de cambiarle la subsección.")
        return datos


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
    reemplazar = forms.BooleanField(
        required=False, initial=False, label="Reemplazar la descripción existente de esa subsección",
        help_text="Márquelo para cargar un corte completo de la matriz. Desmárquelo para agregar registros nuevos "
                  "(plantilla única) a los que ya hay.")
    forzar_reemplazo = forms.BooleanField(
        required=False, label="Reemplazar aunque se pierda ese trabajo",
        help_text="Solo si el sistema avisó que la subsección tiene trabajo hecho en el sistema (ediciones, registros "
                  "nuevos, archivos digitales, préstamos, marcas) y el equipo decidió reemplazarlo. Haga antes un "
                  "respaldo.")

    def clean_archivo(self):
        f = self.cleaned_data["archivo"]
        if f.size > 25 * 1024 * 1024:
            raise forms.ValidationError("El Excel supera los 25 MB.")
        if not f.name.lower().endswith((".xlsx", ".xlsm")):
            raise forms.ValidationError("Use un archivo de Excel .xlsx")
        return f


class UsuarioForm(forms.Form):
    """Cuenta para una persona del equipo, con su rol (pregunta 8.6; roles del 2026-12-13)."""

    usuario = forms.RegexField(regex=r"^[\w.@+-]+$", max_length=150, help_text="Sin espacios, p. ej. «pfranco».")
    nombres = forms.CharField(max_length=150)
    apellidos = forms.CharField(max_length=150)
    rol = forms.ChoiceField(label="Rol", required=False, initial="descriptor")
    clave = forms.CharField(widget=forms.PasswordInput, label="Contraseña", min_length=10)
    clave2 = forms.CharField(widget=forms.PasswordInput, label="Repita la contraseña")

    def __init__(self, *a, roles=("descriptor",), **kw):
        from .permisos import NOMBRES_ROL

        super().__init__(*a, **kw)
        self.fields["rol"].choices = [(r, NOMBRES_ROL[r]) for r in roles]
        for campo in self.fields.values():
            campo.widget.attrs.setdefault("class", "campo")

    def clean_rol(self):
        return self.cleaned_data.get("rol") or "descriptor"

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


def cuentas_con_recuperacion():
    """Cuentas que se pueden restablecer desde el servidor: desarrollador y administradores, activas."""
    from django.db.models import Q

    from .permisos import GRUPO_ADMINISTRADOR

    return get_user_model().objects.filter(Q(is_superuser=True) | Q(groups__name=GRUPO_ADMINISTRADOR),
                                           is_active=True).distinct().order_by("-is_superuser", "username")


class RecuperarClaveForm(forms.Form):
    """Restablecer la contraseña del desarrollador o de un administrador con el código escrito en el disco del servidor."""

    usuario = forms.ModelChoiceField(queryset=None, label="Cuenta", to_field_name="username", empty_label=None)
    codigo = forms.CharField(label="Código del archivo RECUPERAR_CLAVE.txt", max_length=40,
                             widget=forms.TextInput(attrs={"autocomplete": "off", "spellcheck": "false",
                                                           "placeholder": "XXXX-XXXX-XXXX"}))
    clave = forms.CharField(widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
                            label="Nueva contraseña", min_length=10)
    clave2 = forms.CharField(widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
                             label="Repita la contraseña")

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["usuario"].queryset = cuentas_con_recuperacion()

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
    institucion = forms.CharField(initial="Alcaldía de El Carmen de Viboral", max_length=160)
    usuario = forms.CharField(initial="desarrollador", max_length=150,
                              help_text="Cuenta del modo desarrollador (quien instala y mantiene el sistema).")
    clave = forms.CharField(widget=forms.PasswordInput, label="Contraseña", min_length=10)
    clave2 = forms.CharField(widget=forms.PasswordInput, label="Repita la contraseña")
    cargar_demo = forms.BooleanField(required=False, initial=True,
                                     label="Cargar el corte del equipo incluido (matriz, BANTER, TCA e instrumentos)")

    def __init__(self, *a, con_datos=False, **kw):
        super().__init__(*a, **kw)
        if con_datos:
            self.fields.pop("cargar_demo")  # el instalador ya cargó el corte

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
        fields = ["tipo", "padre", "termino", "definicion", "variantes", "fuente", "acceso", "validado", "activo", "orden"]

    def __init__(self, *a, lista=False, **kw):
        super().__init__(*a, **kw)
        tipos = Termino.TIPOS_LISTA if lista else Termino.TIPOS_BANTER
        self.fields["tipo"].choices = [(t.value, t.label) for t in tipos]
        if lista:
            for campo in ("definicion", "variantes", "validado", "padre", "acceso"):
                self.fields.pop(campo)
        else:
            from .services.banter import en_arbol

            padres = Termino.objects.filter(tipo=Termino.Tipo.SERIE, activo=True).filter(en_arbol())
            if self.instance.pk:
                padres = padres.exclude(pk=self.instance.pk)
            self.fields["padre"].queryset = padres.select_related("padre__padre").order_by("orden", "termino")
            self.fields["padre"].label_from_instance = lambda t: t.ruta
            self.fields["padre"].label = "Va dentro de"
            self.fields["padre"].help_text = ("Para una subserie, su serie; para una unidad documental, su subserie. "
                                              "Vacío: serie (primer nivel) o término suelto.")
            self.fields["acceso"].help_text = ("Lo pone la TCA del equipo (INS.05) al cargarla desde Instrumentos "
                                               "archivísticos. Si lo cambia aquí, la próxima carga de la TCA lo reemplaza.")

    def clean(self):
        datos = super().clean()
        padre = datos.get("padre")
        clave = Termino.clave_ruta(*(padre.partes if padre else []), datos.get("termino", ""))
        repetido = Termino.objects.filter(tipo=datos.get("tipo"), normalizado=clave[:200])
        if self.instance.pk:
            repetido = repetido.exclude(pk=self.instance.pk)
        if repetido.exists():
            raise forms.ValidationError("Ese término ya existe en esa categoría.")
        return datos



MAX_DOCUMENTO = 25 * 1024 * 1024
AYUDA_DOCUMENTO = ("Word, PDF, Excel, OpenDocument, XML o XHTML, hasta 25 MB. El sistema lo guarda en la carpeta del instrumento "
                   "(instancia\\media\\instrumentos\\<código>\\), junto con sus demás versiones.")


def _revisar_documento(f):
    if f and f.size > MAX_DOCUMENTO:
        raise forms.ValidationError("El archivo pesa más de 25 MB.")
    return f


class InstrumentoForm(_Base):
    """Datos de un instrumento archivístico. El código no cambia después de creado: nombra su carpeta."""

    class Meta:
        model = Instrumento
        fields = ["codigo", "nombre", "tipo", "objetivo", "normativa", "modulo", "nodos", "responsable", "estado",
                  "fecha_aprobacion", "proxima_revision", "publico"]
        widgets = {"fecha_aprobacion": forms.DateInput(), "proxima_revision": forms.DateInput(),
                   "nodos": forms.SelectMultiple(attrs={"size": 8}), "objetivo": forms.Textarea(attrs={"rows": 3}),
                   "normativa": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.avisos: list[str] = []
        self.fields["nodos"].queryset = UnidadDescripcion.objects.filter(
            nivel__in=[Nivel.FONDO, Nivel.SECCION, Nivel.SUBSECCION, Nivel.SERIE]).order_by("fondo_id", "orden", "id")
        self.fields["nodos"].label_from_instance = lambda u: f"{u.get_nivel_display()} · {u.titulo}"
        self.fields["nodos"].required = False
        self.fields["nodos"].help_text = "Fondo, sección, subsección o serie a los que se aplica (Ctrl + clic para varios)."
        if self.instance.pk:
            self.fields["codigo"].disabled = True
            self.fields["codigo"].help_text = "El código no cambia: nombra la carpeta de los documentos del instrumento."

    def clean_codigo(self):
        if self.instance.pk:
            return self.instance.codigo
        return (self.cleaned_data.get("codigo") or "").strip().upper()

    def clean(self):
        datos = super().clean()
        modulo = datos.get("modulo")
        if modulo:
            otro = Instrumento.objects.filter(modulo=modulo, activo=True).exclude(estado=Instrumento.Estado.DEROGADO)
            if self.instance.pk:
                otro = otro.exclude(pk=self.instance.pk)
            if otro.exists() and datos.get("estado") != Instrumento.Estado.DEROGADO:
                self.add_error("modulo", f"El módulo ya está relacionado con {otro.first()}. Derogue ese instrumento "
                                         "primero o deje este sin módulo.")
        return datos


class NuevoInstrumentoForm(InstrumentoForm):
    """Instrumento nuevo con su documento (versión 1) en un solo paso.

    Si el documento es un .docx del equipo, el encabezado de página («Código: INS.06», «Versión: 1») completa el
    código, el nombre y el número de versión que se dejen vacíos, y avisa si no coinciden con lo escrito.
    """

    archivo = forms.FileField(label="Documento", help_text=AYUDA_DOCUMENTO,
                              validators=[FileExtensionValidator(EXTENSIONES_INSTRUMENTO)])
    numero = forms.CharField(label="Versión del documento", max_length=20, required=False, initial="1",
                             help_text="Vacío: la del encabezado del documento o la 1.")
    fecha_documento = forms.DateField(label="Fecha del documento", required=False, widget=forms.DateInput())
    fecha_copia = forms.DateField(label="Fecha de copia", required=False)
    cambios = forms.CharField(label="Observaciones de esta versión", required=False, initial="Primera versión.",
                              widget=forms.Textarea(attrs={"rows": 2}))
    actualizar_sistema = forms.BooleanField(
        label="Si el módulo es BANTER o TCA, actualizar el sistema con este documento al guardar", required=False,
        initial=False)
    incluir_en_paquete = forms.BooleanField(
        label="Incluir en el paquete de instalación (datos\\instrumentos), como el INS.03 y el INS.05", required=False,
        help_text="Modo desarrollador: la próxima instalación desde la USB lo trae cargado.")

    def __init__(self, *a, desarrollador=False, **kw):
        super().__init__(*a, **kw)
        self.fields["codigo"].required = False
        self.fields["codigo"].help_text = ("Ej.: INS.06. Vacío: el del encabezado del documento. No cambia después: "
                                           "nombra la carpeta de los documentos.")
        self.fields["nombre"].required = False
        self.fields["nombre"].help_text = "Vacío: el título del encabezado del documento."
        self.fields["fecha_documento"].widget.input_type = "date"
        if not desarrollador:
            self.fields.pop("incluir_en_paquete")

    def clean_archivo(self):
        return _revisar_documento(self.cleaned_data.get("archivo"))

    def clean(self):
        archivo = self.cleaned_data.get("archivo")
        if archivo and archivo.name.lower().endswith(".docx"):
            from .services import instructivos

            codigo, version, titulo = instructivos.encabezado(archivo)
            escrito = (self.cleaned_data.get("codigo") or "").strip().upper()
            if codigo and not escrito:
                self.cleaned_data["codigo"] = codigo
            elif codigo and escrito and codigo != escrito:
                self.avisos.append(f"El encabezado del documento dice «{codigo}» y el instrumento se registró como "
                                   f"«{escrito}».")
            if titulo and not (self.cleaned_data.get("nombre") or "").strip():
                self.cleaned_data["nombre"] = titulo[:200]  # el título oficial, tal como lo escribe el equipo
            if version and not (self.cleaned_data.get("numero") or "").strip():
                self.cleaned_data["numero"] = version
        if not self.cleaned_data.get("numero", "").strip():
            self.cleaned_data["numero"] = "1"
        datos = super().clean()
        # El formato del código y que no se repita los valida el modelo; aquí, que no falte.
        datos["codigo"] = (datos.get("codigo") or "").strip().upper()
        if not datos["codigo"]:
            self.add_error("codigo", "Escriba el código del instrumento (p. ej. INS.06) o adjunte un .docx con el "
                                     "código en su encabezado.")
        if not (datos.get("nombre") or "").strip():
            self.add_error("nombre", "Escriba el nombre del instrumento.")
        return datos


class VersionInstrumentoForm(_Base):
    """Versión nueva de un instrumento: el documento con su número, fecha y cambios."""

    actualizar_sistema = forms.BooleanField(
        label="Actualizar el sistema con este documento al guardar", required=False, initial=False)

    class Meta:
        model = VersionInstrumento
        fields = ["numero", "archivo", "fecha_documento", "fecha_copia", "cambios", "vigente"]
        widgets = {"fecha_documento": forms.DateInput(), "cambios": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *a, instrumento=None, **kw):
        super().__init__(*a, **kw)
        self.instrumento = instrumento
        self.avisos: list[str] = []
        self.fields["vigente"].initial = not (instrumento and instrumento.modulo in ("banter", "tca"))
        self.fields["vigente"].label = "Es la versión vigente"
        self.fields["archivo"].help_text = AYUDA_DOCUMENTO
        self.fields["numero"].required = False
        if instrumento is not None:
            from .services.instrumentos import siguiente_numero

            self.fields["numero"].initial = siguiente_numero(instrumento)
            self.fields["numero"].help_text = "Vacío: la del encabezado del documento o la siguiente."
        if instrumento is None or instrumento.modulo not in ("banter", "tca"):
            self.fields.pop("actualizar_sistema")
        else:
            self.fields["actualizar_sistema"].help_text = (
                "Lee la tabla del documento y actualiza el " + ("BANTER y la clasificación propuesta."
                                                                 if instrumento.modulo == "banter" else
                                                                 "acceso de cada serie y la versión pública."))

    def clean_archivo(self):
        return _revisar_documento(self.cleaned_data.get("archivo"))

    def clean(self):
        datos = super().clean()
        archivo = datos.get("archivo")
        numero = (datos.get("numero") or "").strip()
        if archivo and archivo.name.lower().endswith(".docx") and self.instrumento is not None:
            from .services import instructivos

            codigo, version, _ = instructivos.encabezado(archivo)
            if codigo and codigo != self.instrumento.codigo:
                self.avisos.append(f"El encabezado del documento dice «{codigo}» y el instrumento es "
                                   f"{self.instrumento.codigo}.")
            if version and not numero:
                if self.instrumento.versiones.filter(numero=version).exists():
                    self.avisos.append(f"El encabezado del documento dice versión {version}, que ya está cargada: se "
                                       "registró como la siguiente. Corrija el encabezado en el documento si hace falta.")
                else:
                    numero = version
        if not numero and self.instrumento is not None:
            from .services.instrumentos import siguiente_numero

            numero = siguiente_numero(self.instrumento)
        if self.instrumento is not None and self.instrumento.versiones.filter(numero=numero).exists():
            self.add_error("numero", f"Ya hay una versión {numero}. Escriba otro número.")
        datos["numero"] = numero
        return datos


class AnularVersionForm(forms.Form):
    motivo = forms.CharField(label="Motivo de la anulación", max_length=255,
                             widget=forms.TextInput(attrs={"class": "campo",
                                                           "placeholder": "Ej.: se cargó el documento equivocado"}))


class OriginalForm(forms.Form):
    archivo = forms.FileField(required=False, validators=[FileExtensionValidator(EXTENSIONES_INSTRUMENTO)],
                              help_text=AYUDA_DOCUMENTO)
    fecha_copia = forms.DateField(label="Fecha de copia", widget=forms.DateInput(attrs={"type": "date", "class": "campo"}))

    def clean_archivo(self):
        return _revisar_documento(self.cleaned_data.get("archivo"))
