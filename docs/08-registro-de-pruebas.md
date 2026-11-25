# Registro de pruebas

Versión 1.1.0, 13 de noviembre de 2026 (vista de sala animada). Versión anterior: 1.0.0, 8 de noviembre de 2026. Evidencia para el protocolo de seguimiento (registro de pruebas, apertura y restauración, integridad referencial, permisos, cero credenciales expuestas).

## Pruebas automáticas

Se ejecutan con `python manage.py test acervo`. Resultado: **39 de 39 aprobadas** en Python 3.11, 3.12 y 3.13 (SQLite 3.45), en unos 7 segundos.

| Grupo | Qué verifica | Pruebas |
|---|---|---|
| Normalización | Tildes, eñe, palabras vacías y plurales en la búsqueda | 2 |
| Fechas | Fecha de Excel, formato mes/día, rangos, fechas imposibles sin corrección silenciosa, fuera de rango, «sin fecha», solo año | 7 |
| Limpieza | Productores canónicos, cálculo de folios y alerta de volumen | 2 |
| Intención | Pregunta en lenguaje natural, rangos, décadas, conteo y fondo | 3 |
| Importación | Matriz mínima, reimportación sin duplicar, **matriz real del Fondo Alcaldía** (1.667 unidades, 26 cajas, cajas 22/25/27 sin descripción, ninguna unidad sin caja, búsqueda de control, plano de la sala aplicado y reimportación sin duplicar cajas reubicadas) | 3 |
| Plano de la sala | Cajas fuera del estante pasan al siguiente en orden de lectura y guardan la ubicación de la matriz; sin choques con cajas existentes; aplicarlo dos veces no mueve nada | 2 |
| Luces y vista de sala | Índices por caja, zigzag, ausencia de superposición en los 96 LED de un estante de 8 × 4, órdenes con parpadeo para restringidos, animación en pantalla, orden de relevancia para la animación, controlador serie por bucle de prueba | 6 |
| Auditoría | La cadena SHA-256 detecta una alteración directa en la base | 1 |
| Respaldo | Crear, verificar, borrar datos y **restaurar**; un respaldo alterado se rechaza | 2 |
| Exportes | FUID y CCD legibles en Excel, CSV con columnas de AtoM, JSON versionado, catálogo público sin registros reservados | 3 |
| Vistas y permisos | Páginas públicas, todas las de gestión exigen administrador, los cinco exportes y las nueve páginas de documentación responden, contenido reservado oculto al público, consulta pública desactivable, bloqueo tras intentos fallidos, encendido de luces solo con permiso, vista de sala en la búsqueda pública, «Ver en la estantería» sin tocar el estado compartido, edición auditada con cadena íntegra | 8 |

## Pruebas de extremo a extremo (navegador real)

| Prueba | Resultado |
|---|---|
| Primer arranque redirige al asistente de instalación | Correcto |
| Instalación con carga de la matriz del Fondo Alcaldía | 2,0 s |
| Búsqueda «sumarios por abigeato de los años 50» | 44 resultados en 7 cajas; la vista se desplaza al estante 2, la linterna llega a la caja 18 (verde, con globo y ruta) y las otras 6 quedan en ámbar, incluida la 21 en el estante 3 |
| Vista de sala en búsqueda pública, sin sesión | La caja 11 se señala solo en esa pantalla; el estado compartido no cambia |
| «Ver en la estantería» desde la ficha de una caja | Recorrido hasta la caja; correcto en tema claro, oscuro y en teléfono (390 px) |
| Registro de consulta y devolución | El estado cambia a «En consulta» y vuelve a «Disponible» |
| Respaldo desde la interfaz | Creado y verificado |
| Exportes FUID, CCD, CSV AtoM, JSON y catálogo | Descargados; el catálogo HTML funciona abierto con doble clic, sin servidor |
| Usuario sin sesión en páginas de gestión | Redirigido al ingreso |
| Diseño en pantalla de teléfono (390 px) | Sin desbordamiento horizontal |

## IA local

Probada contra un servidor simulado con las dos API soportadas: compatible OpenAI (llama.cpp) y Ollama, con salida JSON por esquema. Ante un motor apagado, el sistema vuelve al intérprete por reglas sin interrumpir la consulta.

## Rendimiento medido (equipo de desarrollo)

| Operación | Tiempo |
|---|---|
| Importar la matriz completa (1.667 unidades) | 1,9 s |
| Búsqueda en todo el fondo | 8 a 30 ms |

En el servidor del Centro de Historia (Xeon de 1,6 GHz) se espera más lento, pero muy por debajo de un segundo por búsqueda.

## Verificación de integridad del sistema

`python manage.py verificar_sistema` sobre una instalación con el fondo cargado:

```
OK  Integridad SQLite: ok
OK  Integridad referencial: 0 problemas
OK  Cadena de auditoría: 1 evento(s) verificados
OK  Cajas con LED asignado: todas
OK  LED sin superposición: ok
OK  Descripciones sin padre: 0
```

## Credenciales

El paquete no contiene contraseñas ni claves: la clave secreta se genera en el equipo al primer arranque y el administrador crea su contraseña en el asistente. El firmware del ESP32 trae datos de red de ejemplo que deben cambiarse en el propio equipo.

## Pendiente de verificar en sitio

| Prueba | Por qué no se pudo hacer aquí |
|---|---|
| Arranque con Python portable en Windows Server 2012 R2 | Requiere el servidor del Centro de Historia |
| Latencia real de búsqueda en el Xeon E5-2603 v3 | Ídem |
| Cableado y recorrido de LED con hardware real | Requiere el controlador y la tira instalados |
| llama.cpp en Windows Server 2012 R2, o Ollama en una Raspberry Pi 5 | Requiere los equipos y un modelo descargado |
| Importación de las matrices de los fondos Juzgado y Tesorería | No se han entregado en este paquete; el importador acepta el mismo formato y la plantilla de carga |
