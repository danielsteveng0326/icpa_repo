from django.conf import settings

from . import permisos
from .models import Configuracion


def _mezclar(hex1: str, hex2: str, t: float) -> str:
    a = [int(hex1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(hex2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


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
        "es_admin": permisos.es_admin(request.user),
        "puede_describir": permisos.puede_describir(request.user),
        "puede_iluminar": permisos.puede_describir(request.user) or cfg.led_en_consulta_publica,
        "paleta": {
            "primario": cfg.color_primario,
            "primario_suave": _mezclar(cfg.color_primario, "#ffffff", 0.86),
            "primario_oscuro": _mezclar(cfg.color_primario, "#000000", 0.25),
            "primario_claro_osc": _mezclar(cfg.color_primario, "#ffffff", 0.45),
            "acento": cfg.color_acento,
            "acento_suave": _mezclar(cfg.color_acento, "#ffffff", 0.85),
            "superficie": cfg.color_superficie,
        },
    }
