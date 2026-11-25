from django import template
from django.utils.html import escape
from django.utils.safestring import mark_safe

from ..services.normalizar import normalizar

register = template.Library()


@register.filter
def resaltar(texto, terminos):
    """Resalta los términos de búsqueda (insensible a tildes) sin romper el HTML."""
    if not texto:
        return ""
    texto = str(texto)
    if not terminos:
        return escape(texto)
    norm = normalizar(texto)
    # normalizar() puede cambiar la longitud (signos), así que se trabaja palabra a palabra
    salida = []
    for palabra in texto.split(" "):
        np = normalizar(palabra)
        if np and any(t in np for t in terminos):
            salida.append(f"<mark>{escape(palabra)}</mark>")
        else:
            salida.append(escape(palabra))
    del norm
    return mark_safe(" ".join(salida))


@register.filter
def porcentaje(valor, total):
    try:
        return round(100 * float(valor) / float(total), 1) if total else 0
    except (TypeError, ValueError):
        return 0


@register.filter
def maximo(pares):
    try:
        return max(v for _, v in pares) or 1
    except ValueError:
        return 1


@register.filter
def obtener(dic, clave):
    try:
        return dic.get(clave)
    except AttributeError:
        return None


@register.filter
def es_area(campo):
    from django import forms

    return isinstance(getattr(campo.field, "widget", None), forms.Textarea)


@register.simple_tag
def etiqueta_alerta(tipo):
    nombres = {
        "fecha_ilegible": "Fecha ilegible", "fecha_fuera_de_rango": "Fecha fuera de rango",
        "fecha_formato": "Formato de fecha", "fecha_vacia": "Sin fecha", "folios": "Folios",
        "ubicacion_inferida": "Ubicación inferida", "ubicacion_vacia": "Sin ubicación", "legajo": "Legajo",
        "titulo_incompleto": "Título incompleto", "productor": "Productor", "duplicado": "Posible duplicado",
    }
    return nombres.get(tipo, tipo.replace("_", " ").capitalize())
