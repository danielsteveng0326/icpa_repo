"""Panel técnico (/tecnico/): acceso directo a las tablas para soporte."""
from django.contrib import admin

from .models import (Caja, Configuracion, Consulta, Deposito, Estante, EventoAuditoria, LoteImportacion,
                     ObjetoDigital, Termino, UnidadDescripcion)


@admin.register(UnidadDescripcion)
class UnidadAdmin(admin.ModelAdmin):
    list_display = ("codigo_referencia", "titulo", "nivel", "anio_inicial", "caja", "estado", "nivel_acceso")
    list_filter = ("nivel", "estado", "nivel_acceso", "clasificacion_propuesta", "fondo")
    search_fields = ("titulo", "codigo_referencia", "texto_busqueda")
    raw_id_fields = ("padre", "caja")
    list_per_page = 50


@admin.register(EventoAuditoria)
class EventoAdmin(admin.ModelAdmin):
    list_display = ("fecha", "usuario", "accion", "descripcion")
    list_filter = ("accion",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


for m in (Caja, Configuracion, Consulta, Deposito, Estante, LoteImportacion, ObjetoDigital, Termino):
    admin.site.register(m)
