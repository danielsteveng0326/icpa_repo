"""Normalización de texto para búsqueda y vocabularios (sin dependencias)."""
import re
import unicodedata

_ESPACIOS = re.compile(r"\s+")
_NO_ALFANUM = re.compile(r"[^a-z0-9ñ ]+")

PALABRAS_VACIAS = {
    "a", "al", "ante", "con", "contra", "de", "del", "desde", "e", "el", "en", "entre", "es", "esta", "estan",
    "hay", "la", "las", "lo", "los", "me", "mi", "o", "para", "por", "que", "se", "sin", "sobre", "su", "sus",
    "u", "un", "una", "unos", "unas", "y", "ya", "acerca", "cual", "cuales", "como", "donde", "cuando",
}


_VOCALES = str.maketrans("áéíóúüàèìòùâêîôûäëïöÁÉÍÓÚÜÀÈÌÒÙÂÊÎÔÛÄËÏÖ",
                         "aeiouuaeiouaeiouaeioAEIOUUAEIOUAEIOUAEIO")


def _sin_tildes_lento(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto)
    # Conserva la ñ: se recompone después de quitar los diacríticos.
    texto = texto.replace("ñ", "ñ").replace("Ñ", "Ñ")
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def sin_tildes(texto: str) -> str:
    """Quita tildes y diéresis y conserva la ñ.

    Camino rápido con una tabla de traducción para las vocales del español; los
    textos con otros diacríticos (o ya descompuestos) pasan por la versión general.
    """
    rapido = texto.translate(_VOCALES)
    if rapido.isascii() or all(ord(c) < 128 or c in "ñÑ" for c in rapido):
        return rapido
    return _sin_tildes_lento(texto)


def normalizar(texto) -> str:
    if texto is None:
        return ""
    texto = sin_tildes(str(texto).lower())
    texto = _NO_ALFANUM.sub(" ", texto)
    return _ESPACIOS.sub(" ", texto).strip()


def raiz(palabra: str) -> str:
    """Reducción ligera de plurales: 'querellas'→'querella', 'solicitudes'→'solicitud'."""
    if len(palabra) > 5 and palabra.endswith("es") and palabra[-3] in "dlnrz":
        return palabra[:-2]
    if len(palabra) > 4 and palabra.endswith("s") and not palabra.endswith("ss"):
        return palabra[:-1]
    return palabra


def tokens(texto: str, quitar_vacias: bool = True) -> list[str]:
    salida = []
    for t in normalizar(texto).split():
        if quitar_vacias and t in PALABRAS_VACIAS:
            continue
        if len(t) < 2 and not t.isdigit():
            continue
        salida.append(raiz(t))
    return salida


def limpiar_espacios(texto) -> str:
    if texto is None:
        return ""
    return _ESPACIOS.sub(" ", str(texto)).strip(" ,.;")
