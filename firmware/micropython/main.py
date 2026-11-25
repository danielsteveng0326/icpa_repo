"""SGD Acervo — controlador de luces para Raspberry Pi Pico (MicroPython).

Copie este archivo como main.py en la Pico (con Thonny). La Pico aparece como
puerto serie USB (COMx en Windows, /dev/ttyACM0 en Raspberry Pi) y entiende el
mismo protocolo que el firmware de Arduino: PING, CLR, BRI, SET, BLK, SHOW, DEMO.
"""
import select
import sys
import time

import machine
import neopixel

PIN_DATOS = 2      # GP2
NUM_LEDS = 1350  # 5 cuerpos x 270 LED (13 por caja, 54 por entrepaño); ajuste a su tira
brillo = 51  # máximo 20 % (51 de 255): salvaguarda de conservación

tira = neopixel.NeoPixel(machine.Pin(PIN_DATOS), NUM_LEDS)
estado = [(0, 0, 0)] * NUM_LEDS
parpadeos = []  # [ini, cant, color, ms, encendido, ultimo]


def escalar(c):
    return tuple(v * brillo // 255 for v in c)


def pintar(ini, cant, color):
    for i in range(ini, min(ini + cant, NUM_LEDS)):
        estado[i] = color


def mostrar():
    for i, c in enumerate(estado):
        tira[i] = escalar(c)
    tira.write()


def ejecutar(linea):
    global brillo, parpadeos
    p = linea.strip().split()
    if not p:
        return ""
    c, a = p[0].upper(), [int(x) for x in p[1:] if x.lstrip("-").isdigit()]
    if c == "PING":
        return "PONG SGD-LED %d" % NUM_LEDS
    if c == "CLR":
        for i in range(NUM_LEDS):
            estado[i] = (0, 0, 0)
        parpadeos = []
        return "OK"
    if c == "SHOW":
        mostrar()
        return "OK"
    if c == "BRI" and len(a) >= 1:
        brillo = max(0, min(51, a[0]))  # tope del 20 % (conservación)
        return "OK"
    if c == "SET" and len(a) >= 5:
        pintar(a[0], a[1], (a[2], a[3], a[4]))
        return "OK"
    if c == "BLK" and len(a) >= 6:
        parpadeos.append([a[0], a[1], (a[2], a[3], a[4]), max(100, a[5]), True, time.ticks_ms()])
        pintar(a[0], a[1], (a[2], a[3], a[4]))
        return "OK"
    if c == "DEMO":
        for i in range(NUM_LEDS):
            ejecutar("CLR")
            pintar(i, 3, (24, 201, 100))
            mostrar()
            time.sleep_ms(15)
        ejecutar("CLR")
        mostrar()
        return "OK"
    return "ERR orden desconocida"


def atender_parpadeos():
    ahora = time.ticks_ms()
    cambio = False
    for p in parpadeos:
        if time.ticks_diff(ahora, p[5]) >= p[3]:
            p[4] = not p[4]
            p[5] = ahora
            pintar(p[0], p[1], p[2] if p[4] else (0, 0, 0))
            cambio = True
    if cambio:
        mostrar()


sondeo = select.poll()
sondeo.register(sys.stdin, select.POLLIN)
buffer = ""
mostrar()
print("SGD-LED listo")
while True:
    if sondeo.poll(20):
        ch = sys.stdin.read(1)
        if ch == "\n":
            r = ejecutar(buffer)
            if r:
                print(r)
            buffer = ""
        elif ch != "\r" and len(buffer) < 80:
            buffer += ch
    atender_parpadeos()
