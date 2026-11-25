"""Modelo de datos del SGD Acervo.

Separación deliberada (igual que ICA-AtoM):
  * Descripción intelectual multinivel ISAD(G): Fondo > Sección > Subsección >
    Serie > Subserie > Expediente > Unidad documental (UnidadDescripcion).
  * Ubicación física: Depósito > Estante (cara) > Entrepaño > Caja (Caja).
    Una unidad apunta a su caja; la caja sabe qué LED la representa.

El modelo es portable a PostgreSQL sin cambios (pensado como módulo de CiviData).
"""
from __future__ import annotations

import hashlib
import json

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

from .services.normalizar import normalizar

color_hex = RegexValidator(r"^#[0-9A-Fa-f]{6}$", "Use un color hexadecimal, por ejemplo #1F3A5F.")


# ---------------------------------------------------------------------------
# Configuración (registro único)
# ---------------------------------------------------------------------------
class Configuracion(models.Model):
    class Tema(models.TextChoices):
        AUTO = "auto", "Automático (según el equipo)"
        CLARO = "claro", "Claro"
        OSCURO = "oscuro", "Oscuro"

    class DriverLed(models.TextChoices):
        DESACTIVADO = "desactivado", "Desactivado"
        SIMULADOR = "simulador", "Animación en pantalla (sin hardware)"
        SERIAL = "serial", "Controlador USB (serial)"
        HTTP = "http", "Controlador en red local (HTTP)"

    class MotorIA(models.TextChoices):
        REGLAS = "reglas", "Intérprete por reglas (sin modelo)"
        OPENAI = "openai", "llama.cpp / servidor local compatible OpenAI"
        OLLAMA = "ollama", "Ollama (local)"

    # Identidad institucional
    nombre_institucion = models.CharField(max_length=160, default="Instituto de Cultura de El Carmen de Viboral")
    nombre_sistema = models.CharField(max_length=80, default="Acervo Histórico")
    subtitulo = models.CharField(max_length=160, default="Centro de Historia Municipal de El Carmen de Viboral")
    codigo_repositorio = models.CharField(
        max_length=40, default="CO170-AN-AHCV",
        help_text="Prefijo de los códigos de referencia (país-departamento-archivo).",
    )
    logo = models.FileField(
        upload_to="apariencia/", blank=True,
        validators=[FileExtensionValidator(["png", "jpg", "jpeg", "svg", "webp"])],
    )
    fondo = models.FileField(
        "imagen de fondo", upload_to="apariencia/", blank=True,
        validators=[FileExtensionValidator(["png", "jpg", "jpeg", "webp"])],
    )
    opacidad_fondo = models.PositiveSmallIntegerField(default=12, validators=[MaxValueValidator(100)])
    color_primario = models.CharField(max_length=7, default="#1E5B47", validators=[color_hex])
    color_acento = models.CharField(max_length=7, default="#2B4C9B", validators=[color_hex])
    color_superficie = models.CharField(max_length=7, default="#F2F3EF", validators=[color_hex])
    tema = models.CharField(max_length=10, choices=Tema.choices, default=Tema.AUTO)

    # Acceso
    consulta_publica = models.BooleanField(
        default=True,
        help_text="Permite consultar el catálogo sin iniciar sesión (solo lectura y solo registros públicos).",
    )
    led_en_consulta_publica = models.BooleanField(
        default=False, help_text="Permite que la consulta pública encienda los LED de la estantería."
    )

    # Navegación lumínica
    led_driver = models.CharField("controlador", max_length=12, choices=DriverLed.choices, default=DriverLed.SIMULADOR)
    led_puerto = models.CharField("puerto USB", max_length=60, blank=True, default="", help_text="Ej.: COM3 (Windows) o /dev/ttyACM0 (Raspberry Pi).")
    led_url = models.CharField("dirección en la red local", max_length=120, blank=True, default="", help_text="Ej.: http://192.168.1.50 (controlador en red local).")
    led_brillo = models.PositiveSmallIntegerField("brillo", default=90, validators=[MaxValueValidator(255)])
    led_segundos = models.PositiveSmallIntegerField(
        "apagado automático (s)", default=90, validators=[MinValueValidator(5), MaxValueValidator(3600)]
    )
    led_max_cajas = models.PositiveSmallIntegerField("máximo de cajas encendidas a la vez", default=8, validators=[MinValueValidator(1), MaxValueValidator(60)])
    led_colores = models.JSONField(default=dict, blank=True)

    # IA local
    ia_motor = models.CharField("motor", max_length=10, choices=MotorIA.choices, default=MotorIA.REGLAS)
    ia_url = models.CharField("dirección del servidor del modelo", max_length=120, blank=True, default="http://127.0.0.1:8080")
    ia_modelo = models.CharField("nombre del modelo", max_length=80, blank=True, default="")
    ia_tiempo_max = models.PositiveSmallIntegerField(
        "tiempo máximo (s)", default=25, validators=[MinValueValidator(2), MaxValueValidator(300)]
    )

    # Respaldo
    ruta_respaldo = models.CharField(
        "carpeta de respaldo", max_length=255, blank=True, default="",
        help_text="Carpeta de destino (p. ej. E:\\RESPALDOS_ACERVO en el disco externo). Vacío = carpeta interna.",
    )
    respaldos_a_conservar = models.PositiveSmallIntegerField("respaldos a conservar", default=30, validators=[MinValueValidator(1)])

    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "configuración"
        verbose_name_plural = "configuración"

    COLORES_LED_DEFECTO = {
        "ubicacion": "#18C964",   # verde: aquí está lo que busca
        "varias": "#F5A524",      # ámbar: una de varias coincidencias
        "en_consulta": "#3B82F6", # azul: el documento está fuera, en consulta
        "restringido": "#E5484D", # rojo: acceso restringido, requiere autorización
        "intervencion": "#A855F7",# violeta: restauración o digitalización
    }

    def colores_led(self) -> dict:
        return {**self.COLORES_LED_DEFECTO, **(self.led_colores or {})}

    @classmethod
    def actual(cls) -> "Configuracion":
        obj = cls.objects.first()
        if obj is None:
            obj = cls.objects.create()
        return obj

    def save(self, *args, **kwargs):
        if not self.pk and Configuracion.objects.exists():
            self.pk = Configuracion.objects.first().pk
        super().save(*args, **kwargs)

    def __str__(self):
        return "Configuración del sistema"


# ---------------------------------------------------------------------------
# Ubicación física
# ---------------------------------------------------------------------------
class Deposito(models.Model):
    codigo = models.CharField(max_length=20, unique=True, help_text="Ej.: 3")
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True)

    class Meta:
        ordering = ["codigo"]
        verbose_name = "depósito"

    def __str__(self):
        return self.nombre


class Estante(models.Model):
    class OrdenLed(models.TextChoices):
        IZQ_DER = "izq_der", "Izquierda → derecha"
        DER_IZQ = "der_izq", "Derecha → izquierda"

    deposito = models.ForeignKey(Deposito, on_delete=models.PROTECT, related_name="estantes")
    numero = models.PositiveSmallIntegerField()
    cara = models.CharField(max_length=2, default="A")
    nombre = models.CharField(max_length=80, blank=True)
    entrepanos = models.PositiveSmallIntegerField(default=5, validators=[MinValueValidator(1), MaxValueValidator(20)])
    cajas_por_entrepano = models.PositiveSmallIntegerField(default=4, validators=[MinValueValidator(1), MaxValueValidator(30)])
    entrepano_1_arriba = models.BooleanField(default=True, help_text="El entrepaño 1 es el superior.")

    # Mapa LED: tira direccionable (WS2812B/SK6812) recorriendo los entrepaños.
    led_canal = models.PositiveSmallIntegerField(default=0, help_text="Salida del controlador (0 si hay una sola tira).")
    led_inicio = models.PositiveIntegerField(default=0, help_text="Índice del primer LED de este estante en la tira.")
    leds_por_caja = models.PositiveSmallIntegerField(default=3, validators=[MinValueValidator(1), MaxValueValidator(60)])
    leds_entre_entrepanos = models.PositiveSmallIntegerField(default=0, help_text="LED sin uso entre un entrepaño y el siguiente.")
    orden_led = models.CharField(max_length=8, choices=OrdenLed.choices, default=OrdenLed.IZQ_DER)
    serpentina = models.BooleanField(default=False, help_text="La tira va y vuelve (zigzag) entre entrepaños.")
    orden_mapa = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["deposito__codigo", "orden_mapa", "numero", "cara"]
        unique_together = [("deposito", "numero", "cara")]

    def __str__(self):
        return self.nombre or f"Estante {self.numero}, cara {self.cara}"

    @property
    def leds_por_entrepano(self) -> int:
        return self.cajas_por_entrepano * self.leds_por_caja + self.leds_entre_entrepanos

    @property
    def total_leds(self) -> int:
        return self.entrepanos * self.leds_por_entrepano

    def indices_led(self, entrepano: int, posicion: int) -> list[int]:
        """Índices de LED (absolutos en la tira) para una posición del estante."""
        if not (1 <= entrepano <= self.entrepanos and 1 <= posicion <= self.cajas_por_entrepano):
            return []
        fila = entrepano - 1
        pos = posicion - 1
        izq_der = self.orden_led == self.OrdenLed.IZQ_DER
        if self.serpentina and fila % 2 == 1:
            izq_der = not izq_der
        if not izq_der:
            pos = self.cajas_por_entrepano - 1 - pos
        inicio = self.led_inicio + fila * self.leds_por_entrepano + pos * self.leds_por_caja
        return list(range(inicio, inicio + self.leds_por_caja))


class Caja(models.Model):
    estante = models.ForeignKey(Estante, on_delete=models.PROTECT, related_name="cajas")
    entrepano = models.PositiveSmallIntegerField()
    posicion = models.PositiveSmallIntegerField(help_text="Posición de izquierda a derecha en el entrepaño.")
    numero = models.PositiveIntegerField(help_text="Número de caja rotulado.")
    fondo = models.ForeignKey(
        "UnidadDescripcion", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="cajas", limit_choices_to={"nivel": "fondo"},
    )
    rotulo = models.CharField(max_length=160, blank=True)
    led_inicio_manual = models.PositiveIntegerField(null=True, blank=True, help_text="Solo si la caja no sigue el patrón del estante.")
    notas = models.TextField(blank=True)

    class Meta:
        ordering = ["estante", "entrepano", "posicion"]
        unique_together = [("estante", "entrepano", "posicion")]

    def __str__(self):
        return f"Caja {self.numero}"

    def clean(self):
        e = self.estante
        if e and not (1 <= self.entrepano <= e.entrepanos):
            raise ValidationError({"entrepano": f"El estante tiene {e.entrepanos} entrepaños."})
        if e and not (1 <= self.posicion <= e.cajas_por_entrepano):
            raise ValidationError({"posicion": f"El entrepaño admite {e.cajas_por_entrepano} cajas."})

    def indices_led(self) -> list[int]:
        if self.led_inicio_manual is not None:
            return list(range(self.led_inicio_manual, self.led_inicio_manual + self.estante.leds_por_caja))
        return self.estante.indices_led(self.entrepano, self.posicion)

    @property
    def ubicacion_texto(self) -> str:
        e = self.estante
        return (
            f"Depósito {e.deposito.codigo}, estante {e.numero} cara {e.cara}, "
            f"entrepaño {self.entrepano}, caja {self.numero}"
        )

    @property
    def ubicacion_corta(self) -> str:
        return f"Caja {self.numero}, entrepaño {self.entrepano}, estante {self.estante.numero}{self.estante.cara}"


# ---------------------------------------------------------------------------
# Descripción archivística ISAD(G)
# ---------------------------------------------------------------------------
class Nivel(models.TextChoices):
    FONDO = "fondo", "Fondo"
    SECCION = "seccion", "Sección"
    SUBSECCION = "subseccion", "Subsección"
    SERIE = "serie", "Serie"
    SUBSERIE = "subserie", "Subserie"
    EXPEDIENTE = "expediente", "Expediente (unidad documental compuesta)"
    UNIDAD = "unidad", "Unidad documental"


ORDEN_NIVELES = [n.value for n in Nivel]
NIVELES_AGRUPADORES = {Nivel.FONDO, Nivel.SECCION, Nivel.SUBSECCION, Nivel.SERIE, Nivel.SUBSERIE}


class NivelAcceso(models.TextChoices):
    PUBLICO = "publico", "Pública"
    CLASIFICADA = "clasificada", "Clasificada (Ley 1712, art. 18)"
    RESERVADA = "reservada", "Reservada (Ley 1712, art. 19)"


class Estado(models.TextChoices):
    DISPONIBLE = "disponible", "Disponible en estantería"
    EN_CONSULTA = "en_consulta", "En consulta / préstamo"
    INTERVENCION = "intervencion", "En restauración o digitalización"
    NO_LOCALIZADO = "no_localizado", "No localizado"


class Conservacion(models.TextChoices):
    BUENO = "bueno", "Bueno"
    REGULAR = "regular", "Regular"
    MALO = "malo", "Malo (requiere intervención)"
    SIN_EVALUAR = "", "Sin evaluar"


class Disposicion(models.TextChoices):
    CT = "CT", "Conservación total"
    S = "S", "Selección"
    MT = "MT", "Microfilmación / digitalización"
    E = "E", "Eliminación"
    NA = "", "No definida"


class UnidadDescripcion(models.Model):
    """Una descripción ISAD(G) en cualquier nivel (26 elementos + control local)."""

    padre = models.ForeignKey("self", verbose_name="unidad superior", null=True, blank=True, on_delete=models.PROTECT, related_name="hijos")
    fondo = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="+",
        help_text="Fondo raíz (se calcula solo).", editable=False,
    )
    nivel = models.CharField("nivel de descripción (3.1.4)", max_length=12, choices=Nivel.choices)
    orden = models.PositiveIntegerField(default=0)
    codigo_ccd = models.CharField(
        "código en el cuadro de clasificación", max_length=30, blank=True,
        help_text="Código de clasificación (sección.serie.subserie), p. ej. 200.45.",
    )

    # 3.1 Área de identificación
    codigo_referencia = models.CharField("código de referencia (3.1.1)", max_length=120, blank=True, db_index=True)
    titulo = models.CharField("título (3.1.2)", max_length=500)
    fecha_texto = models.CharField("fecha(s) tal como aparece (3.1.3)", max_length=120, blank=True)
    fecha_inicial = models.DateField("fecha inicial", null=True, blank=True)
    fecha_final = models.DateField(null=True, blank=True)
    anio_inicial = models.PositiveSmallIntegerField("año inicial", null=True, blank=True, db_index=True)
    anio_final = models.PositiveSmallIntegerField("año final", null=True, blank=True, db_index=True)
    volumen_soporte = models.CharField("volumen y soporte (3.1.5)", max_length=255, blank=True)
    soporte = models.CharField(max_length=40, blank=True, default="Papel")
    folios = models.PositiveIntegerField(null=True, blank=True)
    folios_rango = models.CharField("rango de folios", max_length=60, blank=True)

    # 3.2 Área de contexto
    productor = models.CharField("nombre del productor (3.2.1)", max_length=255, blank=True)
    historia_institucional = models.TextField("historia institucional / reseña biográfica (3.2.2)", blank=True)
    historia_archivistica = models.TextField("historia archivística (3.2.3)", blank=True)
    forma_ingreso = models.TextField("forma de ingreso (3.2.4)", blank=True)

    # 3.3 Área de contenido y estructura
    alcance_contenido = models.TextField("alcance y contenido (3.3.1)", blank=True)
    valoracion = models.TextField("valoración, selección y eliminación (3.3.2)", blank=True)
    nuevos_ingresos = models.TextField("nuevos ingresos (3.3.3)", blank=True)
    organizacion = models.CharField("organización (3.3.4)", max_length=255, blank=True)

    # 3.4 Área de condiciones de acceso y utilización
    condiciones_acceso = models.TextField("condiciones de acceso (3.4.1)", blank=True)
    condiciones_reproduccion = models.TextField("condiciones de reproducción (3.4.2)", blank=True)
    lengua_escritura = models.CharField("lengua / escritura (3.4.3)", max_length=120, blank=True, default="Español")
    caracteristicas_fisicas = models.TextField("características físicas y requisitos técnicos (3.4.4)", blank=True)
    instrumentos_descripcion = models.TextField("instrumentos de descripción (3.4.5)", blank=True)

    # 3.5 Área de documentación asociada
    originales = models.TextField("existencia y localización de originales (3.5.1)", blank=True)
    copias = models.TextField("existencia y localización de copias (3.5.2)", blank=True)
    unidades_relacionadas = models.TextField("unidades de descripción relacionadas (3.5.3)", blank=True)
    publicaciones = models.TextField("nota de publicaciones (3.5.4)", blank=True)

    # 3.6 Área de notas
    notas = models.TextField("notas (3.6.1)", blank=True)

    # 3.7 Área de control de la descripción
    nota_archivero = models.TextField("nota del archivero (3.7.1)", blank=True)
    reglas_normas = models.CharField(
        "reglas o normas (3.7.2)", max_length=255, blank=True,
        default="ISAD(G) 2.ª ed.; NTC 4095; Acuerdo AGN 001 de 2024",
    )
    fechas_descripcion = models.CharField("fecha(s) de la descripción (3.7.3)", max_length=120, blank=True)

    # Puntos de acceso
    lugares = models.TextField("puntos de acceso geográficos", blank=True)
    nombres = models.TextField("puntos de acceso de nombres / cargos", blank=True)
    temas = models.TextField("puntos de acceso temáticos", blank=True)

    # Acceso (TCA) y estado
    nivel_acceso = models.CharField("nivel de acceso", max_length=12, choices=NivelAcceso.choices, default=NivelAcceso.PUBLICO)
    fundamento_acceso = models.CharField("fundamento de la restricción", max_length=255, blank=True, help_text="Norma que sustenta la restricción.")
    estado = models.CharField("estado", max_length=14, choices=Estado.choices, default=Estado.DISPONIBLE)
    conservacion = models.CharField("estado de conservación", max_length=10, choices=Conservacion.choices, blank=True, default="")
    disposicion_final = models.CharField("disposición final", max_length=2, choices=Disposicion.choices, blank=True, default="CT")

    # Ubicación física
    caja = models.ForeignKey(Caja, verbose_name="caja", null=True, blank=True, on_delete=models.SET_NULL, related_name="unidades")
    legajo = models.CharField("legajo / carpeta", max_length=40, blank=True)

    # Control técnico
    clasificacion_propuesta = models.BooleanField(
        default=False, help_text="La ubicación en el cuadro de clasificación fue propuesta automáticamente y debe validarse."
    )
    alertas_calidad = models.JSONField(default=list, blank=True)
    origen = models.CharField(max_length=160, blank=True, help_text="Archivo y fila de importación.")
    texto_busqueda = models.TextField(editable=False, blank=True)
    creado = models.DateTimeField(auto_now_add=True)
    modificado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["orden", "id"]
        verbose_name = "unidad de descripción"
        verbose_name_plural = "unidades de descripción"
        indexes = [
            models.Index(fields=["nivel", "fondo"]),
            models.Index(fields=["padre", "orden"]),
            models.Index(fields=["estado"]),
        ]

    def __str__(self):
        return self.titulo

    def get_absolute_url(self):
        return reverse("acervo:unidad", args=[self.pk])

    # --- jerarquía ----------------------------------------------------------
    def ancestros(self) -> list["UnidadDescripcion"]:
        cadena, nodo, vistos = [], self.padre, set()
        while nodo is not None and nodo.pk not in vistos:
            vistos.add(nodo.pk)
            cadena.append(nodo)
            nodo = nodo.padre
        return list(reversed(cadena))

    def clean(self):
        if self.padre_id:
            if self.pk and self.padre_id == self.pk:
                raise ValidationError({"padre": "Una unidad no puede ser su propio padre."})
            if self.pk and any(a.pk == self.pk for a in self.padre.ancestros()):
                raise ValidationError({"padre": "Esto crearía un ciclo en la jerarquía."})
            if ORDEN_NIVELES.index(self.nivel) <= ORDEN_NIVELES.index(self.padre.nivel):
                raise ValidationError({"nivel": "El nivel debe ser inferior al de la unidad superior."})
        elif self.nivel != Nivel.FONDO:
            raise ValidationError({"padre": "Solo un fondo puede estar en la raíz del cuadro."})

    @property
    def es_restringida(self) -> bool:
        return self.nivel_acceso != NivelAcceso.PUBLICO

    @property
    def fechas(self) -> str:
        if self.anio_inicial and self.anio_final and self.anio_final != self.anio_inicial:
            return f"{self.anio_inicial}–{self.anio_final}"
        if self.fecha_inicial:
            return self.fecha_inicial.strftime("%d/%m/%Y")
        if self.anio_inicial:
            return str(self.anio_inicial)
        return self.fecha_texto or "s. f."

    def construir_texto_busqueda(self) -> str:
        partes = [
            self.codigo_referencia, self.codigo_ccd, self.titulo, self.fecha_texto,
            str(self.anio_inicial or ""), self.productor, self.alcance_contenido,
            self.lugares, self.nombres, self.temas, self.notas, self.legajo,
        ]
        return normalizar(" ".join(p for p in partes if p))

    def save(self, *args, **kwargs):
        self.texto_busqueda = self.construir_texto_busqueda()
        if self.nivel == Nivel.FONDO:
            self.fondo_id = None
        elif self.padre_id:
            padre = self.padre
            self.fondo_id = padre.pk if padre.nivel == Nivel.FONDO else padre.fondo_id
        if self.fecha_inicial and not self.anio_inicial:
            self.anio_inicial = self.fecha_inicial.year
        if self.fecha_final and not self.anio_final:
            self.anio_final = self.fecha_final.year
        if self.anio_inicial and not self.anio_final:
            self.anio_final = self.anio_inicial
        super().save(*args, **kwargs)


class ObjetoDigital(models.Model):
    """Imagen o PDF de la unidad (digitalización). Se guarda su huella SHA-256."""

    unidad = models.ForeignKey(UnidadDescripcion, on_delete=models.CASCADE, related_name="objetos")
    archivo = models.FileField(
        upload_to="objetos/%Y/",
        validators=[FileExtensionValidator(["pdf", "jpg", "jpeg", "png", "tif", "tiff", "webp"])],
    )
    descripcion = models.CharField(max_length=255, blank=True)
    sha256 = models.CharField(max_length=64, editable=False)
    tamano = models.PositiveBigIntegerField(default=0, editable=False)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "objeto digital"
        verbose_name_plural = "objetos digitales"

    def save(self, *args, **kwargs):
        if self.archivo and not self.sha256:
            h = hashlib.sha256()
            for bloque in self.archivo.chunks():
                h.update(bloque)
            self.sha256 = h.hexdigest()
            self.tamano = self.archivo.size
        super().save(*args, **kwargs)


class Consulta(models.Model):
    """Registro de consultas en sala y préstamos del documento físico."""

    unidad = models.ForeignKey(UnidadDescripcion, on_delete=models.CASCADE, related_name="consultas")
    solicitante = models.CharField(max_length=160)
    documento_identidad = models.CharField(max_length=40, blank=True)
    proposito = models.CharField(max_length=255, blank=True)
    salida = models.DateTimeField(default=timezone.now)
    devolucion = models.DateTimeField(null=True, blank=True)
    observaciones = models.TextField(blank=True)

    class Meta:
        ordering = ["-salida"]

    @property
    def abierta(self) -> bool:
        return self.devolucion is None


class Termino(models.Model):
    """Banco terminológico (BANTER) y vocabularios controlados."""

    class Tipo(models.TextChoices):
        SERIE = "serie", "Serie / subserie"
        TIPOLOGIA = "tipologia", "Tipología documental"
        PRODUCTOR = "productor", "Productor / dependencia"
        TEMA = "tema", "Tema"
        LUGAR = "lugar", "Lugar"

    tipo = models.CharField(max_length=12, choices=Tipo.choices)
    termino = models.CharField(max_length=200)
    definicion = models.TextField(blank=True)
    variantes = models.TextField(blank=True, help_text="Formas encontradas en los datos (una por línea).")
    fuente = models.CharField(max_length=200, blank=True)
    normalizado = models.CharField(max_length=200, editable=False, db_index=True)

    class Meta:
        ordering = ["tipo", "termino"]
        unique_together = [("tipo", "normalizado")]
        verbose_name = "término"

    def save(self, *args, **kwargs):
        self.normalizado = normalizar(self.termino)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.termino


class LoteImportacion(models.Model):
    archivo = models.CharField(max_length=255)
    sha256 = models.CharField(max_length=64)
    fecha = models.DateTimeField(auto_now_add=True)
    registros = models.PositiveIntegerField(default=0)
    informe = models.JSONField(default=dict)

    class Meta:
        ordering = ["-fecha"]
        verbose_name = "lote de importación"
        verbose_name_plural = "lotes de importación"


# ---------------------------------------------------------------------------
# Auditoría encadenada (autenticidad e integridad — Ley 594 art. 19)
# ---------------------------------------------------------------------------
class EventoAuditoria(models.Model):
    fecha = models.DateTimeField(default=timezone.now, db_index=True)
    usuario = models.CharField(max_length=150, blank=True)
    accion = models.CharField(max_length=40)
    objeto = models.CharField(max_length=80, blank=True)
    objeto_id = models.CharField(max_length=40, blank=True)
    descripcion = models.CharField(max_length=500)
    datos = models.JSONField(default=dict, blank=True)
    hash_anterior = models.CharField(max_length=64, editable=False)
    hash = models.CharField(max_length=64, editable=False, unique=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "evento de auditoría"
        verbose_name_plural = "eventos de auditoría"

    def contenido_canonico(self) -> str:
        return json.dumps(
            {
                "fecha": self.fecha.isoformat(),
                "usuario": self.usuario,
                "accion": self.accion,
                "objeto": self.objeto,
                "objeto_id": self.objeto_id,
                "descripcion": self.descripcion,
                "datos": self.datos,
                "anterior": self.hash_anterior,
            },
            sort_keys=True, ensure_ascii=False, default=str,
        )

    def calcular_hash(self) -> str:
        return hashlib.sha256(self.contenido_canonico().encode("utf-8")).hexdigest()

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("Los eventos de auditoría no se modifican.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Los eventos de auditoría no se eliminan.")
