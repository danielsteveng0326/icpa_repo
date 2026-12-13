# Navegación lumínica

## Sin comprar nada: la vista de sala

El sistema señala la caja en pantalla, sin ningún aparato. La vista de sala dibuja la pared del depósito como se ve en la fotografía de la sala: el **ES1** (los códigos viejos de la matriz lo llaman «Estante 2»), un tramo de cinco **cuerpos** de ángulo ranurado negro, cada uno con 5 entrepaños y 4 cajas por entrepaño; cajas kraft «para archivo inactivo» con su recuadro impreso; baldosa ajedrezada y, encima, los paquetes de papel, el cuadro antiguo de la iglesia, cajas de archivo y las vasijas de barro. Cada módulo de la pantalla es un cuerpo y lleva su placa («ES1 · CU1»). Las cajas registradas llevan su número; las posiciones donde aún no hay una caja registrada se dibujan como cajas sin número, en un tono más apagado, porque en la sala también hay cajas allí.

Al buscar:

1. La sala se oscurece y una linterna sale de la entrada (abajo, al centro).
2. La linterna recorre la pared hasta la caja más pertinente.
3. La caja sobresale, late con el color de su estado y aparece un globo: «Aquí está · ES1-CU1-EN5 · caja 18 MIS · posición 2».
4. Debajo se arma la ruta paso a paso: Depósito 3 › ES1-CU1-EN5 › Caja 18 (MIS).
5. Las demás cajas con resultados quedan encendidas en ámbar; las de acceso restringido titilan en rojo.

**Ver el recorrido** repite la animación. Desde la ficha de una caja o de un documento, **Ver en la estantería** abre la vista de sala y hace el recorrido hasta esa caja. Si el equipo tiene activada la opción de reducir el movimiento, la vista muestra directamente el resultado final, sin animación.

Esta es la configuración predeterminada (*Luces de la estantería → Controlador: Animación en pantalla*). Las secciones siguientes solo hacen falta cuando se instale la tira en el estante físico. La pantalla y la tira usan el mismo estado: lo que se ve en pantalla es lo que se enciende.

### El plano de la sala (decisión 8.2)

- **Estante:** el tramo completo de estantería, con el número que usa el equipo en la signatura. La pared de la foto es el **ES1** (matriz del equipo del 2026-11-23); los códigos viejos de la matriz la llaman «Estante 2».
- **Cuerpo:** cada módulo vertical del tramo. La pared tiene 5. Si en la sala el cuerpo 1 está a la derecha, se indica en la verificación en sitio y la vista de sala se dibuja así; la tira LED empieza siempre en el cuerpo 1.
- **Entrepaño:** cada repisa del cuerpo, numerada de arriba hacia abajo, de 1 a 5.
- **Posición:** el lugar de la caja dentro del entrepaño, de 1 a 4, de izquierda a derecha. Sirve para la vista de sala y para las luces; no va en la signatura.

La signatura corta es **ES-CU-EN**, por ejemplo `ES1-CU1-EN1` (P11, P30). La estantería vive en el sistema: el número de cada estante, el lado del cuerpo 1 y el lugar de cada caja se ajustan en *Estantería → Verificación en sitio*, y la geometría y las luces de cada cuerpo en *Luces de la estantería*. `datos/plano_deposito.json` solo crea la estantería inicial en una instalación vacía.

La matriz del equipo trae la columna UBICACIÓN (`ES1-CU1-EN1`), y el sistema la toma de ahí. Las filas que todavía tienen el texto viejo («Estante 2, entrepaños 1 a 8») se leen así: un cuerpo tiene 5 entrepaños, de modo que la cuenta siguió del primer cuerpo al segundo:

| Caja | Según la matriz | Signatura |
|---|---|---|
| 1 a 20 | Estante 2, entrepaños 1 a 5 | ES1-CU1-EN1 a ES1-CU1-EN5, cuatro por entrepaño |
| 21, 23, 24 | Estante 2, entrepaño 6 | ES1-CU2-EN1 (posiciones 1, 3 y 4) |
| 26, 28 | Estante 2, entrepaño 7 | ES1-CU2-EN2 (posiciones 2 y 4) |
| 29 | Estante 2, entrepaño 8 | ES1-CU2-EN3, posición 1 |

Las cajas 2, 22, 25 y 27 de Misceláneo no tienen unidades descritas en la matriz del 2026-11-23: la antigua caja 2 aparece ahora dentro de la caja 1. La vista de sala las dibuja como cajas sin registro. El Juzgado está en ES1-CU3-EN2: la caja 1 trae su UBICACIÓN y las cajas 2 y 4 quedan junto a ella hasta la verificación en sitio. Los cuerpos 3 a 5 quedan para Judicial, Tesorería y lo que falta describir.

Cada caja guarda su ubicación original de la matriz. La **verificación en sitio** se hace desde el sistema, en *Estantería → Verificación en sitio* (unos 15 minutos para los cuerpos 1 a 3):

- en cada lugar se elige la caja que se encontró;
- se marcan los cuerpos revisados;
- se guarda.

Las cajas movidas o confirmadas quedan verificadas, y la matriz ya no las mueve al reimportar. El sistema recalcula las signaturas y los LED, y deja el antes y el después en la bitácora. El paso a paso está en el manual del descriptor (MAN-02, sección «Verificar la estantería en sitio»).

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

En *Luces de la estantería* (modo desarrollador; ver el manual MAN-04):

- **Controlador:** *Animación en pantalla* (sin hardware, predeterminado), *Controlador USB (serial)* con el puerto (`COM3` en Windows, `/dev/ttyACM0` en Raspberry Pi) o *Controlador en red local (HTTP)* con la dirección del ESP32.
- **Brillo** (máximo 51 de 255, el 20 %), **apagado automático** (90 s por defecto) y **máximo de cajas** a encender a la vez.
- **Colores** de cada estado.

El puerto USB aparece en Windows en *Administrador de dispositivos → Puertos (COM y LPT)*.

## Conservación de los documentos

Los LED no emiten radiación ultravioleta significativa, se encienden solo durante la búsqueda y se apagan solos. Las cajas permanecen cerradas. Además de las salvaguardas de arriba (brillo máximo del 20 %, luz cálida, apagado automático y tira en el borde mirando al pasillo), no pegue tiras ni cables a las cajas y deje el cableado fuera del alcance del público.
