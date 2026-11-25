"""Navegación lumínica: traduce resultados de búsqueda en luces sobre la estantería.

Hardware de referencia: tira direccionable WS2812B/SK6812 (5 V) en el borde de los entrepaños,
controlada por un microcontrolador (ESP32, Arduino o Raspberry Pi Pico) que recibe
órdenes de texto por USB (serial) o por la red local (HTTP). Así el mismo software
funciona en el servidor HP ProLiant con Windows y en una Raspberry Pi.

Protocolo (una orden por línea, ver firmware/):
    PING                      -> PONG SGD-LED <n_leds>
    CLR                       apaga todo
    BRI <0-255>               brillo global
    SET <ini> <cant> <R> <G> <B>
    BLK <ini> <cant> <R> <G> <B> <ms>   parpadeo
    SHOW                      aplica los cambios

La animación en pantalla (vista de sala) siempre refleja el último estado, haya
o no hardware: con el controlador «Animación en pantalla» no se necesita comprar
nada, y si después se instalan las luces, la pantalla y el estante se encienden juntos.
"""
from __future__ import annotations

import logging
import threading
import time
import urllib.parse
import urllib.request

log = logging.getLogger("acervo.led")

_cerrojo = threading.RLock()
_temporizador: threading.Timer | None = None
_estado = {"activo": False, "cajas": {}, "desde": 0.0, "hasta": 0.0, "mensaje": "", "error": ""}
_serial = {"puerto": None, "obj": None}


def brillo(config) -> int:
    """Brillo que se envía a la tira: nunca más del 20 % (salvaguarda de conservación, requisitos v2, 4.3)."""
    from ..models import BRILLO_MAXIMO

    return max(0, min(int(config.led_brillo), BRILLO_MAXIMO))


def _hex_a_rgb(color: str) -> tuple[int, int, int]:
    c = color.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


# ---------------------------------------------------------------------------
# Drivers
# ---------------------------------------------------------------------------
class DriverBase:
    nombre = "desactivado"

    def enviar(self, ordenes: list[str]) -> str:
        return ""

    def probar(self) -> str:
        return "Sin hardware: driver desactivado."


class DriverSimulador(DriverBase):
    nombre = "simulador"

    def probar(self) -> str:
        return "Animación en pantalla activa: la caja se señala en la vista de sala, sin hardware."


class DriverSerial(DriverBase):
    nombre = "serial"

    def __init__(self, puerto: str, baudios: int = 115200):
        self.puerto = puerto
        self.baudios = baudios

    def _abrir(self):
        import serial  # pyserial (incluido en vendor/)

        with _cerrojo:
            if _serial["obj"] is not None and _serial["puerto"] == self.puerto and _serial["obj"].is_open:
                return _serial["obj"]
            if _serial["obj"] is not None:
                try:
                    _serial["obj"].close()
                except Exception:  # noqa: BLE001
                    pass
            obj = serial.serial_for_url(self.puerto, self.baudios, timeout=1.5, write_timeout=2)
            if not self.puerto.startswith("loop://"):
                time.sleep(1.8)  # muchas placas se reinician al abrir el puerto
            obj.reset_input_buffer()
            _serial.update(puerto=self.puerto, obj=obj)
            return obj

    def enviar(self, ordenes: list[str]) -> str:
        with _cerrojo:
            try:
                s = self._abrir()
                for o in ordenes:
                    s.write((o + "\n").encode("ascii"))
                s.flush()
                return s.readline().decode("ascii", "ignore").strip()
            except Exception:
                _serial.update(puerto=None, obj=None)
                raise

    def probar(self) -> str:
        return self.enviar(["PING"]) or "El controlador no respondió al PING."


class DriverHttp(DriverBase):
    nombre = "http"

    def __init__(self, url: str):
        self.url = url.rstrip("/")

    def enviar(self, ordenes: list[str]) -> str:
        datos = urllib.parse.urlencode({"c": "\n".join(ordenes)}).encode("ascii")
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(urllib.request.Request(f"{self.url}/cmd", data=datos), timeout=3) as r:
            return r.read().decode("ascii", "ignore").strip()

    def probar(self) -> str:
        return self.enviar(["PING"])


def obtener_driver(config) -> DriverBase:
    if config.led_driver == "serial" and config.led_puerto:
        return DriverSerial(config.led_puerto)
    if config.led_driver == "http" and config.led_url:
        return DriverHttp(config.led_url)
    if config.led_driver == "simulador":
        return DriverSimulador()
    return DriverBase()


# ---------------------------------------------------------------------------
# API de alto nivel
# ---------------------------------------------------------------------------
def color_para(estados: set[str], es_principal: bool, colores: dict) -> tuple[str, str]:
    """(clave de color, hex) según el estado documental de la caja."""
    if "restringido" in estados:
        return "restringido", colores["restringido"]
    if "en_consulta" in estados:
        return "en_consulta", colores["en_consulta"]
    if "intervencion" in estados:
        return "intervencion", colores["intervencion"]
    clave = "ubicacion" if es_principal else "varias"
    return clave, colores[clave]


def estado_actual() -> dict:
    with _cerrojo:
        if _estado["activo"] and _estado["hasta"] and time.time() > _estado["hasta"]:
            _estado.update(activo=False, cajas={})
        return {
            "activo": _estado["activo"],
            "cajas": dict(_estado["cajas"]),
            "restante": max(0, int(_estado["hasta"] - time.time())) if _estado["activo"] else 0,
            "desde": round(_estado["desde"], 3) if _estado["activo"] else 0,
            "mensaje": _estado["mensaje"],
            "error": _estado["error"],
        }


def _programar_apagado(config, segundos: int):
    global _temporizador
    if _temporizador is not None:
        _temporizador.cancel()
    _temporizador = threading.Timer(segundos, apagar, kwargs={"config": config, "motivo": "tiempo cumplido"})
    _temporizador.daemon = True
    _temporizador.start()


def _mapa(config, grupos: list[dict]) -> dict:
    """Cajas a señalar, con su color y su lugar en el orden de relevancia."""
    colores = config.colores_led()
    mapa = {}
    for i, g in enumerate(grupos[: config.led_max_cajas]):
        caja = g["caja"]
        clave, hexa = color_para(g.get("estados", set()), i == 0, colores)
        # «orden» conserva la relevancia: en JavaScript las claves numéricas de un
        # objeto se reordenan, así que la animación en pantalla no puede fiarse de ellas.
        mapa[str(caja.pk)] = {"color": hexa, "clave": clave, "leds": caja.indices_led(), "numero": caja.numero, "orden": i}
    return mapa


def vista_previa(config, grupos: list[dict], mensaje: str = "") -> dict:
    """Señala las cajas solo en la pantalla de quien consulta.

    Para la consulta pública cuando no se le permite encender la estantería: no
    toca el hardware ni el estado compartido, así una búsqueda del público no
    cambia lo que muestran las demás pantallas.
    """
    return {"activo": True, "cajas": _mapa(config, grupos), "restante": 0, "desde": round(time.time(), 3),
            "mensaje": mensaje, "error": "", "local": True}


def iluminar(config, grupos: list[dict], mensaje: str = "", parpadeo: bool = False) -> dict:
    """Enciende las cajas indicadas.

    grupos: [{"caja": Caja, "estados": set[str]}...] en orden de relevancia; la
    primera se pinta como «ubicación» y las demás como «varias coincidencias».
    """
    mapa = _mapa(config, grupos)
    ordenes = [f"BRI {brillo(config)}", "CLR"]
    for info in mapa.values():
        indices = info["leds"]
        if indices:
            r, gr, b = _hex_a_rgb(info["color"])
            orden = "BLK" if (parpadeo or info["clave"] in ("restringido",)) else "SET"
            extra = " 600" if orden == "BLK" else ""
            ordenes.append(f"{orden} {indices[0]} {len(indices)} {r} {gr} {b}{extra}")
    ordenes.append("SHOW")

    error = ""
    try:
        obtener_driver(config).enviar(ordenes)
    except Exception as exc:  # noqa: BLE001 — el hardware nunca debe tumbar la consulta
        error = f"No se pudo hablar con el controlador LED: {exc}"
        log.warning(error)

    with _cerrojo:
        ahora = time.time()
        _estado.update(
            activo=True, cajas=mapa, desde=ahora, hasta=ahora + config.led_segundos, mensaje=mensaje, error=error
        )
    _programar_apagado(config, config.led_segundos)
    return estado_actual() | {"ordenes": ordenes}


def apagar(config=None, motivo: str = "manual") -> dict:
    error = ""
    if config is not None:
        try:
            obtener_driver(config).enviar(["CLR", "SHOW"])
        except Exception as exc:  # noqa: BLE001
            error = str(exc)
    with _cerrojo:
        _estado.update(activo=False, cajas={}, mensaje=f"Apagado ({motivo})", error=error, hasta=0.0)
    return estado_actual()


def recorrido_prueba(config, cajas) -> dict:
    """Enciende caja por caja para verificar el cableado (modo instalación)."""
    colores = config.colores_led()
    r, g, b = _hex_a_rgb(colores["ubicacion"])
    driver = obtener_driver(config)
    errores = []
    for caja in cajas:
        idx = caja.indices_led()
        if not idx:
            continue
        try:
            driver.enviar([f"BRI {brillo(config)}", "CLR", f"SET {idx[0]} {len(idx)} {r} {g} {b}", "SHOW"])
        except Exception as exc:  # noqa: BLE001
            errores.append(str(exc))
            break
        time.sleep(0.25)
    try:
        driver.enviar(["CLR", "SHOW"])
    except Exception:  # noqa: BLE001
        pass
    return {"ok": not errores, "errores": errores}
