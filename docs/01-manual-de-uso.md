# Manual de uso

Este sistema reúne en un solo lugar la descripción del acervo histórico del Instituto de Cultura de El Carmen de Viboral y la ubicación física de cada documento. Funciona sin internet, en el servidor del Centro de Historia o en una Raspberry Pi, y se consulta desde el navegador de cualquier equipo de la red local.

Hay tres formas de usarlo (pregunta 8.6):

- **Consulta pública.** Cualquier persona en la sala puede buscar, leer las fichas de acceso público y ver en el mapa dónde está cada caja. No necesita cuenta.
- **Descriptor.** Cada persona del equipo tiene su cuenta: describe y corrige, registra consultas y préstamos, agrega digitalizaciones, revisa la calidad de los datos, marca datos sensibles y valida el cuadro de clasificación. La bitácora y la ficha muestran quién hizo cada cambio.
- **Administrador.** Además de lo anterior, importa matrices, genera instrumentos, hace respaldos, crea las cuentas del equipo y configura la apariencia, las luces y la IA.

## Cómo está organizado el acervo

El equipo de archivo decidió el 24 de noviembre de 2026 (requisitos v2, sección 4):

- **Un solo fondo, Alcaldía,** con la sección *Despacho del Alcalde* y tres subsecciones: *Misceláneo*, *Judicial* y *Tesorería*. Son provisionales hasta la historia institucional. Cada unidad va a la subsección de la matriz de la que viene: lo de la matriz Alcaldía, a Misceláneo; lo del Juzgado, a Judicial; lo de Tesorería, a Tesorería.
- **Sin códigos de sección ni de serie.** El cuadro se muestra y se exporta por nombres. Las series son propuestas a partir del tipo documental y se validan con el equipo.
- **Código de referencia:** `CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-001` se lee país, departamento, archivo, fondo, subsección, caja, legajo y número de la unidad dentro del legajo. Si una unidad pasa a otra caja u otro legajo, recibe un código nuevo y el anterior queda guardado.
- **Signatura topográfica:** `ES2-CU1-EN1` es estante 2, cuerpo 1, entrepaño 1. El estante es el tramo completo; el cuerpo, cada módulo vertical contado de izquierda a derecha; el entrepaño, cada repisa del cuerpo contada de arriba hacia abajo. La caja y el legajo van en el código de referencia.

## Buscar un documento

1. Escriba en el recuadro de Inicio o de Buscar lo que necesita, como lo diría en voz alta: *«querellas por camino de servidumbre de 1910»*, *«sumarios por abigeato de los años 50»*, *«¿cuántos decretos hay?»*.
2. El sistema interpreta la pregunta: separa palabras clave, años y fondo. Debajo de la respuesta verá cómo la entendió («Se buscó: querella, camino, servidumbre entre 1910 y 1910»).
3. La franja oscura le da la respuesta corta: la signatura y la caja donde está lo más pertinente (por ejemplo «ES2-CU1-EN1, caja 1 (Misceláneo)»), y cuántas cajas más tienen coincidencias.
4. A la derecha, la vista de sala muestra la estantería como se ve en el depósito, un módulo por cuerpo. La sala se oscurece, una linterna recorre la pared hasta la caja más pertinente, la caja sobresale y un globo dice «Aquí está», con la signatura, la caja y la posición. Debajo aparece la ruta (Depósito › ES2-CU1-EN1 › Caja). Las demás cajas con resultados quedan encendidas en ámbar. **Ver el recorrido** repite la animación.
5. No hace falta ningún aparato: la animación es la guía. Si algún día se instala una tira de LED, esas mismas cajas se encienden también en el estante físico durante el tiempo configurado (90 segundos por defecto).

Consejos:

- Si no aparece nada, quite los años o use una sola palabra (un apellido, una vereda).
- Marque «Buscar las palabras tal cual» cuando quiera una búsqueda literal, sin interpretación.
- «Afinar la búsqueda» permite filtrar por fondo, subsección, años, nivel de descripción y estado.
- Preguntas como *«querellas del juzgado»* o *«decretos de la tesorería»* se limitan a esa subsección.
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

La ficha muestra la descripción organizada en las siete áreas de la norma ISAD(G): identificación, contexto, contenido y estructura, acceso y utilización, documentación asociada, notas y control de la descripción, más los puntos de acceso (personas, lugares, temas). Arriba aparece la ruta en el cuadro de clasificación (AHCV › Fondo › Despacho del Alcalde › subsección › serie). A la derecha, la ubicación física (signatura, caja, posición, legajo y folios) y el botón **Ver en la estantería**, que abre la vista de sala y hace el recorrido hasta esa caja.

- **Fechas** en AAAA-MM-DD. Si solo se conoce el año o el mes, se muestra esa parte; sin fecha, «s. f.»; entre corchetes, la fecha que dedujo el archivista. Si la unidad no tenía fecha final, lleva la misma inicial y la ficha lo indica.
- **Folios** con recto (R) y vuelto (V): «f. 38R a 45V».
- **Personas**, una por línea con su rol tal como lo escribió el descriptor. **Lugares** como ruta de lo general a lo particular.

Las descripciones con acceso clasificado o reservado solo muestran su título y la indicación de acceso restringido a quien no ha iniciado sesión.

**Datos sensibles.** Todo es público salvo los casos con datos sensibles (P29). Una unidad marcada se describe en la consulta pública sin los nombres de las personas, sin el alcance y contenido y sin las digitalizaciones, con el aviso «Contiene datos sensibles: consulta en sala». Tampoco se encuentra buscando esos nombres sin sesión.

## Tareas del equipo

Ingrese con *Ingresar (equipo del archivo)* (parte inferior del menú) con su cuenta de descriptor o de administrador. Por seguridad, tras cinco intentos fallidos el ingreso se bloquea diez minutos.

### Registrar una consulta en sala o un préstamo

En la ficha del documento, abra *Registrar consulta en sala o préstamo*, escriba el nombre de quien consulta y el propósito, y pulse **Registrar salida**. El documento pasa a «En consulta» y su caja se ilumina en azul. Cuando regrese, pulse **Registrar devolución**.

### Corregir o crear descripciones

- **Editar descripción** abre el formulario completo por áreas ISAD(G).
- Desde una serie, **Agregar descripción dependiente** crea una unidad dentro de ella.
- Cada cambio queda en la Auditoría con usuario, fecha y campos modificados. La ficha guarda quién describió la unidad y quién la editó por última vez (pregunta 8.5).
- Fechas: escriba AAAA-MM-DD, AAAA-MM o AAAA. Si dedujo la fecha, marque «fecha deducida» y explique en la nota del archivero (es obligatoria). Si deja vacía la fecha final, el sistema pone la inicial.
- Folios: número del folio inicial y del final, con su cara. Sin cara se entiende recto. El número de folios se calcula.
- Personas: una por línea, `Apellidos, Nombres (Cargo/rol)`. Lugares: una ruta por línea, `El Carmen de Viboral/ La Chapa/ Santo Domingo`.
- El código de referencia lo asigna el sistema. Si cambia la caja o el legajo de una unidad, el código cambia y el anterior queda guardado.

### Marcar datos sensibles

En la ficha, abra *Datos sensibles*, escriba el motivo (menor de edad, delito sexual, salud...) y pulse **Marcar como sensible**. El sistema sugiere casos en *Calidad de datos* («Posibles datos sensibles») por palabras clave, pero nunca marca una unidad por su cuenta. La lista de palabras está en `datos/reglas_sensibles.json`.

### Validar el cuadro de clasificación

El fondo, la sección y las subsecciones salen de la decisión del equipo (`datos/estructura.json`). Las **series** fueron propuestas por el sistema a partir del tipo documental del título, sin código. Revíselas con el equipo de archivística; cuando esté conforme, abra la serie o la subsección y pulse **Validar esta rama**. Para mover una unidad a otra serie, edítela y cambie la «unidad superior». Las reglas de series están en `datos/reglas_clasificacion.json` y se pueden ajustar antes de una nueva importación.

### Revisar la calidad de los datos

*Calidad de datos* lista lo que el importador encontró: fechas imposibles (por ejemplo, *0196-01-22*), fechas en formato mes/día, folios que no cuadran, ubicaciones inferidas, títulos incompletos, líneas que nombran a varias personas, lugares leídos como ruta que hay que confirmar y posibles datos sensibles. Nada se corrigió en silencio: la ficha muestra a los usuarios del equipo los *valores originales* de todo lo que se normalizó. Cada observación trae, cuando es posible, una sugerencia por contexto. Corrija el registro contra el documento y pulse **Marcar resuelta**.

### Importar una matriz

*Importar matriz* (solo administrador) recibe el Excel de descripción (hojas FONDO, SERIE, UNIDAD DOCUMENTAL) o la plantilla única de carga. El sistema detecta la subsección, limpia y normaliza, asigna los códigos de referencia, ubica las cajas en la estantería y muestra un informe. Por defecto reemplaza la descripción previa de esa misma subsección, y solo de ella: **haga un respaldo antes**.

Para las matrices del Juzgado y de Tesorería, o para descripciones nuevas, descargue la **plantilla de carga** desde *Importar matriz* (también está en `datos/plantilla_carga.xlsx`). Tiene una fila por unidad, listas desplegables, columnas separadas para depósito, estante, cuerpo, entrepaño, posición y caja, y una hoja de instrucciones con las reglas del equipo. Si el Juzgado numera sus documentos dentro de la caja («Doc.01»), escríbalo en *N.º de documento*: ese número es el consecutivo del código.

### Verificar la estantería en sitio

*Estantería → Hoja de verificación en sitio* imprime, por cuerpo, qué caja espera el sistema en cada entrepaño y posición. En unos 15 minutos se cuentan las cajas de los cuerpos 1 y 2 y se confirma que el cuerpo 1 es el de la izquierda. Si algo no coincide, se agrega una excepción en `datos/plano_deposito.json` (subsección, caja, cuerpo, entrepaño y posición) y se ejecuta `python manage.py aplicar_plano`: el sistema recalcula las signaturas y deja el cambio en la bitácora. Cada caja conserva su ubicación original de la matriz.

### Cuentas del equipo

*Usuarios* (solo administrador) crea una cuenta de descriptor por persona, con su nombre y una contraseña de al menos 10 caracteres. Las cuentas no se borran: se desactivan, para que la bitácora siga mostrando quién hizo cada cambio.

### Instrumentos archivísticos

En *Instrumentos y exportes* se generan al momento:

- **FUID**, inventario documental en Excel con bloque de firmas.
- **CCD**, cuadro de clasificación en Excel, por nombres (fondo, sección, subsección, serie), sin códigos y con la marca de provisional.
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

**Olvidé la contraseña del administrador.** En el servidor, abra una consola en la carpeta del sistema y ejecute `python manage.py changepassword administrador`. La contraseña de un descriptor la cambia el administrador en *Usuarios*.
