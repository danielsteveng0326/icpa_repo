# MAN-03 · Manual del administrador

| Código | Versión | Fecha | Rol | Sistema |
|---|---|---|---|---|
| MAN-03 | 1.3 | 2026-12-16 | Administrador (archivista) | Cántaro 2.1.1 |

Elaboró: James Mosquera Rentería. Aplica al Archivo Histórico del Instituto de Cultura de El Carmen de Viboral.

## 1. Objetivo {#objetivo}

Establecer cómo el administrador del archivo gestiona el sistema: cuentas y accesos, datos de la institución, instrumentos archivísticos, cargas, exportes, respaldos y bitácora.

## 2. Alcance {#alcance}

El administrador tiene las funciones del descriptor (manual MAN-02) y las de este manual. No incluye la parte técnica: apariencia técnica, luces de la estantería, IA local, geometría de estantes y cuerpos, e instalación del sistema. Esas tareas son del desarrollador (MAN-04). Las preguntas frecuentes (7.1) explican qué le toca al administrador en el paso de la matriz de Excel al sistema.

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
| Descriptor | Describir, editar, estados, consultas, objetos digitales, calidad, datos sensibles, validación del cuadro, recorrido digital, BANTER, listas y rótulos |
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
3. En *2. Documento*, elija un archivo Word, PDF, Excel, OpenDocument, XML o XHTML de hasta 25 MB. Escriba la versión, la fecha del documento, la fecha de copia si la conoce y las observaciones.
4. En *3. Relación con el sistema*, elija el módulo que identifica al documento. En *Se aplica a* puede relacionarlo con el fondo, la sección, la subsección o la serie.
5. Pulse *Registrar el instrumento con su documento*.

Resultado: el instrumento queda registrado con su versión 1. El documento queda guardado en su carpeta, con su huella SHA-256, y todo pasa a la bitácora.

Control: si el documento es un .docx del equipo, el código, el nombre y la versión que se dejen vacíos se toman de su encabezado de página («Código: INS.06», «Versión: 1»). Si lo escrito no coincide con el encabezado, el sistema lo avisa.

**Cargar una versión nueva.** Cuando el equipo actualiza el documento, por una revisión periódica o un cambio de normas:

1. Abra el instrumento y vaya a *Cargar una versión nueva*.
2. Elija el archivo. La versión se propone sola (la siguiente); escriba la fecha y los cambios frente a la versión anterior.
3. Marque *Es la versión vigente* solo si el archivista ha autorizado el cambio. Para el BANTER y la TCA, deje desmarcadas la vigencia y la actualización del sistema durante la revisión. Pulse *Cargar la versión*.

El equipo puede descargar ambas versiones desde el historial. El público solo podrá consultar la versión vigente si el administrador publica el instrumento.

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

*Importar matriz* sirve para dos cosas:

| Para | Archivo | *Reemplazar* |
|---|---|---|
| Cargar un corte completo de la matriz del equipo | La matriz (hojas FONDO, SERIE y UNIDAD DOCUMENTAL) | Marcado: borra y vuelve a crear la descripción de las subsecciones que trae el archivo |
| Agregar registros nuevos a los que ya hay | La plantilla única de carga | Desmarcado: las filas se suman y toman los consecutivos siguientes |

1. Haga un respaldo (6.6).
2. Abra *Importar matriz* y elija el archivo de Excel.
3. Deje *Subsección* en *Detectar automáticamente*, salvo que el archivo sea de una sola subsección y quiera indicarla.
4. Mantenga *Agregar registros nuevos* para alimentar el catálogo. En la plantilla escriba en C4, por ejemplo, «SUBSECCIÓN: JUDICIAL». Sustituya la fila de ejemplo por el primer registro en la fila 11.
5. Pulse *Revisar Excel*. Revise subsección, caja, legajo, fechas y avisos. Marque solo las filas nuevas y pulse *Confirmar y agregar las filas marcadas*. Las coincidencias, los errores y los conflictos quedan excluidos.
6. La revisión vence en 30 minutos. Si dejó filas nuevas sin marcar, puede retomar el mismo archivo. Las filas confirmadas quedan bloqueadas incluso si se ha editado la ficha. Corrija los errores en el Excel y vuelva a revisarlo. La aplicación verifica el respaldo y vuelve a comprobar la selección antes de guardar.
7. Solo para un corte completo autorizado, abra *Operación avanzada*, marque *Reemplazar*, revise las subsecciones y escriba `REEMPLAZAR` al confirmar. La sustitución elimina las descripciones de esas subsecciones.

Resultado: el informe muestra las unidades cargadas por subsección y los hallazgos por prioridad. Cada fila va a la subsección de la matriz de la que viene, a la serie del BANTER que corresponde a su título y a su caja en la estantería. La TCA se aplica al final.

Control:

- La importación solo toca las subsecciones que trae el archivo. Las cajas verificadas en sitio no se mueven.
- Si una subsección que se va a reemplazar tiene trabajo hecho en el sistema, la importación se detiene sin cambiar nada y dice cuántas unidades se perderían y por qué. Cuenta como trabajo hecho en el sistema: las ediciones, los registros nuevos, los archivos digitales, las consultas y los préstamos, las marcas y excepciones de datos sensibles, las ramas validadas y los estados. Qué hacer en ese caso: 7.1.
- Las filas ya importadas del mismo archivo no se agregan de nuevo. Si el sistema reconoce una carga completa anterior, bloquea el archivo entero.
- Los hallazgos se atienden en *Calidad de datos*.

**Plantilla única de carga.** Descárguela desde *Importar matriz*. Tiene una fila por unidad, listas desplegables y una hoja de instrucciones. No lleva columna de serie: el sistema propone la serie con el BANTER según el título, y el equipo la valida en el cuadro.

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

*Bitácora* lista las acciones del sistema: ingresos, ediciones, importaciones, exportes, respaldos, cambios de usuarios, instrumentos y marcas de acceso. Filtre por acción o por usuario y pulse *Filtrar*. En cada edición, *Valores anteriores* muestra lo que había antes del cambio: con eso se deshace un cambio a mano, editando de nuevo la ficha.

Pulse *Verificar la cadena*. Cada evento guarda la huella del anterior; si alguien alteró o borró eventos directamente en la base de datos, la verificación lo detecta.

### 6.8 Eliminar una descripción {#eliminar}

En la ficha, *Eliminar descripción* borra la descripción si no tiene descripciones dependientes. La eliminación queda en la bitácora con el código y el título. Prefiera corregir, mover o cambiar el estado antes que eliminar. Se elimina, por ejemplo, un registro duplicado por error.

### 6.9 Registrar o editar una caja {#cajas}

**Registrar una caja.**

1. En *Recorrido digital*, pulse *registrar caja aquí* en el lugar vacío donde está la caja.
2. Complete el número y la subsección, y guarde.

Resultado: la caja queda verificada en ese lugar y una nueva importación no la mueve. Los descriptores ya pueden agregarle documentos.

**Cambiar una caja de lugar.** En *Recorrido digital* (MAN-02, 6.8), o en la página de la caja con *Editar caja* › cuerpo, entrepaño y posición. Sus documentos, la vista de sala y el mapa de luces toman el lugar nuevo.

**Cambiar el número de una caja.**

1. En la página de la caja, pulse *Editar caja*.
2. Cambie el *Número* y guarde.

Resultado: los documentos de la caja reciben el código con el número nuevo y conservan su legajo y su consecutivo. El código anterior queda en cada ficha y en la bitácora (P12). Imprima de nuevo el rótulo de la caja.

Control: la subsección de una caja que tiene documentos no se cambia: primero se mueven sus documentos a una caja de su subsección (MAN-02, 6.1). Dos cajas de la misma subsección no pueden tener el mismo número.

### 6.10 Documentación técnica {#documentacion}

*Documentación* contiene, además del análisis y el marco normativo, la arquitectura, la instalación y operación, el diccionario de datos, el registro de pruebas y el componente tecnológico del PGD.

### 6.11 Recuperar la contraseña {#recuperar-clave}

1. En el propio servidor, abra `http://127.0.0.1:8000/ingresar/` y pulse *¿Olvidó la contraseña?*.
2. Pulse *Generar el código*. El sistema escribe un código de un solo uso en `instancia\RECUPERAR_CLAVE.txt`.
3. Abra ese archivo, copie el código, elija su cuenta, escriba la contraseña nueva dos veces y pulse *Restablecer la contraseña*.

Control: la página solo funciona en el servidor, el código vence a los 15 minutos y se anula tras 5 intentos fallidos. Cada paso queda en la bitácora.

### Banco terminológico y consulta de cajas {#banco}

En *BANTER*, busque por término o definición. Despliegue la serie y la subserie para leer sus definiciones y consultar documentos relacionados. El *Cuadro de clasificación* muestra la posición de cada categoría en el fondo. En *Estantería*, elija una caja y pulse *Ver descripción* para consultar fechas, productor, alcance, lugares y temas. El título abre la ficha completa según los permisos de consulta.

La ficha identifica el nivel del que provienen los datos comunes. «Sin dato registrado» indica que falta información. «Consulta completa en sala» identifica información protegida.

### Conservación y diagnóstico {#conservacion}

Consulte el diagnóstico inicial y el Sistema Integrado de Conservación publicados por el archivo. En la bienvenida, *Conoce el archivo* reúne la presentación, la valoración documental y la historia institucional cuando están disponibles.

En *Seguimiento ambiental*, pulse *Registrar medición*. Complete fecha, hora, ubicación, temperatura en grados Celsius, humedad relativa de 0 a 100 %, responsable, hallazgos, observaciones y acciones. Para rectificar una lectura use *Corregir* y explique el motivo. El historial conserva el original, el responsable y la cuenta que guardó cada cambio.

Filtre por fechas o ubicación. *Exportar a Excel* incluye todos los resultados de los filtros actuales. Marque *Incluir registros corregidos* para incorporar las versiones anteriores. Solo el equipo puede consultar las mediciones o descargarlas.

### Equivalencias de índices {#equivalencias}

En *Índices → Equivalencias*, revise cada sugerencia, seleccione el tipo y confirme la variante y la forma autorizada. Para «Junta caminos» puede aprobar «Junta de Caminos». En entidades, limítese a instituciones del índice de personas. El índice reúne los documentos de ambas formas y cuenta una sola vez cada unidad. *Retirar* separa la variante. El texto original permanece en la ficha.

### Publicación y originales

Edite la presentación en *Institución y acceso*. En *Instrumentos archivísticos*, abra *Documentos pendientes de incorporar* y elija el módulo correspondiente. Registre el documento principal y la fecha de copia si la conoce. Para varios formatos de la misma versión, abra *Agregar original o fechar la copia*. Para completar solo la fecha del principal, deje vacío el archivo. La fecha del documento, la de copia y la de carga son independientes.

La publicación habilita la descarga de todos los originales de la versión vigente. Revise su contenido antes de marcar la visibilidad pública. Para mostrar la historia, valoración, diagnóstico o SIC, seleccione el módulo correspondiente y marque el estado vigente. En *Revisión del BANTER y la TCA* consulte las diferencias del corte de diciembre. Valide las rutas y permisos antes de cambiar las versiones activas. Los documentos nuevos del BANTER y la TCA se ofrecen inicialmente para el historial.

## 7. Preguntas frecuentes {#preguntas}

### 7.1 Del Excel al sistema {#excel}

Lo que hace el descriptor (registrar, corregir y mover documentos, cambiar de serie, buscar) está en MAN-02, 7.1. El administrador también puede hacerlo. Aquí van los casos del administrador.

**¿Desde cuándo se deja de editar la matriz de Excel?**

Desde el día en que el equipo empiece a describir en el sistema; la fecha la decide el equipo.

1. Cargue el último corte de la matriz con *Reemplazar* marcado (6.4).
2. Desde ese día, todo cambio se hace en el sistema.

Mientras el equipo siga describiendo en la matriz, cada corte nuevo reemplaza la subsección. Si alguien ya trabajó en esa subsección dentro del sistema, la importación se detiene y avisa.

**¿Cómo cargo muchos registros nuevos de una vez?** Antes: pegar filas al final de la matriz.

1. Descargue la plantilla única desde *Importar matriz* y llene una fila por documento.
2. Haga un respaldo.
3. Pulse *Revisar Excel*, marque las filas nuevas y confirme la incorporación.
4. Revise el informe y *Calidad de datos*, y valide las series en el cuadro de clasificación.

**El equipo trae un corte nuevo de la matriz.**

1. Haga un respaldo.
2. Importe la matriz con *Reemplazar* marcado.
3. Si la importación se detiene porque hay trabajo hecho en el sistema, no se cambió nada. Hay dos caminos:
    - Cargar solo lo nuevo: copie las filas nuevas a la plantilla única e impórtela con *Reemplazar* desmarcado.
    - Reemplazar de todos modos, si el equipo lo decide: marque también *Reemplazar aunque se pierda ese trabajo*. La bitácora guarda el resumen de lo reemplazado y el respaldo conserva el estado anterior.

**¿Cómo registro una caja nueva?** Antes: un número nuevo en la columna de caja.

En *Recorrido digital*, *registrar caja aquí* en el lugar vacío (6.9). Después los descriptores le agregan documentos con *Agregar documento a esta caja*.

**¿Cómo cambio el número de una caja?** Antes: cambiar la caja y el código en cada fila.

*Editar caja* › *Número* › guardar (6.9). Los códigos de sus documentos se actualizan solos y conservan el anterior.

**¿Cómo borro un registro?** Antes: borrar la fila.

En la ficha, *Eliminar descripción* (6.8). Queda en la bitácora con el código y el título.

**Necesito entregar la matriz en Excel.**

*Exportes* › *FUID*, completo o por subsección (6.5). Para otros sistemas, *CSV para ICA-AtoM* o *JSON completo*.

**Importé un archivo equivocado.**

La importación no se deshace con un botón. Restaure el respaldo que hizo antes de importar (6.6).

### 7.2 Situaciones frecuentes {#situaciones}

| Situación | Qué hacer |
|---|---|
| El equipo entrega un corte nuevo de la matriz | Respaldo, *Importar matriz* con *Reemplazar* marcado, revisión del informe y de *Calidad de datos*. Si se detiene por el trabajo hecho en el sistema, vea 7.1 |
| «Este mismo archivo ya se importó» | Es el mismo archivo: agregarlo otra vez duplicaría los registros |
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
| Trabajo hecho en el sistema | Lo que el equipo cambió o agregó en el sistema y no está en ninguna matriz; reemplazar una subsección lo borraría |

## 9. Control de cambios {#cambios}

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 2026-12-13 | Primera edición para la versión 2.0.0 |
| 1.1 | 2026-12-13 | Importar sin perder el trabajo hecho en el sistema (6.4), cajas (6.9) y preguntas frecuentes del Excel al sistema (7.1), para la versión 2.0.4 |
| 1.2 | 2026-12-15 | Consulta, conservación y acceso a los documentos en la versión 2.1.0 |
| 1.3 | 2026-12-16 | Cántaro 2.1.1 |
