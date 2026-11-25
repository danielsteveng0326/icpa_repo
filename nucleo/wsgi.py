import os

from nucleo.rutas import preparar_rutas

preparar_rutas()
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "nucleo.settings")

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
