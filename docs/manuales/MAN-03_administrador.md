# MAN-03 · Manual del administrador

| Código | Versión | Fecha | Rol | Sistema |
|---|---|---|---|---|
| MAN-03 | 1.0 | 2026-12-13 | Administrador (archivista) | SGD Acervo 2.0.0 |

Elaboró: James Mosquera Rentería. Aplica al Archivo Histórico del Instituto de Cultura de El Carmen de Viboral.

## 1. Objetivo {#objetivo}

Establecer cómo el administrador del archivo gestiona el sistema: cuentas y accesos, datos de la institución, instrumentos archivísticos, cargas, exportes, respaldos y bitácora.

## 2. Alcance {#alcance}

El administrador tiene las funciones del descriptor (manual MAN-02) y las de este manual. No incluye la parte técnica: apariencia técnica, luces de la estantería, IA local, geometría de estantes y cuerpos, e instalación del sistema. Esas tareas son del desarrollador (MAN-04).

## 3. Responsabilidades del administrador {#responsabilidades}

- Crear una cuenta por persona del equipo, con el rol que le corresponde, y desactivar las que ya no se usen.
- Mantener al día los instrumentos archivísticos y sus versiones.
- Hacer un respaldo antes de cada importación y mantener los respaldos en un medio externo.
- Probar la restauración en las fechas que pide el proyecto.
- Revisar la bitácora y verificar su cadena.
- Custodiar su contraseña. No compartir cuentas.

## 4. Ingreso y cierre de sesión {#ingreso}

1. Al abrir el sistema aparece la bienvenida. Escriba su usuario y su contraseña en *Equipo del archivo* y pulse *Ingresar*. Desde cualquier otra página, use *Ingresar (equipo del archivo)*, al pie de la barra lateral.
2. El sistema abre el inicio con su sesión.
3. Al terminar, pulse *Cerrar sesión*: el sistema vuelve a la bienvenida.

Si la consulta libre está desactivada (*Institución y acceso*), la bienvenida solo ofrece el ingreso.

Si olvidó la contraseña, vea la sección [6.11](#recuperar-clave).

## 5. Mapa del menú {#mapa}

| Opción | Para qué sirve | Sección |
|---|---|---|
| *Manual* | Abre este manual en la sección de la página actual | — |
| Consulta (*Inicio* a *Estantería*) | Consulta del acervo | MAN-01 |
| Gestión (*Calidad de datos* a *Rótulos de caja*) | Descripción y control | MAN-02 |
| *Instrumentos archivísticos* | Registro de instrumentos con versiones; actualiza el BANTER y la TCA | [6.3](#instrumentos) |
| *Importar matriz* | Carga la matriz del equipo o la plantilla única | [6.4](#importar) |
| *Exportes* | FUID, CCD, TCA, BANTER, EAD, CSV, catálogo y JSON | [6.5](#exportes) |
| *Respaldos* | Crear, verificar, probar y restaurar | [6.6](#respaldos) |
| *Bitácora* | Registro encadenado de acciones | [6.7](#bitacora) |
| *Usuarios* | Cuentas y roles | [6.1](#usuarios) |
| *Institución y acceso* | Nombres, logo, consulta libre y fotografía del ingreso | [6.2](#institucion) |

## 6. Procedimientos

### 6.1 Cuentas y roles {#usuarios}

| Rol | Puede |
|---|---|
| Descriptor | Describir, editar, estados, consultas, objetos digitales, calidad, datos sensibles, validación del cuadro, verificación en sitio, BANTER, listas y rótulos |
| Administrador | Lo anterior, más usuarios, institución y acceso, fotografías, instrumentos, importación, exportes, respaldos, bitácora, eliminar descripciones y registrar cajas |
| Desarrollador | Todo, incluida la parte técnica. Sus cuentas no aparecen en la lista del administrador |

**Crear una cuenta.**

1. Abra *Usuarios*.
2. En *Nueva cuenta*, escriba el usuario (sin espacios, por ejemplo `pfranco`), los nombres, los apellidos y el rol.
3. Escriba la contraseña dos veces (mínimo 10 caracteres) y pulse *Crear cuenta*.
4. Entregue la contraseña a la persona por un medio seguro.

**Cambiar el rol.** En la fila de la cuenta, elija el rol y pulse *Cambiar*.

**Desactivar o reactivar.** Pulse *Desactivar* o *Reactivar*. Las cuentas no se borran, para que la bitácora conserve quién hizo cada cambio.

**Cambiar una contraseña.** Abra *Cambiar contraseña* en la fila de la cuenta, escriba la nueva y pulse *Guardar*.

Control: nadie puede desactivar su propia cuenta ni cambiar su propio rol. Cada acción queda en la bitácora.

### 6.2 Institución, consulta libre y fotografías {#institucion}

**Datos de la institución.**

1. Abra *Institución y acceso*.
2. Corrija el nombre de la institución, el nombre del sistema o el subtítulo, o cargue el logo.
3. Pulse *Guardar*.

**Consulta libre.** La casilla *Consulta libre sin cuenta* permite consultar el catálogo sin ingresar. Desmarcada, el sistema pide ingresar a todo visitante.

**Fotografía de la pantalla de ingreso.**

1. En *Fotografía de la pantalla de ingreso*, elija la imagen (jpg, png o webp, hasta 15 MB).
2. Escriba el crédito que se mostrará debajo (por ejemplo, *Parque principal, hacia 1930. Fotografía del Centro de Historia*).
3. Pulse *Agregar*.

Resultado: la fotografía aparece junto al formulario de ingreso. Si hay varias, cada visita muestra una. La página de inicio no lleva fotografía: debajo del buscador muestra la vista de la sala.

Para retirar una fotografía, pulse *Retirar*: se mueve a la subcarpeta `retiradas` y no se borra. También se pueden copiar imágenes directamente en la carpeta que indica la página (`instancia\fotografias`); el crédito es el nombre del archivo.

### 6.3 Instrumentos archivísticos {#instrumentos}

Cada instrumento tiene un código, sus datos, sus normas de referencia y sus versiones. Pueden ser instructivos, cuadros de clasificación, la TCA, el BANTER, inventarios, tablas de retención o valoración, planes, políticas, guías, formatos o actas.

**Dónde quedan los documentos.** El sistema guarda cada documento en la carpeta de su instrumento, dentro de `instancia\media\instrumentos\`. Por ejemplo, el INS.06 queda en `instancia\media\instrumentos\INS.06\INS.06_v1.pdf`, junto a las carpetas del INS.03 y el INS.05. Cada versión nueva queda en la misma carpeta (`INS.06_v2.pdf`…). Esas carpetas entran en los respaldos y no se tocan al actualizar el sistema. La ficha del instrumento muestra la ruta exacta en *Carpeta en el servidor*.

**Registrar un instrumento con su documento.**

1. En *Instrumentos archivísticos*, pulse *Nuevo instrumento*.
2. En *1. Datos del instrumento*, complete los campos:
   - el código, que el sistema propone (el siguiente libre, por ejemplo `INS.06`) y que no cambia después porque nombra la carpeta;
   - el nombre, el tipo, el estado y el responsable;
   - el objetivo, las normas de referencia y las fechas de aprobación y de próxima revisión;
   - *Visible en la consulta pública*, si cualquier persona puede descargar la versión vigente.
3. En *2. Documento*, elija el archivo: Word, PDF, Excel u OpenDocument, de hasta 25 MB. Escriba la versión (por defecto la 1), la fecha del documento y las observaciones.
4. En *3. Relación con el sistema*, elija el módulo si es el BANTER o la TCA, y en *Se aplica a* el fondo, la sección, la subsección o la serie.
5. Pulse *Registrar el instrumento con su documento*.

Resultado: el instrumento queda registrado con su versión 1. El documento queda guardado en su carpeta, con su huella SHA-256, y todo pasa a la bitácora.

Control: si el documento es un .docx del equipo, el código, el nombre y la versión que se dejen vacíos se toman de su encabezado de página («Código: INS.06», «Versión: 1»). Si lo escrito no coincide con el encabezado, el sistema lo avisa.

**Cargar una versión nueva.** Cuando el equipo actualiza el documento, por una revisión periódica o un cambio de normas:

1. Abra el instrumento y vaya a *Cargar una versión nueva*.
2. Elija el archivo. La versión se propone sola (la siguiente); escriba la fecha y los cambios frente a la versión anterior.
3. Deje marcada *Es la versión vigente* y pulse *Cargar la versión*.

Resultado: la versión nueva queda en la carpeta del instrumento y la anterior pasa al historial; las dos se pueden descargar.

**Versión cargada por error.** En la tabla *Versiones*, abra *Anular* en esa fila, escriba el motivo y confirme. La versión queda en el historial marcada como anulada, con su motivo, y el archivo no se borra. Si era la vigente, vuelve a serlo la anterior. *Hacer vigente* devuelve la vigencia a una versión anterior.

**Actualizar el sistema desde el BANTER o la TCA.** El BANTER (INS.03) y la TCA (INS.05) están relacionados con módulos del sistema. Al cargar una versión nueva de su documento de Word, la casilla *Actualizar el sistema con este documento al guardar* aplica los cambios en el mismo paso. También se puede hacer después con el botón *Actualizar el sistema desde esta versión*, en *Documento vigente*.

| Instrumento | Qué actualiza |
|---|---|
| BANTER (INS.03) | El árbol serie › subserie › unidad documental con sus definiciones. Las unidades cuya clasificación sigue en propuesta se vuelven a ubicar; las validadas no se mueven. Los términos que ya no están se desactivan |
| TCA (INS.05) | El acceso de cada serie, subserie o unidad documental. Las unidades de lo clasificado pasan a versión pública; las que dejan de estarlo vuelven a verse completas. Las marcas y excepciones del equipo se respetan |

Control: el sistema lee la tabla del documento por sus encabezados (No · Serie · Subserie · Unidad · Definición para el BANTER; No · Serie · Subserie o unidad · Clasificación para la TCA). Si una fila no corresponde a un término del BANTER, el mensaje la señala. Cargue primero el BANTER y después la TCA.

**Buscar.** La lista filtra por código, nombre o norma, por tipo y por estado.

**Derogar o archivar.** En la ficha del instrumento, *Derogar* lo deja en el historial como no vigente; *Archivar* lo quita de la lista principal (se consulta en *Ver archivados*). Ninguna de las dos borra el instrumento ni sus versiones.

**Revisión periódica.** La lista avisa cuántos instrumentos tienen la revisión vencida y los marca como *Vencida*. Revise cada uno con el equipo, cargue la versión nueva si hay cambios y actualice la fecha de la próxima revisión en *Editar datos*.

### 6.4 Importar una matriz {#importar}

1. Haga un respaldo (6.6).
2. Abra *Importar matriz* y elija el archivo de Excel: la matriz del equipo (hojas FONDO, SERIE y UNIDAD DOCUMENTAL) o la plantilla única de carga.
3. Deje *Subsección* en *Detectar automáticamente*, salvo que la matriz sea de una sola subsección y quiera indicarla.
4. Deje marcada *Reemplazar la descripción existente de esa subsección* para cargar un corte nuevo.
5. Pulse *Importar*.

Resultado: el informe muestra las unidades cargadas por subsección y los hallazgos por prioridad. Cada fila va a la subsección de la matriz de la que viene, a la serie del BANTER que corresponde a su título y a su caja en la estantería. La TCA se aplica al final.

Control: la importación reemplaza solo las subsecciones que trae el archivo. Las cajas verificadas en sitio no se mueven. Los hallazgos se atienden en *Calidad de datos*.

**Plantilla única de carga.** Para descripciones nuevas, descargue la plantilla desde *Importar matriz*. Tiene una fila por unidad, listas desplegables y una hoja de instrucciones.

### 6.5 Exportes {#exportes}

| Exporte | Contenido |
|---|---|
| FUID | Inventario documental en Excel con bloque de firmas, completo o por subsección |
| CCD | Cuadro de clasificación por nombres: fondo, sección, subsección, serie y subserie |
| TCA | Tabla del equipo con el conteo de unidades por fila, resumen por serie y lista de unidades en versión pública |
| BANTER | Árbol del equipo con las columnas del instructivo y los demás términos |
| EAD 2002 | Descripción del fondo completo, versión pública |
| CSV para ICA-AtoM | Para una eventual migración a AtoM |
| Catálogo público | Archivo HTML con buscador que funciona sin servidor, solo con registros públicos |
| JSON completo | Formato `sgd-acervo/1`, para migrar a otro motor de base de datos |

En *Exportes*, elija el instrumento y, si aplica, el fondo o la subsección, y pulse el botón de descarga. Cada exporte queda en la bitácora.

### 6.6 Respaldos {#respaldos}

**Destino.** En *Destino*, escriba la carpeta del disco externo (por ejemplo `E:\RESPALDOS_ACERVO`) y el número de respaldos a conservar. Pulse *Guardar destino*.

> En el servidor del Centro de Historia las unidades C: y D: están en el mismo disco físico. Un respaldo en D: no protege contra la falla de ese disco: use siempre un medio externo.

**Crear un respaldo.** Pulse *Crear respaldo ahora*. El archivo `.zip` contiene la base de datos, los archivos digitales y un manifiesto con la huella de cada pieza. El servidor crea además un respaldo diario a las 6:00 p. m.

**Verificar.** En la lista, pulse *Verificar* para comprobar que un respaldo está íntegro.

**Probar la restauración.** Elija el respaldo (o *Crear uno nuevo ahora*) y la ronda, y pulse *Probar restauración*. El sistema restaura en una carpeta aparte y revisa la integridad, los conteos, los archivos, la cadena de la bitácora y una muestra de unidades, sin tocar los datos en uso. El proyecto pide la ronda 1 durante la ejecución y la ronda 2 al cierre; después, una prueba cada seis meses.

**Restaurar.** Elija el respaldo de la lista o un `.zip` de otro medio, escriba `RESTAURAR` y pulse *Restaurar*. Antes de reemplazar los datos, el sistema guarda una copia del estado actual.

### 6.7 Bitácora {#bitacora}

*Bitácora* lista las acciones del sistema: ingresos, ediciones, importaciones, exportes, respaldos, cambios de usuarios, instrumentos y marcas de acceso. Filtre por acción o por usuario y pulse *Filtrar*.

Pulse *Verificar la cadena*. Cada evento guarda la huella del anterior; si alguien alteró o borró eventos directamente en la base de datos, la verificación lo detecta.

### 6.8 Eliminar una descripción {#eliminar}

En la ficha, *Eliminar descripción* borra la descripción si no tiene descripciones dependientes. La eliminación queda en la bitácora con el código y el título. Prefiera corregir o cambiar el estado antes que eliminar.

### 6.9 Registrar o editar una caja {#cajas}

1. En *Verificación en sitio*, pulse *registrar caja aquí* en un lugar vacío, o en la página de una caja pulse *Editar caja*.
2. Complete el cuerpo, el entrepaño, la posición, el número y la subsección, y guarde.

Resultado: la caja queda verificada en ese lugar y una nueva importación no la mueve.

### 6.10 Documentación técnica {#documentacion}

*Documentación* contiene, además del análisis y el marco normativo, la arquitectura, la instalación y operación, el diccionario de datos, el registro de pruebas y el componente tecnológico del PGD.

### 6.11 Recuperar la contraseña {#recuperar-clave}

1. En el propio servidor, abra `http://127.0.0.1:8000/ingresar/` y pulse *¿Olvidó la contraseña?*.
2. Pulse *Generar el código*. El sistema escribe un código de un solo uso en `instancia\RECUPERAR_CLAVE.txt`.
3. Abra ese archivo, copie el código, elija su cuenta, escriba la contraseña nueva dos veces y pulse *Restablecer la contraseña*.

Control: la página solo funciona en el servidor, el código vence a los 15 minutos y se anula tras 5 intentos fallidos. Cada paso queda en la bitácora.

## 7. Situaciones frecuentes {#situaciones}

| Situación | Qué hacer |
|---|---|
| El equipo entrega un corte nuevo de la matriz | Respaldo, *Importar matriz* con *Reemplazar* marcado, revisión del informe y de *Calidad de datos* |
| El equipo publica una versión nueva del BANTER o de la TCA | Cargar la versión en el instrumento y pulsar *Actualizar el sistema desde esta versión* (primero el BANTER) |
| Muchas unidades en *Documentos sin serie asignada* | Pedir al equipo las categorías que faltan en el BANTER y actualizarlo |
| Una persona deja el proyecto | Desactivar su cuenta |
| Una persona olvidó su contraseña | *Usuarios* › *Cambiar contraseña* |
| La consulta libre no debe estar disponible | Desmarcar *Consulta libre sin cuenta* en *Institución y acceso* |
| Se necesita cambiar colores, luces o IA | Solicitarlo al desarrollador |
| La verificación de la bitácora falla | No restaurar ni editar; informar al desarrollador y conservar el último respaldo íntegro |

## 8. Términos {#terminos}

| Término | Definición |
|---|---|
| Corte | Entrega del equipo con la matriz y los instrumentos a una fecha |
| Instrumento archivístico | Documento técnico del archivo: instructivo, cuadro, tabla, inventario, plan |
| Versión vigente | La versión del instrumento que el sistema y el equipo usan |
| Derogar | Dejar un instrumento sin vigencia, conservado en el historial |
| Huella SHA-256 | Código que identifica el contenido exacto de un archivo; cambia si el archivo cambia |
| Prueba de restauración | Restauración de un respaldo en una carpeta aparte para comprobar que sirve |

## 9. Control de cambios {#cambios}

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 2026-12-13 | Primera versión, para SGD Acervo 2.0.0 |
