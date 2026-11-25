# Navegación lumínica

## Sin comprar nada: la vista de sala

El sistema señala la caja en pantalla, sin ningún aparato. La vista de sala dibuja la pared del depósito como se ve en la fotografía de la sala: el **Estante 2**, un tramo de cinco **cuerpos** de ángulo ranurado negro, cada uno con 5 entrepaños y 4 cajas por entrepaño; cajas kraft «para archivo inactivo» con su recuadro impreso; baldosa ajedrezada y, encima, los paquetes de papel, el cuadro antiguo de la iglesia, cajas de archivo y las vasijas de barro. Cada módulo de la pantalla es un cuerpo y lleva su placa («ES2 · CU1»). Las cajas registradas llevan su número; las posiciones donde aún no hay una caja registrada se dibujan como cajas sin número, en un tono más apagado, porque en la sala también hay cajas allí.

Al buscar:

1. La sala se oscurece y una linterna sale de la entrada (abajo, al centro).
2. La linterna recorre la pared hasta la caja más pertinente.
3. La caja sobresale, late con el color de su estado y aparece un globo: «Aquí está · ES2-CU1-EN5 · caja 18 MIS · posición 2».
4. Debajo se arma la ruta paso a paso: Depósito 3 › ES2-CU1-EN5 › Caja 18 (MIS).
5. Las demás cajas con resultados quedan encendidas en ámbar; las de acceso restringido titilan en rojo.

**Ver el recorrido** repite la animación. Desde la ficha de una caja o de un documento, **Ver en la estantería** abre la vista de sala y hace el recorrido hasta esa caja. Si el equipo tiene activada la opción de reducir el movimiento, la vista muestra directamente el resultado final, sin animación.

Esta es la configuración predeterminada (*Luces de la estantería → Controlador: Animación en pantalla*). Las secciones siguientes solo hacen falta cuando se instale la tira en el estante físico. La pantalla y la tira usan el mismo estado: lo que se ve en pantalla es lo que se enciende.

### El plano de la sala (decisión 8.2)

- **Estante:** el tramo completo de estantería, con el número que usa el depósito. La pared de la foto es el Estante 2 de la matriz.
- **Cuerpo:** cada módulo vertical del tramo, numerado de izquierda a derecha. La pared tiene 5.
- **Entrepaño:** cada repisa del cuerpo, numerada de arriba hacia abajo, de 1 a 5.
- **Posición:** el lugar de la caja dentro del entrepaño, de 1 a 4, de izquierda a derecha. Sirve para la vista de sala y para las luces; no va en la signatura.

La signatura corta es **ES-CU-EN**, por ejemplo `ES2-CU1-EN1` (P11, P30). La geometría sale de `datos/plano_deposito.json` y se aplica sola al cargar una matriz o con `python manage.py aplicar_plano`.

La matriz del Fondo Alcaldía ubica el fondo en «Estante 2, entrepaños 1 a 8». Un cuerpo tiene 5 entrepaños, así que la cuenta siguió del primer cuerpo al segundo:

| Caja | Según la matriz | Signatura |
|---|---|---|
| 1 a 20 | Estante 2, entrepaños 1 a 5 | ES2-CU1-EN1 a ES2-CU1-EN5, cuatro por entrepaño |
| 21, 23, 24 | Estante 2, entrepaño 6 | ES2-CU2-EN1 (posiciones 1, 3 y 4) |
| 26, 28 | Estante 2, entrepaño 7 | ES2-CU2-EN2 (posiciones 2 y 4) |
| 29 | Estante 2, entrepaño 8 | ES2-CU2-EN3, posición 1 |

Las cajas 22, 25 y 27 no tienen unidades descritas; la vista de sala las dibuja como cajas sin registro. Los cuerpos 3 a 5 quedan para Judicial, Tesorería y lo que falta describir.

Cada caja guarda su ubicación original de la matriz. **Verificación en sitio (15 minutos):** imprima *Estantería → Hoja de verificación en sitio*, cuente las cajas de los cuerpos 1 y 2 y confirme que el cuerpo 1 es el de la izquierda. Si una caja está en otro lugar, agréguela en `excepciones` del plano:

```json
"excepciones": [
  {"subseccion": "MIS", "caja": 29, "cuerpo": 2, "entrepano": 3, "posicion": 1}
]
```

y ejecute `python manage.py aplicar_plano`. El sistema recalcula las signaturas y los LED, y deja el antes y el después en la bitácora. Se puede repetir sin efectos dobles.

## Con luces en el estante (fase futura, requisito desde el inicio)

La estantería se iluminará con una tira de LED direccionable: cada LED tiene un número y se le puede asignar un color. El sistema calcula qué LED corresponden a cada caja y le envía órdenes a un pequeño controlador conectado por USB o por la red local. Para instalarla no hay que programar: basta conectar el microcontrolador (`firmware/`) y elegir el controlador serie o red en *Luces de la estantería*.

## Cómo calcula el sistema el LED de cada caja

El mapa de LED vive en cada **cuerpo** (*Estantería → Cuerpos registrados → Editar*, o *Luces de la estantería → Ajustar*):

- **Entrepaños** y **cajas por entrepaño** (5 × 4 en la pared de la sala).
- **Primer LED** del cuerpo en la tira (`led_inicio`). El plano los encadena: una sola tira recorre los cuerpos en orden y cada uno empieza donde terminó el anterior (0, 270, 540, 810 y 1.080).
- **LED por caja: 13 por defecto.** Sale de una tira de 60 LED/m y unos 22 cm de frente por caja Norma N.º 12.
- **LED entre entrepaños: 2** (los que quedan en la bajada de un entrepaño al siguiente).
- **Sentido** (izquierda → derecha o al revés) y si la tira va en **zigzag** (serpentina).

Con esos valores quedan 54 LED por entrepaño, 270 por cuerpo y 1.350 en los cinco cuerpos: unos 22 a 23 m de tira para los 25 entrepaños de la pared.

Índice del primer LED de una caja = primer LED del cuerpo + (entrepaño − 1) × LED por entrepaño + (posición − 1) × LED por caja.

**Excepción por caja:** si una caja no sigue el patrón del cuerpo, se le fija un primer LED manual en *Editar caja*. El *Recorrido de prueba* en *Luces de la estantería* enciende las cajas en orden para comprobar el cableado.

## Salvaguardas de conservación

- **Brillo máximo del 20 %** (51 de 255). El servidor y el firmware lo limitan, aunque se configure más.
- Luz **ámbar o blanco cálido**.
- **Apagado automático** tras el tiempo configurado (90 segundos por defecto).
- Tira en el **borde del entrepaño, mirando al pasillo**, no sobre las cajas. Nada se adhiere a las cajas ni a los documentos.
- Mida la luz sobre las cajas con el **luxómetro** del proyecto antes de dejar la instalación en uso.

## Dos formas de montar la tira

1. **Tira continua por entrepaño (recomendada con 13 LED por caja).** Un perfil de aluminio con difusor a lo largo del borde del entrepaño, con la tira de 60 LED/m. Cada caja ocupa unos 13 LED.
2. **Segmentos cortos por caja.** Un segmento bajo el frente de cada caja, unidos con cable de tres hilos. Configure *LED por caja* con el número de LED de cada segmento.

## Lista de materiales (referencia para la pared de la sala: 5 cuerpos, 100 posiciones, 1.350 LED)

| Cantidad | Elemento | Nota |
|---|---|---|
| 1 | Microcontrolador ESP32 DevKit **o** Raspberry Pi Pico | Por USB al servidor o a la Raspberry Pi. El ESP32 permite además HTTP en la red local |
| 23 m | Tira WS2812B o SK6812, 5 V, 60 LED/m, blanco cálido o RGB | 54 LED por entrepaño, 25 entrepaños |
| 1 | Fuente de 5 V y 10 A | Con el brillo limitado al 20 % y hasta 8 cajas encendidas a la vez, el consumo real es de unos 2 A; la reserva cubre el consumo en reposo de 1.350 LED |
| 1 | Adaptador de nivel lógico 74AHCT125 | El ESP32 y la Pico trabajan a 3,3 V y la tira espera 5 V en datos |
| 1 | Resistencia de 330 Ω | En serie con la línea de datos |
| 1 | Condensador electrolítico de 1000 µF, 10 V | En la entrada de alimentación de la tira |
| — | Cable de 3 hilos (calibre 22 para datos, 18 para alimentación), conectores JST-SM de 3 pines | |
| — | Perfil de aluminio con difusor o clips | No adherir nada a las cajas ni a los documentos |

Inyecte alimentación al comienzo de cada cuerpo (cada 270 LED) para evitar caídas de tensión. En el firmware, `NUM_LEDS` ya viene en 1.350.

## Conexión

```
 Servidor o Raspberry Pi ── USB ── Microcontrolador
                                      │ GPIO (datos) ── 74AHCT125 ── 330 Ω ──► DIN de la tira
                                      │ GND ─────────────────────────────────► GND de la tira y de la fuente
 Fuente 5 V ── + ──► +5V de la tira (al comienzo de cada cuerpo)   1000 µF entre +5V y GND en la entrada
           └── − ──► GND común
```

Nunca alimente la tira desde el USB del microcontrolador.

## Firmware

- **Arduino / ESP32:** `firmware/arduino/sgd_led/sgd_led.ino`. Requiere la biblioteca *Adafruit NeoPixel*. Ajuste `PIN_DATOS` y `NUM_LEDS`. Para usar la red local en un ESP32, cambie `USAR_WIFI` a 1 y escriba los datos de la red en el propio equipo (no comparta el archivo con la clave).
- **Raspberry Pi Pico:** `firmware/micropython/main.py`. Cópielo como `main.py` con Thonny.

Ambos entienden el mismo protocolo de texto:

| Orden | Efecto |
|---|---|
| `PING` | Responde `PONG SGD-LED <n>` |
| `CLR` | Apaga todo |
| `BRI <0-255>` | Brillo global (el firmware lo limita a 51, el 20 %) |
| `SET <inicio> <cantidad> <R> <G> <B>` | Enciende un tramo |
| `BLK <inicio> <cantidad> <R> <G> <B> <ms>` | Tramo intermitente (acceso restringido) |
| `SHOW` | Aplica los cambios |
| `DEMO` | Recorrido de prueba |

## Configuración en el sistema

En *Luces de la estantería*:

- **Controlador:** *Animación en pantalla* (sin hardware, predeterminado), *Controlador USB (serial)* con el puerto (`COM3` en Windows, `/dev/ttyACM0` en Raspberry Pi) o *Controlador en red local (HTTP)* con la dirección del ESP32.
- **Brillo** (máximo 51 de 255, el 20 %), **apagado automático** (90 s por defecto) y **máximo de cajas** a encender a la vez.
- **Colores** de cada estado.

El puerto USB aparece en Windows en *Administrador de dispositivos → Puertos (COM y LPT)*.

## Conservación de los documentos

Los LED no emiten radiación ultravioleta significativa, se encienden solo durante la búsqueda y se apagan solos. Las cajas permanecen cerradas. Además de las salvaguardas de arriba (brillo máximo del 20 %, luz cálida, apagado automático y tira en el borde mirando al pasillo), no pegue tiras ni cables a las cajas y deje el cableado fuera del alcance del público.
