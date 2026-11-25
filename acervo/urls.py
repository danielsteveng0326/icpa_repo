from django.urls import path

from . import views as v

app_name = "acervo"

urlpatterns = [
    path("", v.inicio, name="inicio"),
    path("instalacion/", v.instalacion, name="instalacion"),
    path("ingresar/", v.ingresar, name="ingresar"),
    path("salir/", v.salir, name="salir"),
    # Consulta
    path("buscar/", v.buscar, name="buscar"),
    path("explorar/", v.explorar, name="explorar"),
    path("unidad/<int:pk>/", v.unidad, name="unidad"),
    path("estanteria/", v.estanteria, name="estanteria"),
    path("caja/<int:pk>/", v.caja, name="caja"),
    path("objeto/<int:pk>/", v.objeto_ver, name="objeto"),
    path("docs/", v.docs, name="docs"),
    path("docs/<slug:slug>/", v.docs, name="doc"),
    # Navegación lumínica
    path("led/estado.json", v.led_estado, name="led_estado"),
    path("led/iluminar/", v.iluminar, name="iluminar"),
    path("led/apagar/", v.apagar, name="apagar"),
    # Gestión
    path("unidad/nueva/", v.unidad_editar, name="unidad_nueva"),
    path("unidad/<int:pk>/editar/", v.unidad_editar, name="unidad_editar"),
    path("unidad/<int:pk>/eliminar/", v.unidad_eliminar, name="unidad_eliminar"),
    path("unidad/<int:pk>/estado/", v.unidad_estado, name="unidad_estado"),
    path("unidad/<int:pk>/consulta/", v.consulta_registrar, name="consulta_registrar"),
    path("unidad/<int:pk>/objeto/", v.objeto_subir, name="objeto_subir"),
    path("unidad/<int:pk>/validar/", v.validar_clasificacion, name="validar"),
    path("consulta/<int:pk>/cerrar/", v.consulta_cerrar, name="consulta_cerrar"),
    path("calidad/", v.calidad, name="calidad"),
    path("calidad/<int:pk>/resolver/", v.calidad_resolver, name="calidad_resolver"),
    path("importar/", v.importar, name="importar"),
    path("exportar/", v.exportar, name="exportar"),
    path("exportar/<slug:formato>/", v.exportar, name="exportar_formato"),
    path("respaldos/", v.respaldos, name="respaldos"),
    path("respaldos/descargar/<str:nombre>", v.respaldo_descargar, name="respaldo_descargar"),
    path("auditoria/", v.auditoria_vista, name="auditoria"),
    path("configuracion/", v.configuracion, name="configuracion"),
    path("configuracion/led/", v.panel_led, name="panel_led"),
    path("configuracion/ia/", v.panel_ia, name="panel_ia"),
    path("estante/nuevo/", v.estante_editar, name="estante_nuevo"),
    path("estante/<int:pk>/", v.estante_editar, name="estante_editar"),
    path("caja/nueva/", v.caja_editar, name="caja_nueva"),
    path("caja/<int:pk>/editar/", v.caja_editar, name="caja_editar"),
]
