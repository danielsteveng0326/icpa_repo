from django.conf import settings

from . import permisos
from .models import Configuracion


def _mezclar(hex1: str, hex2: str, t: float) -> str:
    a = [int(hex1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(hex2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


# Página actual → sección del manual del rol (el botón «Manual» abre el manual en esa sección).
ANCLAS_MANUAL = {
    "banco": "banco", "conservacion": "conservacion", "medicion": "conservacion",
    "corregir_medicion": "conservacion", "equivalencias": "equivalencias", "revision_banter": "instrumentos",
    "inicio": "inicio", "buscar": "buscar", "buscar_avanzada": "buscar", "indices": "indices", "indice": "indices",
    "mi_lista": "mi-lista", "explorar": "cuadro", "unidad": "ficha", "estanteria": "estanteria", "caja": "estanteria",
    "verificacion": "verificacion", "unidad_nueva": "describir", "unidad_editar": "describir", "calidad": "calidad",
    "banter": "banter", "termino_nuevo": "banter", "termino_editar": "banter", "instrumentos": "instrumentos",
    "instrumento": "instrumentos", "instrumento_nuevo": "instrumentos", "instrumento_editar": "instrumentos",
    "listas": "listas", "rotulos": "rotulos", "importar": "importar", "exportar": "exportes",
    "exportar_formato": "exportes", "respaldos": "respaldos", "auditoria": "bitacora", "usuarios": "usuarios",
    "institucion": "institucion", "configuracion": "apariencia", "panel_led": "luces", "panel_ia": "ia",
    "estante_editar": "luces", "estante_nuevo": "luces", "cuerpo_editar": "luces", "cuerpo_nuevo": "luces",
    "caja_editar": "cajas", "caja_nueva": "cajas", "docs": "documentacion", "doc": "documentacion",
}


def sistema(request):
    try:
        cfg = Configuracion.actual()
    except Exception:  # noqa: BLE001 — durante migraciones la tabla puede no existir
        return {"VERSION": settings.VERSION, "NOMBRE_PRODUCTO": settings.NOMBRE_PRODUCTO}
    return {
        "cfg": cfg,
        "VERSION": settings.VERSION,
        "NOMBRE_PRODUCTO": settings.NOMBRE_PRODUCTO,
        "sigla_repositorio": (cfg.codigo_repositorio or "AHCV").split("-")[-1],
        "cuenta_lista": len(request.session.get("mi_lista", [])) if hasattr(request, "session") else 0,
        "invitado": bool(request.session.get("invitado")) if hasattr(request, "session") else False,
        "es_admin": permisos.es_admin(request.user),
        "es_desarrollador": permisos.es_desarrollador(request.user),
        "rol": permisos.rol(request.user),
        "nombre_rol": permisos.nombre_rol(request.user),
        "manual_ancla": ANCLAS_MANUAL.get(getattr(getattr(request, "resolver_match", None), "url_name", ""), ""),
        "puede_describir": permisos.puede_describir(request.user),
        "puede_iluminar": permisos.puede_describir(request.user) or cfg.led_en_consulta_publica,
        "paleta": paleta(cfg),
    }


def paleta(cfg) -> dict:
    """Colores derivados de los dos colores institucionales, para el tema claro y el oscuro.

    Se calculan aquí y no con color-mix() en el CSS porque el navegador del servidor
    (Windows Server 2012 R2) puede ser anterior a esa función.
    """
    return {
        "primario": cfg.color_primario,
        "primario_suave": _mezclar(cfg.color_primario, "#ffffff", 0.86),
        "primario_oscuro": _mezclar(cfg.color_primario, "#000000", 0.25),
        # Tema oscuro: texto y enlaces legibles sobre fondo oscuro, y barra lateral menos brillante.
        "primario_claro": _mezclar(cfg.color_primario, "#ffffff", 0.55),
        "primario_noche": _mezclar(cfg.color_primario, "#12171a", 0.45),
        "acento": cfg.color_acento,
        "acento_suave": _mezclar(cfg.color_acento, "#ffffff", 0.85),
        "acento_claro": _mezclar(cfg.color_acento, "#ffffff", 0.6),
        "superficie": cfg.color_superficie,
    }
