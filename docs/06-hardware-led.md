# Navegación lumínica

## Sin comprar nada: la vista de sala

El sistema señala la caja en pantalla, sin ningún aparato. La vista de sala dibuja la pared del depósito como se ve en la fotografía de la sala: cinco estantes de ángulo ranurado negro, cada uno con 5 entrepaños y 4 cajas por entrepaño; cajas kraft «para archivo inactivo» con su recuadro impreso; baldosa ajedrezada y, encima, los paquetes de papel, el cuadro antiguo de la iglesia, cajas de archivo y las vasijas de barro. Las cajas registradas llevan su número; las posiciones donde aún no hay una caja registrada se dibujan como cajas sin número, en un tono más apagado, porque en la sala también hay cajas allí.

Al buscar:

1. La sala se oscurece y una linterna sale de la entrada (abajo, al centro).
2. La linterna recorre la pared hasta la caja más pertinente.
3. La caja sobresale, late con el color de su estado y aparece un globo: «Aquí está · Caja 18 · entrepaño 5 · posición 2».
4. Debajo se arma la ruta paso a paso: Depósito 3 › Estante 2, cara A › Entrepaño 5 › Caja 18.
5. Las demás cajas con resultados quedan encendidas en ámbar; las de acceso restringido titilan en rojo.

**Ver el recorrido** repite la animación. Desde la ficha de una caja o de un documento, **Ver en la estantería** abre la vista de sala y hace el recorrido hasta esa caja. Si el equipo tiene activada la opción de reducir el movimiento, la vista muestra directamente el resultado final, sin animación.

Esta es la configuración predeterminada (*Luces de la estantería → Controlador: Animación en pantalla*). Las secciones siguientes solo hacen falta si más adelante se decide instalar luces en el estante físico; en ese caso la pantalla y el estante se encienden juntos.

### El plano de la sala

La geometría sale del plano `datos/plano_deposito.json`, tomado de la fotografía: depósito 3, estantes 1 a 5 numerados de izquierda a derecha, 5 entrepaños × 4 cajas, entrepaño 1 arriba. El sistema lo aplica solo al cargar una matriz.

La matriz del Fondo Alcaldía ubica cajas hasta el entrepaño 8 del estante 2, que en la foto tiene 5. Esas cajas siguen en el estante siguiente, en orden de lectura:

| Caja | Según la matriz | En el plano de la sala |
|---|---|---|
| 1 a 20 | Estante 2, entrepaños 1 a 5 | Igual |
| 21, 23, 24 | Estante 2, entrepaño 6 | Estante 3, entrepaño 1 |
| 26, 28 | Estante 2, entrepaño 7 | Estante 3, entrepaño 2 |
| 29 | Estante 2, entrepaño 8 | Estante 3, entrepaño 3, posición 1 |

Cada caja reubicada guarda en sus notas la ubicación original de la matriz y la importación lo informa como hallazgo, para verificarlo en sitio. Si la sala real es distinta, se corrige el plano y se ejecuta `python manage.py aplicar_plano` (se puede repetir sin efectos dobles), o se ajusta cada estante en *Estantería → Editar*.

## Con luces en el estante (opcional)

La estantería se ilumina con tiras de LED direccionables: cada LED tiene un número y se le puede asignar un color. El sistema calcula qué LED corresponden a cada caja y le envía órdenes a un pequeño controlador conectado por USB. El controlador no necesita internet ni red compleja.

## Cómo calcula el sistema el LED de cada caja

Cada estante se configura en *Estantería → Editar* con:

- **Entrepaños** y **cajas por entrepaño** (cada estante de la sala tiene 5 × 4, según el plano).
- **Primer LED** del estante en la tira (`led_inicio`). El plano los encadena: una sola tira recorre la pared y cada estante empieza donde terminó el anterior (0, 60, 120, 180 y 240).
- **LED por caja**.
- **LED entre entrepaños** (los que quedan en la bajada de un entrepaño al siguiente).
- **Sentido** (izquierda → derecha o al revés) y si la tira va en **zigzag** (serpentina).

Índice del primer LED de una caja = primer LED del estante + (entrepaño − 1) × LED por entrepaño + (posición − 1) × LED por caja.

Si una caja no sigue el patrón, se le puede fijar un primer LED manual. El *Recorrido de prueba* en *Luces de la estantería* enciende las cajas en orden para comprobar el cableado.

## Dos formas de montar la tira

1. **Segmentos cortos por caja (recomendada).** Un segmento de 3 LED bajo el frente de cada caja, unidos con cable de tres hilos. Coincide con la configuración por defecto (3 LED por caja). Es la opción más económica y la más fácil de leer.
2. **Tira continua por entrepaño.** Un perfil de aluminio con difusor a lo largo del borde del entrepaño. Configure *LED por caja* = ancho del frente de la caja × densidad de la tira (por ejemplo, 25 cm × 0,6 LED/cm ≈ 15 LED con una tira de 60 LED por metro).

## Lista de materiales (referencia para la pared de la foto: 100 posiciones, 300 LED)

| Cantidad | Elemento | Nota |
|---|---|---|
| 1 | Microcontrolador ESP32 DevKit **o** Raspberry Pi Pico | Por USB al servidor o a la Raspberry Pi. El ESP32 permite además HTTP en la red local |
| 5 m | Tira WS2812B o SK6812, 5 V, 60 LED/m (300 LED) | Cortar en segmentos de 3 LED, uno por caja |
| 1 | Fuente de 5 V, 4 A (hasta ~150 LED) o 10 A (hasta ~300 LED) | Con brillo moderado y pocas cajas encendidas a la vez, el consumo real es bajo |
| 1 | Adaptador de nivel lógico 74AHCT125 | El ESP32 y la Pico trabajan a 3,3 V y la tira espera 5 V en datos |
| 1 | Resistencia de 330 Ω | En serie con la línea de datos |
| 1 | Condensador electrolítico de 1000 µF, 10 V | En la entrada de alimentación de la tira |
| — | Cable de 3 hilos (calibre 22 para datos, 18 para alimentación), conectores JST-SM de 3 pines | |
| — | Clips adhesivos o perfil de aluminio | No adherir nada a las cajas ni a los documentos |

Para toda la sala (unas 100 posiciones visibles en la fotografía) se necesitan del orden de 300 LED: inyecte alimentación cada 100 LED aproximadamente.

## Conexión

```
 Servidor o Raspberry Pi ── USB ── Microcontrolador
                                      │ GPIO (datos) ── 74AHCT125 ── 330 Ω ──► DIN de la tira
                                      │ GND ─────────────────────────────────► GND de la tira y de la fuente
 Fuente 5 V ── + ──► +5V de la tira (y cada ~100 LED)       1000 µF entre +5V y GND en la entrada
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
| `BRI <0-255>` | Brillo global |
| `SET <inicio> <cantidad> <R> <G> <B>` | Enciende un tramo |
| `BLK <inicio> <cantidad> <R> <G> <B> <ms>` | Tramo intermitente (acceso restringido) |
| `SHOW` | Aplica los cambios |
| `DEMO` | Recorrido de prueba |

## Configuración en el sistema

En *Luces de la estantería*:

- **Controlador:** *Animación en pantalla* (sin hardware, predeterminado), *Controlador USB (serial)* con el puerto (`COM3` en Windows, `/dev/ttyACM0` en Raspberry Pi) o *Controlador en red local (HTTP)* con la dirección del ESP32.
- **Brillo**, **apagado automático** (90 s por defecto) y **máximo de cajas** a encender a la vez.
- **Colores** de cada estado.

El puerto USB aparece en Windows en *Administrador de dispositivos → Puertos (COM y LPT)*.

## Conservación de los documentos

Los LED no emiten radiación ultravioleta significativa, se encienden solo durante la búsqueda y se apagan solos. Las cajas permanecen cerradas. Aun así, mantenga el brillo moderado, no pegue tiras ni cables a las cajas y deje el cableado fuera del alcance del público.
