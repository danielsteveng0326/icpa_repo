"""IA local: modelo de lenguaje pequeño (SLM) como intérprete de intención.

Regla de diseño: «la IA interpreta, la base de datos responde».
El modelo solo convierte la pregunta en palabras clave y filtros (JSON con
esquema fijo). La respuesta y la ubicación salen siempre de la base de datos,
así que el modelo no puede inventar una caja ni un documento.

Motores soportados (todos locales, sin internet):
  * openai: llama.cpp `llama-server` u otro servidor local compatible con la API
            de OpenAI (LM Studio, llamafile...). URL típica http://127.0.0.1:8080
  * ollama: Ollama en el mismo equipo o en una estación de la red local.
            URL típica http://127.0.0.1:11434
Si el modelo no responde a tiempo, se usa el intérprete por reglas.
"""
from __future__ import annotations

import json
import logging
import re
import time
import urllib.error
import urllib.request

from .intencion import Intencion, interpretar

log = logging.getLogger("acervo.ia")

ESQUEMA = {
    "type": "object",
    "properties": {
        "palabras_clave": {"type": "array", "items": {"type": "string"}, "maxItems": 6},
        "anio_desde": {"type": ["integer", "null"]},
        "anio_hasta": {"type": ["integer", "null"]},
        "fondo": {"type": ["string", "null"], "enum": ["alcaldia", "juzgado", "tesoreria", None]},
        "accion": {"type": "string", "enum": ["ubicar", "contar", "listar"]},
        "respuesta_corta": {"type": "string", "maxLength": 80},
    },
    "required": ["palabras_clave", "anio_desde", "anio_hasta", "fondo", "accion", "respuesta_corta"],
}

SISTEMA = (
    "Eres el intérprete de búsquedas del Archivo Histórico de El Carmen de Viboral (Antioquia, Colombia). "
    "El acervo tiene expedientes de 1828 a 1970 del Fondo Alcaldía, con las subsecciones Misceláneo, Judicial "
    "y Tesorería: querellas de "
    "policía, sumarios, juicios ejecutivos, decretos, actas, comunicaciones, contratos, exhortos. "
    "Convierte la pregunta del usuario en JSON con: palabras_clave (máximo 6, sustantivos en singular, "
    "sin tildes ni palabras vacías; incluye nombres propios y lugares tal cual), anio_desde y anio_hasta "
    "(enteros o null), fondo (alcaldia, juzgado, tesoreria o null), accion (ubicar, contar o listar) y "
    "respuesta_corta (máximo 8 palabras, en español). No inventes datos: solo interpreta la pregunta. "
    "Responde únicamente el JSON."
)

EJEMPLO_USUARIO = "¿Dónde están las querellas por invasión de tierras en Vallejuelo de los años 1910 a 1915?"
EJEMPLO_RESPUESTA = json.dumps(
    {
        "palabras_clave": ["querella", "invasion", "tierra", "vallejuelo"],
        "anio_desde": 1910,
        "anio_hasta": 1915,
        "fondo": None,
        "accion": "ubicar",
        "respuesta_corta": "Querellas por tierras en Vallejuelo, 1910-1915",
    },
    ensure_ascii=False,
)


def _post(url: str, cuerpo: dict, tiempo: float) -> dict:
    datos = json.dumps(cuerpo).encode("utf-8")
    req = urllib.request.Request(url, data=datos, headers={"Content-Type": "application/json"})
    # Solo red local: se ignoran proxies del sistema.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=tiempo) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get(url: str, tiempo: float) -> dict:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(url, timeout=tiempo) as resp:
        return json.loads(resp.read().decode("utf-8") or "{}")


def _extraer_json(texto: str) -> dict:
    texto = texto.strip()
    try:
        return json.loads(texto)
    except ValueError:
        m = re.search(r"\{.*\}", texto, re.S)
        if not m:
            raise
        return json.loads(m.group(0))


def _mensajes(pregunta: str) -> list[dict]:
    return [
        {"role": "system", "content": SISTEMA},
        {"role": "user", "content": EJEMPLO_USUARIO},
        {"role": "assistant", "content": EJEMPLO_RESPUESTA},
        {"role": "user", "content": pregunta},
    ]


def consultar_modelo(config, pregunta: str) -> dict:
    base = (config.ia_url or "").rstrip("/")
    tiempo = float(config.ia_tiempo_max)
    if config.ia_motor == "ollama":
        cuerpo = {
            "model": config.ia_modelo,
            "messages": _mensajes(pregunta),
            "format": ESQUEMA,
            "stream": False,
            "options": {"temperature": 0, "num_predict": 160},
        }
        r = _post(f"{base}/api/chat", cuerpo, tiempo)
        return _extraer_json(r["message"]["content"])
    cuerpo = {
        "messages": _mensajes(pregunta),
        "temperature": 0,
        "max_tokens": 160,
        "response_format": {"type": "json_object", "schema": ESQUEMA},
    }
    if config.ia_modelo:
        cuerpo["model"] = config.ia_modelo
    r = _post(f"{base}/v1/chat/completions", cuerpo, tiempo)
    return _extraer_json(r["choices"][0]["message"]["content"])


def _entero(v):
    try:
        v = int(v)
    except (TypeError, ValueError):
        return None
    return v if 1400 <= v <= 2100 else None


def interpretar_pregunta(pregunta: str, config) -> tuple[Intencion, dict]:
    """Intención final + metadatos (motor usado, latencia, error si hubo)."""
    base = interpretar(pregunta)
    meta = {"motor": "reglas", "ms": 0, "error": ""}
    if config.ia_motor == "reglas" or not pregunta.strip():
        return base, meta
    t0 = time.perf_counter()
    try:
        r = consultar_modelo(config, pregunta)
        claves = [str(x).strip() for x in (r.get("palabras_clave") or []) if str(x).strip()][:6]
        it = Intencion(
            palabras_clave=claves or base.palabras_clave,
            anio_desde=_entero(r.get("anio_desde")) or base.anio_desde,
            anio_hasta=_entero(r.get("anio_hasta")) or base.anio_hasta,
            fondo=(r.get("fondo") or base.fondo),
            accion=r.get("accion") if r.get("accion") in ("ubicar", "contar", "listar") else base.accion,
            motor=config.ia_motor,
            respuesta_modelo=str(r.get("respuesta_corta") or "")[:80],
        )
        meta.update(motor=config.ia_motor, ms=int((time.perf_counter() - t0) * 1000))
        return it, meta
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        meta.update(ms=int((time.perf_counter() - t0) * 1000), error=f"{type(exc).__name__}: {exc}"[:200])
        log.warning("IA local no disponible, se usa el intérprete por reglas: %s", meta["error"])
        return base, meta


def estado_motor(config) -> dict:
    """Comprueba si el motor configurado responde (para el panel de IA)."""
    if config.ia_motor == "reglas":
        return {"ok": True, "detalle": "Intérprete por reglas activo (no requiere modelo)."}
    base = (config.ia_url or "").rstrip("/")
    try:
        if config.ia_motor == "ollama":
            r = _get(f"{base}/api/tags", 4)
            modelos = [m.get("name") for m in r.get("models", [])]
            ok = not config.ia_modelo or any(m and m.startswith(config.ia_modelo) for m in modelos)
            return {"ok": ok, "detalle": "Modelos instalados: " + (", ".join(modelos) or "ninguno")}
        r = _get(f"{base}/v1/models", 4)
        modelos = [m.get("id") for m in r.get("data", [])]
        return {"ok": True, "detalle": "Servidor activo. Modelos: " + (", ".join(m for m in modelos if m) or "—")}
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        return {"ok": False, "detalle": f"Sin respuesta en {base}: {exc}"}
