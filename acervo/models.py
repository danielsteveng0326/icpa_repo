"""Modelo de datos de Cántaro.

Separación deliberada (igual que ICA-AtoM):
  * Descripción intelectual multinivel ISAD(G): Fondo > Sección > Subsección >
    Serie > Subserie > Unidad compuesta > Unidad simple (UnidadDescripcion).
  * Ubicación física (requisitos v2, 4.3, decisión 8.2): Depósito > Estante (el
    tramo) > Cuerpo (cada módulo vertical) > Entrepaño > posición > Caja. La
    signatura corta es ES-CU-EN (P11, P30), p. ej. «ES1-CU1-EN1».
    Una unidad apunta a su caja; la caja sabe qué LED la representa. El mapa de
    LED vive en el cuerpo (LED inicial, LED por caja) y la caja guarda su
    excepción manual: la vista de sala y la tira usan el mismo estado.

El modelo es portable a PostgreSQL sin cambios.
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

# Salvaguarda de conservación (requisitos v2, 4.3): brillo máximo del 20 % (51 de 255).
BRILLO_MAXIMO = 51
# 60 LED/m y unos 22 cm de frente por caja Norma N.º 12 (requisitos v2, 4.3).
LEDS_POR_CAJA_DEFECTO = 13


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
    nombre_institucion = models.CharField(max_length=160, default="Alcaldía de El Carmen de Viboral")
    presentacion = models.TextField("Presentación del archivo", blank=True,
        default="El archivo conserva documentos de la Alcaldía de El Carmen de Viboral. Sus expedientes permiten conocer las decisiones de la administración municipal y la vida cotidiana de sus habitantes.")
    nombre_sistema = models.CharField(max_length=80, default=settings.NOMBRE_PRODUCTO)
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
    dibujar_sin_registro = models.BooleanField(
        "dibujar las posiciones sin caja registrada", default=True,
        help_text="Como en la foto del depósito: un lugar sin caja en el sistema se dibuja como caja sin número.",
    )

    # Acceso
    consulta_publica = models.BooleanField(
        default=True,
        help_text="Permite consultar el catálogo sin iniciar sesión (solo lectura y solo registros públicos).",
    )
    led_en_consulta_publica = models.BooleanField(
        default=False, help_text="Permite que la consulta pública encienda los LED de la estantería."
    )
    direccion_red = models.CharField(
        "dirección del sistema en la red local", max_length=120, blank=True, default="",
        help_text="Ej.: http://192.168.1.20:8000. La usan el QR de los rótulos y el enlace permanente de las fichas. "
                  "Si cambia, hay que reimprimir los rótulos.",
    )

    # Navegación lumínica
    led_driver = models.CharField("controlador", max_length=12, choices=DriverLed.choices, default=DriverLed.SIMULADOR)
    led_puerto = models.CharField("puerto USB", max_length=60, blank=True, default="", help_text="Ej.: COM3 (Windows) o /dev/ttyACM0 (Raspberry Pi).")
    led_url = models.CharField("dirección en la red local", max_length=120, blank=True, default="", help_text="Ej.: http://192.168.1.50 (controlador en red local).")
    led_brillo = models.PositiveSmallIntegerField(
        "brillo", default=51, validators=[MaxValueValidator(BRILLO_MAXIMO)],
        help_text="Máximo 51 de 255 (20 %): salvaguarda de conservación de los documentos.",
    )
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
    """El tramo completo de estantería, con el número que usa el equipo en la signatura (decisión 8.2).

    Desde la matriz del equipo del 2026-11-23, la pared de la sala es el ES1. Los códigos viejos
    de la matriz la nombran «Estante 2»: ese número queda en `numero_matriz` para leerlos.
    """

    class Sentido(models.TextChoices):
        IZQ_DER = "izq_der", "El cuerpo 1 está a la izquierda"
        DER_IZQ = "der_izq", "El cuerpo 1 está a la derecha"

    deposito = models.ForeignKey(Deposito, on_delete=models.PROTECT, related_name="estantes")
    numero = models.PositiveSmallIntegerField(help_text="Número del estante en la signatura (ES).")
    cara = models.CharField(
        max_length=2, blank=True, default="",
        help_text="Solo para estantes de doble cara. En el depósito actual no se usa.",
    )
    nombre = models.CharField(max_length=80, blank=True)
    orden_mapa = models.PositiveSmallIntegerField(default=0)
    numero_matriz = models.PositiveSmallIntegerField(
        "número en los códigos viejos de la matriz", null=True, blank=True,
        help_text="Cómo lo nombra el texto «DEPÓSITO 3, ESTANTE 2…» de la matriz. Es el mismo estante.",
    )
    cuerpo_inicial_matriz = models.PositiveSmallIntegerField(
        "cuerpo donde empieza la matriz", default=1,
        help_text="La matriz cuenta los entrepaños seguidos a partir de este cuerpo (1 a 5 = primer cuerpo, 6 a 10 = "
                  "el siguiente).",
    )
    sentido = models.CharField(
        "posición del cuerpo 1", max_length=8, choices=Sentido.choices, default=Sentido.IZQ_DER,
        help_text="Para dibujar la vista de sala como se ve en el depósito. No cambia las signaturas.",
    )

    class Meta:
        ordering = ["deposito__codigo", "orden_mapa", "numero", "cara"]
        unique_together = [("deposito", "numero", "cara")]

    def __str__(self):
        return self.nombre or (f"Estante {self.numero}" + (f", cara {self.cara}" if self.cara else ""))

    @property
    def signatura(self) -> str:
        return f"ES{self.numero}{self.cara}"


class Cuerpo(models.Model):
    """Cada módulo vertical del estante, numerado de izquierda a derecha (decisión 8.2).

    Guarda la geometría (entrepaños de arriba hacia abajo, posiciones por
    entrepaño) y el mapa de la tira LED: LED inicial, LED por caja y separación
    entre entrepaños (requisitos v2, 4.3).
    """

    class OrdenLed(models.TextChoices):
        IZQ_DER = "izq_der", "Izquierda → derecha"
        DER_IZQ = "der_izq", "Derecha → izquierda"

    estante = models.ForeignKey(Estante, on_delete=models.PROTECT, related_name="cuerpos")
    numero = models.PositiveSmallIntegerField(help_text="Número del cuerpo, de izquierda a derecha.")
    entrepanos = models.PositiveSmallIntegerField(default=5, validators=[MinValueValidator(1), MaxValueValidator(20)])
    cajas_por_entrepano = models.PositiveSmallIntegerField(default=4, validators=[MinValueValidator(1), MaxValueValidator(30)])
    entrepano_1_arriba = models.BooleanField(default=True, help_text="El entrepaño 1 es el superior.")

    # Mapa LED: tira direccionable (WS2812B/SK6812) en el borde de cada entrepaño.
    led_canal = models.PositiveSmallIntegerField(default=0, help_text="Salida del controlador (0 si hay una sola tira).")
    led_inicio = models.PositiveIntegerField(default=0, help_text="Índice del primer LED de este cuerpo en la tira.")
    leds_por_caja = models.PositiveSmallIntegerField(
        default=LEDS_POR_CAJA_DEFECTO, validators=[MinValueValidator(1), MaxValueValidator(60)])
    leds_entre_entrepanos = models.PositiveSmallIntegerField(default=2, help_text="LED sin uso entre un entrepaño y el siguiente.")
    orden_led = models.CharField(max_length=8, choices=OrdenLed.choices, default=OrdenLed.IZQ_DER)
    serpentina = models.BooleanField(default=False, help_text="La tira va y vuelve (zigzag) entre entrepaños.")
    orden_mapa = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["estante__deposito__codigo", "estante__orden_mapa", "estante__numero", "orden_mapa", "numero"]
        unique_together = [("estante", "numero")]

    def __str__(self):
        return self.signatura

    @property
    def signatura(self) -> str:
        return f"{self.estante.signatura}-CU{self.numero}"

    @property
    def leds_por_entrepano(self) -> int:
        return self.cajas_por_entrepano * self.leds_por_caja + self.leds_entre_entrepanos

    @property
    def total_leds(self) -> int:
        return self.entrepanos * self.leds_por_entrepano

    def indices_led(self, entrepano: int, posicion: int) -> list[int]:
        """Índices de LED (absolutos en la tira) para una posición del cuerpo."""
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
    class EstadoUbicacion(models.TextChoices):
        MATRIZ = "matriz", "Según la matriz, por verificar"
        VERIFICADA = "verificada", "Verificada en sitio"
        SIN_UBICAR = "sin_ubicar", "Sin ubicar"

    cuerpo = models.ForeignKey(Cuerpo, on_delete=models.PROTECT, related_name="cajas")
    entrepano = models.PositiveSmallIntegerField(help_text="Repisa del cuerpo, de arriba hacia abajo.")
    posicion = models.PositiveSmallIntegerField(
        help_text="Posición de izquierda a derecha en el entrepaño. Sirve para la vista de sala; no va en la signatura.")
    numero = models.PositiveIntegerField(help_text="Número de caja rotulado.")
    subseccion = models.ForeignKey(
        "UnidadDescripcion", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="cajas_de_subseccion", limit_choices_to={"nivel": "subseccion"},
        help_text="La numeración de cajas se repite entre subsecciones (Misceláneo, Judicial, Tesorería).",
    )
    fondo = models.ForeignKey(
        "UnidadDescripcion", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="cajas", limit_choices_to={"nivel": "fondo"},
    )
    rotulo = models.CharField(max_length=160, blank=True)
    led_inicio_manual = models.PositiveIntegerField(
        null=True, blank=True, help_text="Excepción: solo si la caja no sigue el patrón del cuerpo.")
    ubicacion_matriz = models.JSONField(
        "ubicación según la matriz", default=dict, blank=True,
        help_text="Ubicación original de la matriz (texto y valores leídos), para verificarla en sitio.",
    )
    ubicacion_estado = models.CharField(
        "estado de la ubicación", max_length=12, choices=EstadoUbicacion.choices, default=EstadoUbicacion.MATRIZ,
        help_text="Una caja verificada en sitio no se mueve al volver a importar la matriz.",
    )
    verificada_el = models.DateField("verificada el", null=True, blank=True)
    verificada_por = models.CharField("verificada por", max_length=150, blank=True)
    notas = models.TextField(blank=True)

    class Meta:
        ordering = ["cuerpo", "entrepano", "posicion"]
        unique_together = [("cuerpo", "entrepano", "posicion"), ("subseccion", "numero")]

    def __str__(self):
        return f"Caja {self.numero}" + (f" ({self.sigla})" if self.sigla else "")

    def clean(self):
        c = self.cuerpo if self.cuerpo_id else None
        if c and not (1 <= self.entrepano <= c.entrepanos):
            raise ValidationError({"entrepano": f"El cuerpo tiene {c.entrepanos} entrepaños."})
        if c and not (1 <= self.posicion <= c.cajas_por_entrepano):
            raise ValidationError({"posicion": f"El entrepaño admite {c.cajas_por_entrepano} cajas."})

    def indices_led(self) -> list[int]:
        if self.led_inicio_manual is not None:
            return list(range(self.led_inicio_manual, self.led_inicio_manual + self.cuerpo.leds_por_caja))
        return self.cuerpo.indices_led(self.entrepano, self.posicion)

    @property
    def estante(self) -> Estante:
        return self.cuerpo.estante

    @property
    def sigla(self) -> str:
        return self.subseccion.sigla if self.subseccion_id and self.subseccion else ""

    @property
    def signatura(self) -> str:
        """Signatura topográfica corta: ESTANTE-CUERPO-ENTREPAÑO (P11, P30)."""
        return f"{self.cuerpo.signatura}-EN{self.entrepano}"

    @property
    def ubicacion_texto(self) -> str:
        sub = f" ({self.subseccion.titulo})" if self.subseccion_id and self.subseccion else ""
        return (f"Depósito {self.estante.deposito.codigo}, {self.signatura}, posición {self.posicion}, "
                f"caja {self.numero}{sub}")

    @property
    def ubicacion_corta(self) -> str:
        return f"{self.signatura} · caja {self.numero}" + (f" {self.sigla}" if self.sigla else "")


# ---------------------------------------------------------------------------
# Descripción archivística ISAD(G)
# ---------------------------------------------------------------------------
class Nivel(models.TextChoices):
    FONDO = "fondo", "Fondo"
    SECCION = "seccion", "Sección"
    SUBSECCION = "subseccion", "Subsección"
    SERIE = "serie", "Serie"
    SUBSERIE = "subserie", "Subserie"
    EXPEDIENTE = "expediente", "Unidad documental compuesta"
    UNIDAD = "unidad", "Unidad documental simple"


ORDEN_NIVELES = [n.value for n in Nivel]
COLUMNAS_BUSQUEDA = ("n_titulo", "n_alcance", "n_personas", "n_lugares", "n_temas", "n_productor", "n_notas", "n_codigo")
CARAS_FOLIO = [("R", "Recto"), ("V", "Vuelto")]
NIVELES_AGRUPADORES = {Nivel.FONDO, Nivel.SECCION, Nivel.SUBSECCION, Nivel.SERIE, Nivel.SUBSERIE}


class OrigenSensible(models.TextChoices):
    NINGUNO = "", "—"
    ARCHIVISTA = "archivista", "Marcada por el archivista"
    TCA = "tca", "Subserie clasificada en la TCA"
    EXCEPCION = "excepcion", "Excepción del archivista a la TCA"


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
        help_text="Opcional. El equipo decidió no codificar secciones ni series (P06 a P08).",
    )
    sigla = models.CharField(
        max_length=20, blank=True,
        help_text="Sigla que entra en el código de referencia: el fondo (ALCALDIA) y la subsección (MIS, JUD, TES).",
    )
    provisional = models.BooleanField(
        default=False, help_text="Sección o subsección provisional hasta la historia institucional (P02, P06).")

    # 3.1 Área de identificación
    codigo_referencia = models.CharField("código de referencia (3.1.1)", max_length=120, blank=True, db_index=True)
    codigo_anterior = models.CharField(
        "código anterior", max_length=255, blank=True,
        help_text="Código o ubicación tal como venía en la matriz, o el código previo a un cambio de caja o legajo.",
    )
    consecutivo = models.PositiveIntegerField(
        "consecutivo en el legajo", null=True, blank=True,
        help_text="Se asigna una vez (por folio inicial y fila de la matriz) y no se recalcula (decisión 8.1).",
    )
    titulo = models.CharField("título (3.1.2)", max_length=500)
    tipo_documental = models.CharField(
        "unidad documental (tipo)", max_length=120, blank=True,
        help_text="Tercera columna del BANTER del equipo (INS.03), p. ej. «BOLETAS DE CAPTURA». La propone el sistema.",
    )
    fecha_texto = models.CharField("fecha(s) tal como aparece (3.1.3)", max_length=120, blank=True)
    fecha_inicial_iso = models.CharField(
        "fecha inicial (AAAA-MM-DD)", max_length=10, blank=True,
        help_text="Fecha completa o parcial con la parte conocida: AAAA, AAAA-MM o AAAA-MM-DD (P16).",
    )
    fecha_final_iso = models.CharField("fecha final (AAAA-MM-DD)", max_length=10, blank=True)
    fecha_deducida = models.BooleanField(
        "fecha deducida por el archivista", default=False,
        help_text="Se muestra entre corchetes, por ejemplo [1916], y requiere nota del archivero (P17).",
    )
    fecha_final_copiada = models.BooleanField(
        "fecha final copiada de la inicial", default=False,
        help_text="La unidad no traía fecha final y se puso la misma fecha inicial (P19).",
    )
    fecha_inicial = models.DateField("fecha inicial", null=True, blank=True)
    fecha_final = models.DateField(null=True, blank=True)
    anio_inicial = models.PositiveSmallIntegerField("año inicial", null=True, blank=True, db_index=True)
    anio_final = models.PositiveSmallIntegerField("año final", null=True, blank=True, db_index=True)
    volumen_soporte = models.CharField("volumen y soporte (3.1.5)", max_length=255, blank=True)
    soporte = models.CharField(max_length=40, blank=True, default="Papel")
    folios = models.PositiveIntegerField(null=True, blank=True)
    folios_rango = models.CharField("rango de folios", max_length=60, blank=True)
    folio_inicial = models.PositiveIntegerField(null=True, blank=True)
    folio_inicial_cara = models.CharField(max_length=1, blank=True, choices=CARAS_FOLIO, default="")
    folio_final = models.PositiveIntegerField(null=True, blank=True)
    folio_final_cara = models.CharField(max_length=1, blank=True, choices=CARAS_FOLIO, default="")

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
    tipo_escritura = models.CharField(
        "tipo de escritura", max_length=60, blank=True,
        help_text="Manuscrita, mecanografiada, impresa... (lista editable en Listas controladas).",
    )
    caracteristicas_fisicas = models.TextField("características físicas y requisitos técnicos (3.4.4)", blank=True)
    instrumentos_descripcion = models.TextField("instrumentos de descripción (3.4.5)", blank=True)

    # 3.5 Área de documentación asociada
    originales = models.TextField("existencia y localización de originales (3.5.1)", blank=True)
    copias = models.TextField("existencia y localización de copias (3.5.2)", blank=True)
    unidades_relacionadas = models.TextField("unidades de descripción relacionadas (3.5.3)", blank=True)
    publicaciones = models.TextField("nota de publicaciones (3.5.4)", blank=True)

    # 3.6 Área de notas
    notas = models.TextField(
        "notas y observaciones (3.6.1)", blank=True,
        help_text="Incluye las condiciones físicas observadas (P24).",
    )

    # 3.7 Área de control de la descripción
    nota_archivero = models.TextField("nota del archivero (3.7.1)", blank=True)
    reglas_normas = models.CharField(
        "reglas o normas (3.7.2)", max_length=255, blank=True,
        default="ISAD(G) 2.ª ed.; NTC 4095; Acuerdo AGN 001 de 2024",
    )
    fechas_descripcion = models.CharField("fecha(s) de la descripción (3.7.3)", max_length=120, blank=True)
    descrito_por = models.CharField(
        "descrito por", max_length=150, blank=True,
        help_text="Lo llena el sistema con el usuario que creó la descripción (pregunta 8.5).",
    )
    descrito_en = models.DateField("descrito el", null=True, blank=True)
    actualizado_por = models.CharField("última edición por", max_length=150, blank=True)

    # Puntos de acceso
    lugares = models.TextField(
        "lugares", blank=True,
        help_text="Una ruta por línea, de lo general a lo particular, separada por «/». "
                  "Ej.: El Carmen de Viboral/ La Chapa/ Santo Domingo (P27).",
    )
    nombres = models.TextField(
        "personas", blank=True,
        help_text="Una persona por línea: Apellidos, Nombres (Cargo/rol). El rol se escribe tal como aparece (P26).",
    )
    temas = models.TextField(
        "temas y tipos documentales", blank=True,
        help_text="El tema y el tipo documental van juntos; pueden ir en líneas separadas (P28).",
    )

    # Acceso (TCA) y estado
    nivel_acceso = models.CharField("nivel de acceso", max_length=12, choices=NivelAcceso.choices, default=NivelAcceso.PUBLICO)
    fundamento_acceso = models.CharField("fundamento de la restricción", max_length=255, blank=True, help_text="Norma que sustenta la restricción.")
    datos_sensibles = models.BooleanField(
        "contiene datos sensibles", default=False,
        help_text="La pone el archivista, o la TCA del equipo en las subseries clasificadas. El catálogo público la "
                  "describe sin nombres de personas y la consulta completa es en sala (P29; INS.05).",
    )
    motivo_sensible = models.CharField("motivo de los datos sensibles", max_length=255, blank=True)
    origen_sensible = models.CharField(
        "origen de la marca", max_length=12, choices=OrigenSensible.choices, blank=True, default="",
        help_text="Quién puso o quitó la marca: el archivista o la TCA. Una excepción del archivista no la cambia la TCA.",
    )
    estado = models.CharField("estado", max_length=14, choices=Estado.choices, default=Estado.DISPONIBLE)
    conservacion = models.CharField("estado de conservación", max_length=10, choices=Conservacion.choices, blank=True, default="")
    disposicion_final = models.CharField("disposición final", max_length=2, choices=Disposicion.choices, blank=True, default="CT")

    # Ubicación física
    caja = models.ForeignKey(Caja, verbose_name="caja", null=True, blank=True, on_delete=models.SET_NULL, related_name="unidades")
    legajo = models.CharField("legajo", max_length=40, blank=True)
    carpeta = models.CharField(
        "carpeta", max_length=40, blank=True,
        help_text="Carpeta dentro de la caja, tal como la registra la matriz del equipo (columna CARPETA).",
    )

    # Control técnico
    clasificacion_propuesta = models.BooleanField(
        default=False, help_text="La ubicación en el cuadro de clasificación fue propuesta automáticamente y debe validarse."
    )
    alertas_calidad = models.JSONField(default=list, blank=True)
    origen = models.CharField(max_length=160, blank=True, help_text="Archivo y fila de importación.")
    valores_originales = models.JSONField(
        default=dict, blank=True, editable=False,
        help_text="Valor de cada dato antes de normalizarlo (nada se corrige en silencio).",
    )
    texto_busqueda = models.TextField(editable=False, blank=True)
    texto_publico = models.TextField(
        editable=False, blank=True,
        help_text="Texto de búsqueda para la consulta pública: sin nombres ni contenido si hay datos sensibles.",
    )
    # Columnas normalizadas (minúsculas, sin tildes) para la búsqueda avanzada por campo (B-02).
    n_titulo = models.TextField(editable=False, blank=True, default="")
    n_alcance = models.TextField(editable=False, blank=True, default="")
    n_personas = models.TextField(editable=False, blank=True, default="")
    n_lugares = models.TextField(editable=False, blank=True, default="")
    n_temas = models.TextField(editable=False, blank=True, default="")
    n_productor = models.TextField(editable=False, blank=True, default="")
    n_notas = models.TextField(editable=False, blank=True, default="")
    n_codigo = models.TextField(editable=False, blank=True, default="")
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

    def obtener_subseccion(self) -> "UnidadDescripcion | None":
        """La subsección a la que pertenece (o ella misma)."""
        if self.nivel == Nivel.SUBSECCION:
            return self
        return next((a for a in reversed(self.ancestros()) if a.nivel == Nivel.SUBSECCION), None)

    @property
    def es_unidad(self) -> bool:
        return self.nivel in (Nivel.UNIDAD, Nivel.EXPEDIENTE)

    @property
    def fechas(self) -> str:
        """Fechas en AAAA-MM-DD (P16); entre corchetes si las dedujo el archivista (P17)."""
        ini = self.fecha_inicial_iso or (self.fecha_inicial.isoformat() if self.fecha_inicial else "")
        fin = self.fecha_final_iso or (self.fecha_final.isoformat() if self.fecha_final else "")
        if not ini and self.anio_inicial:
            ini, fin = str(self.anio_inicial), str(self.anio_final or "")
        if not ini:
            return self.fecha_texto or "s. f."
        if not fin or fin == ini:
            texto = ini
        else:
            texto = f"{ini} a {fin}" if "-" in ini or "-" in fin else f"{ini}–{fin}"
        return f"[{texto}]" if self.fecha_deducida else texto

    @property
    def folios_texto(self) -> str:
        """Folios con recto y vuelto (P20), p. ej. «f. 38R a 45V»."""
        if self.folio_inicial is None:
            return f"f. {self.folios_rango}" if self.folios_rango else ""
        ini = f"{self.folio_inicial}{self.folio_inicial_cara or 'R'}"
        if self.folio_final is None or (self.folio_final, self.folio_final_cara or "R") == (
                self.folio_inicial, self.folio_inicial_cara or "R"):
            return f"f. {ini}"
        return f"f. {ini} a {self.folio_final}{self.folio_final_cara or 'R'}"

    @property
    def signatura(self) -> str:
        return self.caja.signatura if self.caja_id and self.caja else ""

    CAMPOS_OCULTOS_SI_SENSIBLE = ("nombres", "alcance_contenido", "notas", "nota_archivero")

    def construir_texto_busqueda(self, publico: bool = False) -> str:
        partes = [
            self.codigo_referencia, self.codigo_anterior, self.codigo_ccd, self.titulo, self.fecha_texto,
            self.fecha_inicial_iso, str(self.anio_inicial or ""), self.productor, self.alcance_contenido,
            self.lugares, self.nombres, self.temas, self.notas, self.legajo,
        ]
        if publico and self.datos_sensibles:
            ocultos = {getattr(self, c) for c in self.CAMPOS_OCULTOS_SI_SENSIBLE}
            partes = [p for p in partes if p not in ocultos]
        return normalizar(" ".join(p for p in partes if p))

    @property
    def soporte_volumen(self) -> str:
        """Línea de soporte y volumen (F-04): «1 unidad documental simple en papel, 12 folios (f. 38R a 45V)»."""
        soporte = (self.soporte or "papel").lower()
        if not self.es_unidad:
            return self.volumen_soporte
        partes = [f"1 {self.get_nivel_display().lower()} en {soporte}"]
        if self.folios:
            folios = f"{self.folios} folio{'s' if self.folios != 1 else ''}"
            if self.folios_texto:
                folios += f" ({self.folios_texto})"
            partes.append(folios)
        return ", ".join(partes)

    def save(self, *args, **kwargs):
        from .services.reglas_datos import columnas_busqueda

        self.texto_busqueda = self.construir_texto_busqueda()
        self.texto_publico = self.construir_texto_busqueda(publico=True)
        for campo, valor in columnas_busqueda(self).items():
            setattr(self, campo, valor)
        campos = kwargs.get("update_fields")
        if campos is not None:
            kwargs["update_fields"] = list(set(campos) | {"texto_busqueda", "texto_publico"} | set(COLUMNAS_BUSQUEDA))
        if self.nivel == Nivel.FONDO:
            self.fondo_id = None
        elif self.padre_id:
            padre = self.padre
            self.fondo_id = padre.pk if padre.nivel == Nivel.FONDO else padre.fondo_id
        if self.fecha_inicial and not self.anio_inicial:
            self.anio_inicial = self.fecha_inicial.year
        if self.fecha_final and not self.anio_final:
            self.anio_final = self.fecha_final.year
        if self.fecha_inicial_iso[:4].isdigit() and not self.anio_inicial:
            self.anio_inicial = int(self.fecha_inicial_iso[:4])
        if self.fecha_final_iso[:4].isdigit() and not self.anio_final:
            self.anio_final = int(self.fecha_final_iso[:4])
        if self.anio_inicial and not self.anio_final:
            self.anio_final = self.anio_inicial
        super().save(*args, **kwargs)
        if campos is None or {"nombres", "lugares", "temas"} & set(campos):
            self.reconstruir_puntos_acceso()

    def reconstruir_puntos_acceso(self):
        """Índices de personas, lugares y temas (P26 a P28) a partir del texto de la unidad."""
        from .services import reglas_datos

        PuntoAcceso.objects.filter(unidad=self).delete()
        nuevos = [PuntoAcceso(unidad=self, orden=i, **p) for i, p in enumerate(reglas_datos.puntos_de_acceso(self))]
        if nuevos:
            PuntoAcceso.objects.bulk_create(nuevos)


class PuntoAcceso(models.Model):
    """Una entrada de los índices de personas, lugares y temas de una unidad.

    Se reconstruye cada vez que cambia el texto de la unidad. La persona se
    indexa por nombre sin importar el rol (P26); el lugar guarda la ruta
    completa «general/ particular» para el árbol geográfico (P27).
    """

    class Tipo(models.TextChoices):
        PERSONA = "persona", "Persona"
        LUGAR = "lugar", "Lugar"
        TEMA = "tema", "Tema"

    unidad = models.ForeignKey(UnidadDescripcion, on_delete=models.CASCADE, related_name="puntos")
    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    texto = models.CharField("línea tal como quedó en la unidad", max_length=500)
    nombre = models.CharField(max_length=500, help_text="Nombre de la persona, ruta del lugar o tema.")
    rol = models.CharField(max_length=160, blank=True, help_text="Rol o cargo tal como lo escribió el descriptor.")
    clave = models.CharField(max_length=500, db_index=True, help_text="Nombre normalizado (sin tildes ni mayúsculas).")
    orden = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["tipo", "clave", "unidad_id"]
        indexes = [models.Index(fields=["tipo", "clave"])]
        verbose_name = "punto de acceso"
        verbose_name_plural = "puntos de acceso"

    def __str__(self):
        return f"{self.get_tipo_display()}: {self.nombre}"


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

    @property
    def tipo_visor(self) -> str:
        """Cómo se muestra (F-08): «imagen» en miniatura y visor, «pdf» en el visor del navegador, «otro» se descarga."""
        extension = (self.archivo.name or "").rsplit(".", 1)[-1].lower()
        if extension in ("jpg", "jpeg", "png", "webp", "gif"):
            return "imagen"
        return "pdf" if extension == "pdf" else "otro"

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
        SOPORTE = "soporte", "Soporte (lista controlada)"
        ESCRITURA = "escritura", "Tipo de escritura (lista controlada)"

    TIPOS_BANTER = (Tipo.SERIE, Tipo.TIPOLOGIA, Tipo.PRODUCTOR)
    TIPOS_LISTA = (Tipo.SOPORTE, Tipo.ESCRITURA)

    tipo = models.CharField(max_length=12, choices=Tipo.choices)
    termino = models.CharField(max_length=200)
    definicion = models.TextField(blank=True)
    variantes = models.TextField(blank=True, help_text="Formas encontradas en los datos (una por línea).")
    fuente = models.CharField(max_length=200, blank=True)
    normalizado = models.CharField(max_length=200, editable=False, db_index=True)
    validado = models.BooleanField(
        default=True, help_text="Lo que propone el sistema queda en borrador hasta que una persona lo valida.")
    activo = models.BooleanField(default=True, help_text="Los valores de las listas no se borran: se desactivan.")
    orden = models.PositiveSmallIntegerField(default=0)
    padre = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="hijos",
        help_text="Serie › subserie › unidad documental, como en el BANTER del equipo (INS.03).",
    )
    acceso = models.CharField(
        "acceso según la TCA", max_length=12, choices=NivelAcceso.choices, blank=True, default="",
        help_text="Clasificación de la Tabla de Control de Acceso del equipo (INS.05).",
    )
    instrumento = models.ForeignKey(
        "Instrumento", null=True, blank=True, on_delete=models.SET_NULL, related_name="terminos",
        help_text="Instructivo del que viene el término.",
    )

    class Meta:
        ordering = ["tipo", "orden", "termino"]
        unique_together = [("tipo", "normalizado")]
        verbose_name = "término"

    def save(self, *args, **kwargs):
        self.normalizado = Termino.clave_ruta(*self.partes)[:200]
        super().save(*args, **kwargs)

    @staticmethod
    def clave_ruta(*partes) -> str:
        """Clave normalizada de una ruta: «ACTAS › ACTAS DE POSESIÓN» → «actas / actas de posesion»."""
        return " / ".join(normalizar(p) for p in partes if p)

    @property
    def partes(self) -> list[str]:
        """[serie, subserie, unidad]: identifica el término aunque el nombre se repita en otra serie."""
        partes, nodo, vistos = [self.termino], self.padre, set()
        while nodo is not None and nodo.pk not in vistos:
            vistos.add(nodo.pk)
            partes.insert(0, nodo.termino)
            nodo = nodo.padre
        return partes

    @property
    def ruta(self) -> str:
        """«SERIE › SUBSERIE › UNIDAD»."""
        return " › ".join(self.partes)

    def __str__(self):
        return self.termino


codigo_instrumento = RegexValidator(
    r"^[A-Z0-9][A-Z0-9._-]{0,29}$",
    "Use letras sin tilde, números, punto o guion, sin espacios (p. ej. INS.06). El código nombra la carpeta del "
    "instrumento.")
EXTENSIONES_INSTRUMENTO = ["docx", "pdf", "xlsx", "doc", "xls", "odt", "ods", "xml", "xhtml"]


def ruta_documento_instrumento(version, nombre: str) -> str:
    """Una carpeta por instrumento con todas sus versiones: instrumentos/INS.06/INS.06_v1.pdf (en instancia/media)."""
    import os

    codigo = version.instrumento.codigo
    extension = os.path.splitext(nombre)[1].lower()
    numero = "".join(c if c.isalnum() or c in ".-" else "-" for c in str(version.numero)).strip("-.") or "1"
    return f"instrumentos/{codigo}/{codigo}_v{numero}{extension}"


class Instrumento(models.Model):
    """Instrumento archivístico o documento del equipo (INS.03 BANTER, INS.05 TCA, CCD, PGD…), con sus versiones."""

    class Tipo(models.TextChoices):
        INSTRUCTIVO = "instructivo", "Instructivo"
        CCD = "ccd", "Cuadro de clasificación documental"
        TCA = "tca", "Tabla de control de acceso"
        BANTER = "banter", "Banco terminológico"
        INVENTARIO = "inventario", "Inventario documental (FUID)"
        TRD = "trd", "Tabla de retención documental (TRD)"
        TVD = "tvd", "Tabla de valoración documental (TVD)"
        PINAR = "pinar", "Plan Institucional de Archivos (PINAR)"
        TRD_TVD = "trd_tvd", "Tabla de retención o de valoración documental"
        PLAN = "plan", "Plan (PINAR, PGD, SIC)"
        POLITICA = "politica", "Política"
        GUIA = "guia", "Guía o manual"
        FORMATO = "formato", "Formato"
        ACTA = "acta", "Acta"
        OTRO = "otro", "Otro"

    class Modulo(models.TextChoices):
        NINGUNO = "", "Ninguno"
        BANTER = "banter", "BANTER"
        TCA = "tca", "Tabla de control de acceso"
        CCD = "ccd", "Cuadro de clasificación"
        FUID = "fuid", "Inventario (FUID)"
        TRD = "trd", "Tabla de retención documental (TRD)"
        TVD = "tvd", "Tabla de valoración documental (TVD)"
        PINAR = "pinar", "Plan Institucional de Archivos (PINAR)"
        VALORACION = "valoracion", "Valoración documental"
        HISTORIA = "historia", "Historia institucional"
        DIAGNOSTICO = "diagnostico", "Diagnóstico inicial del archivo"
        SIC = "sic", "Sistema Integrado de Conservación (SIC)"
        ROTULOS = "rotulos", "Rótulos de caja"
        RESPALDOS = "respaldos", "Respaldos"

    class Estado(models.TextChoices):
        BORRADOR = "borrador", "Borrador"
        REVISION = "revision", "En revisión"
        VIGENTE = "vigente", "Vigente"
        DEROGADO = "derogado", "Derogado"

    codigo = models.CharField("código", max_length=30, unique=True, validators=[codigo_instrumento],
                              help_text="Ej.: INS.06. No cambia después: nombra la carpeta de sus documentos.")
    nombre = models.CharField(max_length=200)
    tipo = models.CharField(max_length=12, choices=Tipo.choices, default=Tipo.INSTRUCTIVO)
    objetivo = models.TextField(blank=True)
    normativa = models.TextField(
        "normas de referencia", blank=True,
        help_text="Normas que lo sustentan, p. ej. Ley 1712 de 2014, art. 18 y 19; Acuerdo AGN 001 de 2024.")
    modulo = models.CharField(
        "módulo relacionado", max_length=12, choices=Modulo.choices, blank=True, default="",
        help_text="Con BANTER o TCA, una versión nueva del documento puede actualizar el sistema.")
    nodos = models.ManyToManyField(
        "UnidadDescripcion", blank=True, related_name="instrumentos",
        limit_choices_to={"nivel__in": ["fondo", "seccion", "subseccion", "serie", "subserie"]},
        verbose_name="se aplica a", help_text="Fondo, sección, subsección o serie a los que se aplica.")
    responsable = models.CharField(max_length=150, blank=True)
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.BORRADOR)
    fecha_aprobacion = models.DateField("fecha de aprobación", null=True, blank=True)
    proxima_revision = models.DateField("próxima revisión", null=True, blank=True)
    publico = models.BooleanField(
        "visible en la consulta pública", default=False,
        help_text="La consulta pública puede ver y descargar la versión vigente.")
    activo = models.BooleanField(default=True, help_text="Los instrumentos no se borran: se archivan.")
    creado = models.DateTimeField(auto_now_add=True)
    modificado = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["codigo"]
        verbose_name = "instrumento archivístico"
        verbose_name_plural = "instrumentos archivísticos"

    def __str__(self):
        return f"{self.codigo} · {self.nombre}"

    @property
    def vigente(self):
        return self.versiones.filter(vigente=True, anulada=False).order_by("-cargado_el", "-pk").first()

    @property
    def carpeta(self) -> str:
        """Carpeta de los documentos dentro de instancia/media."""
        return f"instrumentos/{self.codigo}"

    @property
    def revision_vencida(self) -> bool:
        from django.utils import timezone

        return bool(self.proxima_revision and self.proxima_revision < timezone.localdate()
                    and self.estado != self.Estado.DEROGADO)


class VersionInstrumento(models.Model):
    instrumento = models.ForeignKey(Instrumento, on_delete=models.PROTECT, related_name="versiones")
    numero = models.CharField("versión", max_length=20)
    archivo = models.FileField(
        upload_to=ruta_documento_instrumento, max_length=255,
        validators=[FileExtensionValidator(EXTENSIONES_INSTRUMENTO)])
    nombre_original = models.CharField(max_length=255, blank=True)
    sha256 = models.CharField(max_length=64, blank=True)
    fecha_copia = models.DateField("fecha de copia", null=True, blank=True)
    fecha_documento = models.DateField("fecha del documento", null=True, blank=True)
    cambios = models.TextField("cambios frente a la versión anterior", blank=True)
    cargado_por = models.CharField(max_length=150, blank=True)
    cargado_el = models.DateTimeField(auto_now_add=True)
    vigente = models.BooleanField(default=True)
    anulada = models.BooleanField(
        default=False, help_text="Versión cargada por error: queda en el historial con su motivo, pero no se usa.")
    motivo_anulacion = models.CharField("motivo de la anulación", max_length=255, blank=True)
    anulada_por = models.CharField(max_length=150, blank=True)
    anulada_el = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["instrumento", "-cargado_el"]
        unique_together = [("instrumento", "numero")]
        verbose_name = "versión del instrumento"

    def __str__(self):
        return f"{self.instrumento.codigo} v{self.numero}"

    @property
    def tamano(self) -> int | None:
        try:
            return self.archivo.size if self.archivo else None
        except (OSError, ValueError):
            return None

    @property
    def extension(self) -> str:
        import os

        return os.path.splitext(self.archivo.name or "")[1].lstrip(".").upper()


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


class ArchivoVersion(models.Model):
    """Original adicional de la misma versión, con metadatos propios."""
    version = models.ForeignKey(VersionInstrumento, on_delete=models.PROTECT, related_name="originales")
    archivo = models.FileField(max_length=255, validators=[FileExtensionValidator(EXTENSIONES_INSTRUMENTO)])
    nombre_original = models.CharField(max_length=255)
    sha256 = models.CharField(max_length=64)
    fecha_copia = models.DateField("Fecha de copia")
    cargado_por = models.CharField(max_length=150)
    cargado_el = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("version", "sha256")]


class MedicionAmbiental(models.Model):
    fecha = models.DateField(default=timezone.localdate)
    hora = models.TimeField()
    ubicacion = models.CharField("Ubicación", max_length=180)
    temperatura = models.DecimalField("Temperatura (°C)", max_digits=5, decimal_places=2)
    humedad = models.DecimalField("Humedad relativa (%)", max_digits=5, decimal_places=2,
                                  validators=[MinValueValidator(0), MaxValueValidator(100)])
    hallazgos = models.TextField(blank=True)
    observaciones = models.TextField(blank=True)
    acciones = models.TextField("Acciones realizadas", blank=True)
    responsable = models.CharField(max_length=150)
    registrado_por = models.CharField(max_length=150)
    creado = models.DateTimeField(auto_now_add=True)
    anterior = models.OneToOneField("self", null=True, blank=True, related_name="correccion", on_delete=models.PROTECT)
    motivo = models.CharField("Motivo de la corrección", max_length=250, blank=True)

    class Meta:
        ordering = ["-fecha", "-hora", "-pk"]


class EquivalenciaIndice(models.Model):
    tipo = models.CharField(max_length=10, choices=[("tema", "Tema"), ("persona", "Entidad")])
    variante = models.CharField(max_length=500)
    clave = models.CharField(max_length=500, editable=False)
    autorizada = models.CharField("Forma autorizada", max_length=500)
    destino = models.CharField(max_length=500, editable=False, db_index=True)

    class Meta:
        unique_together = [("tipo", "clave")]
        ordering = ["tipo", "destino", "clave"]

    def save(self, *args, **kwargs):
        self.clave = normalizar(self.variante)
        self.destino = normalizar(self.autorizada)
        super().save(*args, **kwargs)
