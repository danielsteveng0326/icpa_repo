from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

admin.site.site_header = "Panel técnico · SGD Acervo"
admin.site.site_title = "Panel técnico"
admin.site.index_title = "Tablas del sistema"

urlpatterns = [
    path("tecnico/", admin.site.urls),
    # Solo la carpeta de apariencia (logo, fondo) es pública. Los objetos digitales
    # se sirven desde una vista que revisa el nivel de acceso del registro.
    re_path(r"^media/(?P<path>apariencia/.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    path("", include("acervo.urls")),
]
