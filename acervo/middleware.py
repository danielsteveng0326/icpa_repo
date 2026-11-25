from django.contrib.auth import get_user_model
from django.shortcuts import redirect
from django.urls import reverse

_LIBRES = ("/static/", "/media/", "/instalacion/")


class InstalacionMiddleware:
    """Mientras no exista el administrador, toda visita va al asistente de instalación."""

    _listo = False

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not InstalacionMiddleware._listo:
            if get_user_model().objects.filter(is_superuser=True).exists():
                InstalacionMiddleware._listo = True
            elif not request.path.startswith(_LIBRES):
                return redirect(reverse("acervo:instalacion"))
        return self.get_response(request)
