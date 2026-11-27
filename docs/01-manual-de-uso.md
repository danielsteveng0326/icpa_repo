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
- **Signatura topográfica:** `ES1-CU1-EN1` es estante 1, cuerpo 1, entrepaño 1. El estante es el tramo completo; el cuerpo, cada módulo vertical contado de izquierda a derecha; el entrepaño, cada repisa del cuerpo contada de arriba hacia abajo. La caja y el legajo van en el código de referencia.

## Buscar un documento

1. Escriba en el recuadro de Inicio o de Buscar lo que necesita, como lo diría en voz alta: *«querellas por camino de servidumbre de 1910»*, *«sumarios por abigeato de los años 50»*, *«¿cuántos decretos hay?»*.
2. El sistema interpreta la pregunta: separa palabras clave, años y fondo. Debajo de la respuesta verá cómo la entendió («Se buscó: querella, camino, servidumbre entre 1910 y 1910»).
3. La franja oscura le da la respuesta corta: la signatura y la caja donde está lo más pertinente (por ejemplo «ES1-CU1-EN1, caja 1 (Misceláneo)»), y cuántas cajas más tienen coincidencias.
4. A la derecha, la vista de sala muestra la estantería como se ve en el depósito, un módulo por cuerpo. La sala se oscurece, una linterna recorre la pared hasta la caja más pertinente, la caja sobresale y un globo dice «Aquí está», con la signatura, la caja y la posición. Debajo aparece la ruta (Depósito › ES1-CU1-EN1 › Caja). Las demás cajas con resultados quedan encendidas en ámbar. **Ver el recorrido** repite la animación.
5. No hace falta ningún aparato: la animación es la guía. Si algún día se instala una tira de LED, esas mismas cajas se encienden también en el estante físico durante el tiempo configurado (90 segundos por defecto).

Consejos:

- Si no aparece nada, quite los años o use una sola palabra (un apellido, una vereda).
- Marque «Buscar las palabras tal cual» cuando quiera una búsqueda literal, sin interpretación.
- El selector **En** limita la búsqueda al fondo, a la sección o a una subsección (B-01).
- Preguntas como *«querellas del juzgado»* o *«decretos de la tesorería»* se limitan a esa subsección.
- La búsqueda no distingue tildes ni mayúsculas: *policia* encuentra *Policía*.

### Resultados, etiquetas y facetas

- La lista dice «1 a 50 de 169». Abajo están las páginas y el cuadro **Ir a la página** (B-04).
- Cada resultado muestra título (con lo buscado resaltado), fechas, código de referencia, folios, signatura y caja, y disponibilidad.
- **Refinar los resultados** muestra facetas: subsección, década, tema, lugar, persona, nivel y soporte. Al pulsar una, se agrega como **etiqueta** arriba; las etiquetas se suman y cada una se quita con su «×» sin perder lo demás (B-05).
- **Buscar dentro** agrega palabras sin borrar la búsqueda anterior.
- Toda la búsqueda queda en la dirección de la página: el botón Atrás funciona y la dirección se puede guardar o enviar a otro equipo de la red local.

### Búsqueda avanzada

*Búsqueda avanzada* (B-02) arma condiciones por campo: Todo, Título, Alcance y contenido, Personas, Lugares, Temas, Productor, Notas o Código de referencia. Cada fila se une a la anterior con **Y**, **O** o **NO**, y se leen en orden de arriba hacia abajo. Por ejemplo, *Todo: sumario* O *Temas: abigeato* NO *Título: decreto*. También permite el rango de años, el ámbito (fondo, sección o subsección) y el orden (pertinencia, título o fecha).

**Por número** (B-03): escriba el código de referencia completo (abre la ficha directamente), una parte (`C0001-0001`), el código anterior de la matriz o la signatura (`ES1-CU1-EN1`). **Por caja y legajo**: elija la subsección y escriba la caja y el legajo.

### Índices

*Índices* (B-08) lista en orden alfabético las **personas** (un nombre sin importar el rol con que aparece; P26), los **temas** y el **árbol de lugares** armado con las rutas de lo general a lo particular (P27). Cada entrada tiene su número de documentos y abre la búsqueda.

### Mi lista

Marque los resultados y pulse **Añadir las marcadas a mi lista**, o use **Añadir a mi lista** en la ficha (B-06). *Mi lista* agrupa los documentos por caja y signatura para preparar la consulta en sala, se imprime (o se guarda como PDF desde el diálogo de impresión) y se exporta en CSV. La lista vive en el navegador mientras dure la sesión.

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

La ficha muestra la descripción organizada en las siete áreas de la norma ISAD(G): identificación, contexto, contenido y estructura, acceso y uso, documentación asociada, notas y control de la descripción; solo aparecen los campos que tienen dato (F-03). Arriba aparece la ruta en el cuadro de clasificación (AHCV › Fondo › Despacho del Alcalde › subsección › serie), con cada tramo como enlace (F-01). A la derecha, la ubicación física (signatura, caja, posición, legajo y folios).

Acciones de la ficha (F-02): **Imprimir** (versión limpia, sin menús), **Exportar EAD** y **Exportar CSV**, **Añadir a mi lista**, **Copiar enlace permanente** (no cambia aunque cambie el código) y **Ver en la estantería**, que abre la vista de sala y hace el recorrido hasta esa caja.

- **Soporte y volumen** en una línea: «1 unidad documental simple en papel, 12 folios (f. 38R a 45V)» (F-04).
- **Índices de descripción:** personas, lugares y temas como enlaces que lanzan una búsqueda (F-05).
- **Lengua y escritura** (por ejemplo, «Español · Manuscrita») y estado de conservación (F-07).
- **Archivos digitales:** miniatura de las imágenes y visor para imágenes y PDF, con anterior y siguiente (F-08).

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

**Verificación en sitio.** Se hace desde el sistema, en *Estantería → Verificación en sitio*, con un portátil o una tableta en la sala. No hay que editar archivos.

1. **El estante.** Arriba aparecen:
   - el número del estante en la signatura (la pared de la sala es el **ES1**);
   - cómo lo nombran los códigos viejos de la matriz («ESTANTE 2»);
   - si el cuerpo 1 está a la izquierda o a la derecha.

   Si algo no coincide, se corrige y se pulsa **Guardar estante**. El lado del cuerpo 1 solo cambia cómo se dibuja la vista de sala.
2. **Cada cuerpo.** La página muestra cada cuerpo como una cuadrícula de entrepaños por posiciones. En cada lugar aparece la caja que espera el sistema. Donde se encuentre otra caja, se elige en el selector; donde no haya caja, se elige «— vacío —». Los lugares cambiados se resaltan.
3. **Revisé este cuerpo completo.** Se marca en cada cuerpo revisado y se pulsa **Guardar lo encontrado**.

Al guardar:

- **Verificadas:** las cajas que cambiaron de lugar y las confirmadas en los cuerpos revisados. Al volver a importar la matriz, el sistema ya no las mueve.
- **Sin ubicar:** una caja que estaba en un cuerpo revisado y no apareció. Se lista al pie de la página hasta que alguien la elija en el lugar donde esté.
- **Bitácora:** cada cambio queda registrado con la signatura anterior y la nueva. Cada caja conserva su ubicación original de la matriz.

En un lugar vacío, el administrador puede **registrar una caja** que no está en el sistema. Si se prefiere papel, **Imprimir hoja** saca lo que espera el sistema en cada lugar.

Mover una caja desde su ficha (*Editar caja*) también la deja verificada.

### Cuentas del equipo

*Usuarios* (solo administrador) crea una cuenta de descriptor por persona, con su nombre y una contraseña de al menos 10 caracteres. Las cuentas no se borran: se desactivan, para que la bitácora siga mostrando quién hizo cada cambio.

### Instrumentos archivísticos

En *Instrumentos y exportes* (solo administrador) se generan al momento:

- **FUID** (5.1), inventario documental en Excel con bloque de firmas. Puede sacarse por subsección: Misceláneo, Judicial o Tesorería.
- **CCD** (5.6), cuadro de clasificación en Excel, por nombres (fondo, sección, subsección, serie), sin códigos, con la marca de provisional y el bloque Elaboró, Revisó y Aprobó.
- **TCA** (5.7), tabla de control de acceso por serie: todo es público salvo los casos con datos sensibles, que se consultan en sala. Trae una hoja con las unidades marcadas y su motivo.
- **BANTER** (3.2), banco terminológico en Excel.
- **EAD 2002** del fondo completo, versión pública.
- **CSV para ICA-AtoM**, por si la entidad decide migrar a AtoM.
- **Catálogo público sin servidor**, un archivo HTML con buscador que funciona con doble clic en cualquier computador o memoria USB (solo registros públicos).
- **JSON completo** (`sgd-acervo/1`), para migrar a PostgreSQL o a otro sistema.

### BANTER

*BANTER* reúne series, tipos documentales y productores con su definición. **Proponer desde los datos** crea términos en borrador: las series del cuadro, los productores autorizados y los tipos documentales con que empiezan los títulos («Querella de policía», «Sumario», «Decreto»), con sus formas encontradas como variantes. El equipo escribe la definición de cada término y pulsa **Validar**; sin definición no se valida. Todo queda en la bitácora.

### Listas controladas

*Listas controladas* permite ampliar la lista de **soporte** (por ejemplo, VHS o microfilme; P21) y la de **tipo de escritura** que aparecen en el formulario de la descripción. Los valores no se borran: se desactivan, y las unidades que ya los usan los conservan. Nivel de descripción, estado de conservación y disponibilidad son fijas: se aprobaron tal como estaban.

### Rótulos de caja

*Rótulos de caja* prepara rótulos de media carta, dos por hoja, para el frente de las cajas (RF-20). Cada rótulo trae fondo, sección y subsección, el número de caja y la signatura en grande, fechas extremas, legajos, número de unidades y folios, las series principales, el código de la caja y un **código QR** que abre la página de la caja en la red local. Elija la subsección o un rango de cajas («1-10, 12») y pulse **Preparar rótulos**; desde la página de una caja, **Imprimir rótulo** prepara solo ese.

Antes de imprimir, fije la **dirección del sistema en la red local** en *Apariencia y acceso* (por ejemplo, `http://192.168.1.20:8000`). Si no está fijada, el sistema usa la que detecta y avisa: si esa dirección cambia, hay que reimprimir los rótulos.

### Respaldos

*Respaldos* crea un archivo `.zip` con la base de datos, los archivos y un manifiesto con la huella SHA-256 de cada pieza. Configure como destino el **disco duro externo** (por ejemplo `E:\RESPALDOS_ACERVO`). Use **Verificar** para comprobar que un respaldo está íntegro. **Restaurar** reemplaza todos los datos; antes guarda automáticamente una copia del estado actual.

**Probar la restauración** comprueba que un respaldo de verdad se puede recuperar, **sin tocar los datos en uso**. Puede crear un respaldo nuevo o tomar uno de la lista. El sistema lo restaura en una carpeta aparte y revisa:

- la integridad de la base;
- los conteos de cada tabla;
- los archivos digitales;
- la cadena de auditoría;
- una muestra de unidades comparada con la base en uso.

El resultado queda en *Pruebas realizadas*, con su informe para imprimir. El proyecto pide dos pruebas: la ronda 1, durante la ejecución, y la ronda 2, al cierre. Después, haga una cada seis meses.

Importante: en el servidor actual Windows ve las unidades C: y D: dentro de **un mismo disco**. Un respaldo en D: no protege contra la falla de ese disco. Use siempre un medio externo.

### Auditoría

Toda acción relevante (ingresos, ediciones, importaciones, respaldos, exportes, cambios de estado) queda en una bitácora encadenada: cada evento guarda la huella del anterior. **Verificar la cadena** detecta si alguien alteró o borró eventos directamente en la base de datos.

### Apariencia

En *Apariencia y acceso* se cargan el logo institucional y una imagen de fondo (por ejemplo, una fotografía histórica del parque principal), y se eligen los colores institucionales, el tema por defecto (automático, claro u oscuro), y si la consulta pública está habilitada y puede encender la tira de LED (si la hay). El público siempre ve la caja señalada en su propia pantalla; ese permiso solo decide si su búsqueda enciende también el estante físico y las demás pantallas.

**Tema claro y oscuro.** El tema por defecto vale para todos los equipos. Cada persona puede cambiarlo en su navegador con el selector **Auto · Claro · Oscuro**, al pie de la barra lateral:

- *Auto* sigue el modo claro u oscuro del equipo.
- La elección se guarda solo en ese navegador.
- Si elige el mismo tema de la configuración, vuelve a seguir el tema por defecto.

En el tema oscuro, los enlaces y los textos de color usan una versión más clara del color institucional para que se lean, y la barra lateral se oscurece. El color de fondo de página elegido se usa solo en el tema claro. Lo que se imprime (ficha, mi lista, rótulos, instrumentos) sale siempre en claro.

## Preguntas frecuentes

**¿Se necesita internet?** No. Todo, incluidas las fuentes tipográficas, la IA y las luces, funciona en la red local.

**¿Qué pasa si se va la luz?** La base de datos SQLite trabaja en modo WAL y tolera cortes. Al volver, el sistema arranca solo si se configuró el inicio automático. Aun así, mantenga los respaldos al día.

**¿Se puede usar desde un celular?** Sí, desde cualquier dispositivo conectado a la red local del Centro, en la dirección que muestra la ventana del servidor (por ejemplo `http://192.168.1.20:8000`).

**Olvidé la contraseña del administrador.** Se restablece desde el propio servidor, de una de estas dos formas:

- **En el navegador del servidor.** Abra `http://127.0.0.1:8000/ingresar/` y siga el enlace *¿Olvidó la contraseña?*. Pulse *Generar el código*. El sistema escribe un código de un solo uso en el archivo `instancia\RECUPERAR_CLAVE.txt`, en el disco del servidor. Copie el código del archivo, escríbalo con la contraseña nueva y pulse *Restablecer*.
- **En una consola** abierta en la carpeta del sistema: `python manage.py changepassword administrador`.

El código vence a los 15 minutos y se anula tras 5 intentos fallidos. Desde otro equipo de la sala la página no deja hacerlo: hay que estar en el servidor. Cada paso queda en la bitácora, sin la contraseña. La contraseña de un descriptor la cambia el administrador en *Usuarios*.
