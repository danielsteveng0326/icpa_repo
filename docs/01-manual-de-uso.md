# Manual de uso

Este sistema reúne en un solo lugar la descripción del acervo histórico del Instituto de Cultura de El Carmen de Viboral y la ubicación física de cada documento. Funciona sin internet, en el servidor del Centro de Historia o en una Raspberry Pi, y se consulta desde el navegador de cualquier equipo de la red local.

Hay dos formas de usarlo:

- **Consulta pública.** Cualquier persona en la sala puede buscar, leer las fichas de acceso público y ver en el mapa dónde está cada caja. No necesita cuenta.
- **Administrador.** Una única cuenta carga y corrige descripciones, registra consultas y préstamos, importa matrices, genera instrumentos, hace respaldos y configura la apariencia, las luces y la IA.

## Buscar un documento

1. Escriba en el recuadro de Inicio o de Buscar lo que necesita, como lo diría en voz alta: *«querellas por camino de servidumbre de 1910»*, *«sumarios por abigeato de los años 50»*, *«¿cuántos decretos hay?»*.
2. El sistema interpreta la pregunta: separa palabras clave, años y fondo. Debajo de la respuesta verá cómo la entendió («Se buscó: querella, camino, servidumbre entre 1910 y 1910»).
3. La franja oscura le da la respuesta corta: la caja, el entrepaño y el estante donde está lo más pertinente, y cuántas cajas más tienen coincidencias.
4. A la derecha, la vista de sala muestra la estantería como se ve en el depósito. La sala se oscurece, una linterna recorre la pared hasta la caja más pertinente, la caja sobresale y un globo dice «Aquí está: caja, entrepaño y posición». Debajo aparece la ruta (Depósito › Estante › Entrepaño › Caja). Las demás cajas con resultados quedan encendidas en ámbar. **Ver el recorrido** repite la animación.
5. No hace falta ningún aparato: la animación es la guía. Si algún día se instala una tira de LED, esas mismas cajas se encienden también en el estante físico durante el tiempo configurado (90 segundos por defecto).

Consejos:

- Si no aparece nada, quite los años o use una sola palabra (un apellido, una vereda).
- Marque «Buscar las palabras tal cual» cuando quiera una búsqueda literal, sin interpretación.
- «Afinar la búsqueda» permite filtrar por fondo, años, nivel de descripción y estado.
- La búsqueda no distingue tildes ni mayúsculas: *policia* encuentra *Policía*.

### Qué significa cada color

| Color | Significado |
|---|---|
| Verde | Aquí está el documento más pertinente |
| Ámbar | Otras cajas con coincidencias |
| Azul | El documento está fuera, en consulta o préstamo |
| Rojo, parpadeando | Acceso restringido: requiere autorización |
| Violeta | En restauración o digitalización |

Los colores se pueden cambiar en *Luces de la estantería*.

## Leer una ficha

La ficha muestra la descripción organizada en las siete áreas de la norma ISAD(G): identificación, contexto, contenido y estructura, acceso y utilización, documentación asociada, notas y control de la descripción, más los puntos de acceso (temas, lugares, nombres). Arriba aparece la ruta en el cuadro de clasificación (fondo, sección, serie). A la derecha, la ubicación física y el botón **Ver en la estantería**, que abre la vista de sala y hace el recorrido hasta esa caja.

Las descripciones con acceso clasificado o reservado solo muestran su título y la indicación de acceso restringido a quien no ha iniciado sesión.

## Tareas del administrador

Ingrese con *Ingresar como administrador* (parte inferior del menú). Por seguridad, tras cinco intentos fallidos el ingreso se bloquea diez minutos.

### Registrar una consulta en sala o un préstamo

En la ficha del documento, abra *Registrar consulta en sala o préstamo*, escriba el nombre de quien consulta y el propósito, y pulse **Registrar salida**. El documento pasa a «En consulta» y su caja se ilumina en azul. Cuando regrese, pulse **Registrar devolución**.

### Corregir o crear descripciones

- **Editar descripción** abre el formulario completo por áreas ISAD(G).
- Desde una serie, **Agregar descripción dependiente** crea una unidad dentro de ella.
- Cada cambio queda en la Auditoría con usuario, fecha y campos modificados.

### Validar el cuadro de clasificación

El cuadro de clasificación (secciones y series) fue **propuesto por el sistema** a partir del productor y de la tipología de cada documento. Revise cada sección o serie con el equipo de archivística; cuando esté conforme, abra la sección o serie y pulse **Validar esta rama**. Para mover una unidad a otra serie, edítela y cambie la «unidad superior». Las reglas de clasificación están en `datos/reglas_clasificacion.json` y se pueden ajustar antes de una nueva importación.

### Revisar la calidad de los datos

*Calidad de datos* lista lo que el importador encontró: fechas imposibles (por ejemplo, *0196-01-22*), fechas en formato mes/día, folios que no cuadran, ubicaciones inferidas, títulos incompletos. Nada se corrigió en silencio. Cada observación trae, cuando es posible, una sugerencia por contexto. Corrija el registro contra el documento y pulse **Marcar resuelta**.

### Importar una matriz

*Importar matriz* recibe el Excel de descripción (hojas FONDO, SERIE, UNIDAD DOCUMENTAL). El sistema detecta el fondo, limpia y normaliza, crea las cajas y el mapa de la estantería y muestra un informe. Por defecto reemplaza la descripción previa de ese mismo fondo: **haga un respaldo antes**.

Para los fondos Juzgado y Tesorería, o para descripciones nuevas, use la plantilla `datos/plantilla_carga.xlsx`: tiene los mismos encabezados ISAD(G) y columnas separadas para depósito, estante, cara, entrepaño, caja y nivel de acceso.

### Instrumentos archivísticos

En *Instrumentos y exportes* se generan al momento:

- **FUID**, inventario documental en Excel con bloque de firmas.
- **CCD**, cuadro de clasificación en Excel.
- **CSV para ICA-AtoM**, por si la entidad decide migrar a AtoM.
- **Catálogo público sin servidor**, un archivo HTML con buscador que funciona con doble clic en cualquier computador o memoria USB (solo registros públicos).
- **JSON completo**, para migrar a CiviData o a PostgreSQL.

### Respaldos

*Respaldos* crea un archivo `.zip` con la base de datos, los archivos y un manifiesto con la huella SHA-256 de cada pieza. Configure como destino el **disco duro externo** (por ejemplo `E:\RESPALDOS_ACERVO`). Use **Verificar** para comprobar que un respaldo está íntegro. **Restaurar** reemplaza todos los datos; antes guarda automáticamente una copia del estado actual.

Importante: en el servidor actual Windows ve las unidades C: y D: dentro de **un mismo disco**. Un respaldo en D: no protege contra la falla de ese disco. Use siempre un medio externo.

### Auditoría

Toda acción relevante (ingresos, ediciones, importaciones, respaldos, exportes, cambios de estado) queda en una bitácora encadenada: cada evento guarda la huella del anterior. **Verificar la cadena** detecta si alguien alteró o borró eventos directamente en la base de datos.

### Apariencia

En *Apariencia y acceso* se cargan el logo institucional y una imagen de fondo (por ejemplo, una fotografía histórica del parque principal), y se eligen los colores institucionales, el tema claro u oscuro, y si la consulta pública está habilitada y puede encender la tira de LED (si la hay). El público siempre ve la caja señalada en su propia pantalla; ese permiso solo decide si su búsqueda enciende también el estante físico y las demás pantallas.

## Preguntas frecuentes

**¿Se necesita internet?** No. Todo, incluidas las fuentes tipográficas, la IA y las luces, funciona en la red local.

**¿Qué pasa si se va la luz?** La base de datos SQLite trabaja en modo WAL y tolera cortes. Al volver, el sistema arranca solo si se configuró el inicio automático. Aun así, mantenga los respaldos al día.

**¿Se puede usar desde un celular?** Sí, desde cualquier dispositivo conectado a la red local del Centro, en la dirección que muestra la ventana del servidor (por ejemplo `http://192.168.1.20:8000`).

**Olvidé la contraseña del administrador.** En el servidor, abra una consola en la carpeta del sistema y ejecute `python manage.py changepassword administrador`.
