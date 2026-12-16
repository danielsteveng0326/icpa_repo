# MAN-02 · Manual del descriptor

| Código | Versión | Fecha | Rol | Sistema |
|---|---|---|---|---|
| MAN-02 | 1.3 | 2026-12-16 | Descriptor | Cántaro 2.1.1 |

Elaboró: James Mosquera Rentería. Aplica al equipo del Archivo Histórico del Instituto de Cultura de El Carmen de Viboral.

## 1. Objetivo {#objetivo}

Establecer cómo el descriptor registra, corrige y controla la descripción del acervo en el sistema, de acuerdo con la norma ISAD(G) y con las decisiones del equipo de archivo.

## 2. Alcance {#alcance}

Cubre el registro, la corrección y el cambio de caja de los documentos, los estados y las consultas en sala, los objetos digitales, la calidad de datos, los datos sensibles y la versión pública, la validación del cuadro de clasificación, el recorrido digital, el BANTER, las listas controladas y los rótulos de caja. Las preguntas frecuentes (7.1) explican cómo se hace en el sistema lo que antes se hacía en la matriz de Excel. La consulta (búsqueda, índices, fichas) está en el manual MAN-01. La importación, los respaldos, los usuarios y los instrumentos los maneja el administrador (MAN-03).

## 3. Responsabilidades del descriptor {#responsabilidades}

- Describir y corregir las unidades contra el documento original.
- Resolver las observaciones de calidad de datos y registrar la corrección.
- Marcar los datos sensibles y justificar las excepciones a la tabla de control de acceso.
- Registrar la salida y la devolución de cada documento consultado.
- Verificar en la sala la ubicación de las cajas.
- Usar solo su propia cuenta: la bitácora y la ficha registran quién hizo cada cambio.

## 4. Ingreso y cierre de sesión {#ingreso}

1. Al abrir el sistema aparece la bienvenida. Escriba su usuario y su contraseña en *Equipo del archivo* y pulse *Ingresar*. Desde cualquier otra página, use *Ingresar (equipo del archivo)*, al pie de la barra lateral.
2. El sistema abre el inicio con su sesión.
3. Al terminar, pulse *Cerrar sesión*, al pie de la barra lateral. El sistema vuelve a la bienvenida.

Control: tras cinco intentos fallidos el ingreso se bloquea diez minutos en ese equipo. La contraseña olvidada la cambia el administrador en *Usuarios*.

## 5. Mapa del menú {#mapa}

| Opción | Para qué sirve | Sección |
|---|---|---|
| *Manual* | Abre este manual en la sección de la página actual | — |
| *Inicio*, *Buscar*, *Cuadro de clasificación*, *Índices*, *Mi lista*, *Estantería* | Consulta del acervo | MAN-01 |
| *Cuadro de clasificación* › una serie | *Agregar documento a esta serie* | [6.1](#describir) |
| *Estantería* › una caja | Agregar documentos a la caja y moverlos a otra caja o legajo | [6.1](#describir) |
| *Calidad de datos* | Observaciones de la importación por registro | [6.6](#calidad) |
| *Recorrido digital* | Confirmar en la sala dónde está cada caja | [6.8](#verificacion) |
| *BANTER* | Árbol de series, subseries y unidades documentales del equipo | [6.9](#banter) |
| *Instrumentos archivísticos* | Instructivos y tablas del equipo, con sus versiones | [6.10](#instrumentos) |
| *Listas controladas* | Valores de soporte y tipo de escritura | [6.11](#listas) |
| *Rótulos de caja* | Rótulos con código QR para el frente de las cajas | [6.12](#rotulos) |

## 6. Procedimientos

### 6.1 Registrar, corregir y mover documentos {#describir}

Cada documento es una ficha. Se llena lo propio del documento; el código, la ubicación y los demás datos que salen de otra parte los pone el sistema (7.1).

**Registrar un documento.**

1. En *Estantería*, abra la caja del documento y pulse *Agregar documento a esta caja*. También puede abrir la serie o la subserie en *Cuadro de clasificación* y pulsar *Agregar documento a esta serie*.
2. Revise lo que trae el formulario: la *Unidad superior* (la serie o la subserie; cada opción dice su subsección, por ejemplo «Serie · SUMARIOS (MIS)»), la *Caja* y el *Legajo*. Si la caja ya tenía documentos, trae la serie y el legajo del último.
3. Complete los campos por áreas ISAD(G). Reglas de digitación:

| Campo | Regla |
|---|---|
| Fechas | AAAA-MM-DD, AAAA-MM o AAAA. Si dedujo la fecha, marque «fecha deducida» y explíquelo en la nota del archivero (obligatoria) |
| Fecha final | Vacía: el sistema pone la inicial y la marca como copiada |
| Folios | Folio inicial y final con su cara (R o V). Sin cara se entiende recto. El número de folios se calcula |
| Personas | Una por línea: `Apellidos, Nombres (Cargo/rol)` |
| Lugares | Una ruta por línea, de lo general a lo particular: `El Carmen de Viboral/ La Chapa/ Santo Domingo` |
| Unidad documental (tipo) | El tipo del BANTER del equipo, por ejemplo *BOLETAS DE CAPTURA* |
| Caja | Una caja de la subsección de la serie. Si la caja no existe, la registra el administrador |
| Código de referencia | Lo asigna el sistema; no se escribe |

4. Pulse *Guardar descripción*, o *Guardar y registrar otro* para seguir con el documento siguiente.

Resultado: el sistema asigna el código de referencia, registra quién describió la unidad y aplica la tabla de control de acceso del equipo. Si la serie está clasificada, la unidad queda en versión pública y un mensaje lo avisa (6.5).

**Registrar varios documentos seguidos.** *Guardar y registrar otro* guarda y abre el formulario del siguiente documento con la serie, la caja, el legajo, el productor, el tipo documental, el soporte y los demás datos generales del anterior. El título, las fechas, los folios, las personas, los lugares, los temas y el contenido van vacíos. En la ficha de un documento, *Registrar otro como este* hace lo mismo.

**Corregir o completar un dato.** En la ficha, pulse *Editar descripción*, cambie el campo y pulse *Guardar descripción*. Solo cambia ese documento.

**Cambiar de serie.** En *Editar descripción*, elija la nueva *Unidad superior* y guarde. La tabla de control de acceso se aplica con la serie nueva. Dentro de la misma subsección el código no cambia. Después valide la rama (6.7).

**Cambiar de caja o de legajo.**

- Un documento: en *Editar descripción*, cambie *Caja* o *Legajo* y guarde.
- Varios documentos: en la página de la caja de origen, marque los documentos (la casilla del encabezado los marca todos), elija la *Caja de destino* y, si cambia, el *Legajo de destino*, y pulse *Mover los marcados*.

Resultado: cada documento recibe su código nuevo y toma el siguiente número libre del legajo de destino; los demás documentos no se renumeran (decisión 8.1). El código anterior queda en la ficha y en la bitácora, y la búsqueda lo sigue encontrando (P12). Solo se ofrecen cajas de la misma subsección.

Control: cada cambio queda en la bitácora con el usuario, la fecha y los valores anteriores. La ficha muestra quién describió la unidad y quién la editó por última vez.

### 6.2 Cambiar el estado de un documento {#estados}

En la ficha, panel *Estado*, elija el estado (*Disponible en estantería*, *En consulta / préstamo*, *En restauración o digitalización*, *No localizado*) y pulse *Cambiar*. El color de la caja en la estantería cambia con el estado.

### 6.3 Registrar una consulta en sala o un préstamo {#consultas}

1. En la ficha, abra *Registrar consulta en sala o préstamo*.
2. Escriba el nombre de quien consulta y el propósito.
3. Pulse *Registrar salida*. El documento pasa a «En consulta».
4. Cuando el documento regrese, pulse *Registrar devolución* en la misma ficha.

### 6.4 Agregar objetos digitales {#objetos}

En la ficha, sección *Archivos digitales*, elija la imagen o el PDF y pulse *Agregar archivo*. La ficha muestra la miniatura y el visor. En una unidad en versión pública, la consulta libre no ve los archivos digitales.

### 6.5 Datos sensibles y versión pública {#sensibles}

La unidad en **versión pública** se describe en la consulta libre sin nombres de personas ni contenido detallado, y no se encuentra buscando esos nombres sin sesión. La marca tiene tres orígenes:

| Origen | Quién la pone | Cómo se quita |
|---|---|---|
| Archivista | El descriptor, con motivo | *Quitar la marca* |
| TCA | El sistema, para las series y subseries que la tabla de control de acceso (INS.05) clasifica | *Hacer una excepción a la TCA*, con motivo |
| Excepción | El descriptor, al quitar una marca de la TCA | Marcando de nuevo la unidad |

**Marcar una unidad.**

1. En la ficha, abra *Datos sensibles*.
2. Escriba el motivo (menor de edad, delito sexual, salud…) y pulse *Marcar como sensible*.

**Hacer una excepción a la TCA.**

1. En la ficha de una unidad marcada por la TCA, abra *Datos sensibles*.
2. Escriba el motivo de la excepción (por ejemplo, el documento no nombra personas) y pulse *Hacer una excepción a la TCA*.

Resultado: la unidad se ve completa en el catálogo. La TCA ya no vuelve a marcarla aunque se cargue de nuevo.

Control: el sistema sugiere posibles datos sensibles por palabras clave en *Calidad de datos*, pero no marca unidades por su cuenta. Marcas y excepciones quedan en la bitácora.

### 6.6 Revisar la calidad de los datos {#calidad}

1. Abra *Calidad de datos*. La parte superior resume los hallazgos de la última importación; la lista muestra los registros con observaciones.
2. Abra el registro, compare con el documento original y pulse *Corregir* para editarlo.
3. Cuando la observación quede atendida, pulse *Marcar resuelta*.

| Observación | Qué revisar |
|---|---|
| Fecha imposible o fuera de rango | La fecha en el original; la observación trae una sugerencia por contexto |
| Folios inconsistentes | El rango y el volumen |
| UBICACIÓN en un estante que no existe | La digitación de la matriz; ubique la caja en el recorrido digital |
| Unidad sin categoría del BANTER | La serie correcta; si es un tipo nuevo, informe al equipo para ampliar el BANTER |
| Línea con varias personas | Separe una persona por línea |
| Posibles datos sensibles | Decida si marca la unidad (6.5) |

Control: nada se corrige en silencio. La ficha muestra al equipo los valores originales de lo que el sistema normalizó.

### 6.7 Validar el cuadro de clasificación {#cuadro}

Las series y subseries salen del banco terminológico del equipo (INS.03) y cada unidad se asigna por su título. La asignación queda como propuesta hasta que el equipo la valida (P06 a P08).

1. En *Cuadro de clasificación*, abra la serie o la subsección.
2. Revise las unidades. Para mover una unidad a otra serie, edítela y cambie la unidad superior.
3. Cuando la rama esté conforme, pulse *Validar esta rama*.

Resultado: las unidades validadas ya no se mueven cuando el BANTER se actualiza. Las que quedan en *Documentos sin serie asignada (revisar)* necesitan una categoría nueva en el BANTER o una ubicación manual.

### 6.8 Verificar la estantería en sitio {#verificacion}

Se hace en la sala, con un portátil o una tableta, en *Recorrido digital*.

1. **Estante.** Revise el número del estante en la signatura, cómo lo nombran los códigos viejos de la matriz y el lado del cuerpo 1. Si algo no coincide, corríjalo y pulse *Guardar estante*.
2. **Cuerpos.** Cada cuerpo aparece como una cuadrícula de entrepaños y posiciones con la caja que espera el sistema. Donde encuentre otra caja, elíjala en el selector; donde no haya caja, elija «— vacío —».
3. Marque *Revisé este cuerpo completo* en cada cuerpo revisado y pulse *Guardar lo encontrado*.

Resultado:

- las cajas confirmadas o movidas quedan **verificadas** y una nueva importación ya no las mueve;
- una caja que no apareció en un cuerpo revisado queda **sin ubicar** y se lista al pie de la página hasta que alguien la ubique;
- cada cambio queda en la bitácora con la signatura anterior y la nueva.

Para trabajar en papel, pulse *Imprimir hoja*.

### 6.9 BANTER {#banter}

*BANTER* muestra el árbol del equipo (serie › subserie › unidad documental) con su definición, el acceso según la TCA y el número de unidades de cada término. El árbol se actualiza desde el instructivo INS.03 (lo hace el administrador).

En *Otros términos* están los productores y tipos documentales que el sistema encuentra en los datos.

1. Pulse *Proponer desde los datos* para crear términos en borrador.
2. Abra cada término con *Editar*, escriba la definición y guarde.
3. Pulse *Validar*. Un término sin definición no se valida.

### 6.10 Consultar los instrumentos archivísticos {#instrumentos}

*Instrumentos archivísticos* lista los instructivos, tablas e inventarios del equipo con su versión vigente, su estado y la fecha de la próxima revisión. El descriptor consulta y descarga las versiones; el administrador las carga.

### 6.11 Listas controladas {#listas}

*Listas controladas* amplía los valores de **soporte** y de **tipo de escritura** del formulario de descripción.

1. Pulse *Agregar valor*, escriba el valor y guarde.
2. Para retirar un valor, pulse *Desactivar*. Los valores no se borran: las unidades que ya lo usan lo conservan.

### 6.12 Rótulos de caja {#rotulos}

1. En *Rótulos de caja*, elija la subsección o un rango de cajas (por ejemplo `1-10, 12`).
2. Pulse *Preparar rótulos* y luego *Imprimir*.

Cada rótulo de media carta trae la subsección, el número de caja, la signatura, las fechas extremas, las series principales y un código QR que abre la página de la caja en la red local. Desde la página de una caja, *Imprimir rótulo* prepara solo ese.

### 6.13 Encender la caja en el estante {#estanteria}

En la ficha o en la página de la caja, *Encender en el estante* señala la caja en la vista de la sala y, si hay tira de LED instalada, en el estante físico.

### Banco terminológico y consulta de cajas {#banco}

En *BANTER*, busque por término o definición. Despliegue la serie y la subserie para leer sus definiciones y consultar documentos relacionados. El *Cuadro de clasificación* muestra la posición de cada categoría en el fondo. En *Estantería*, elija una caja y pulse *Ver descripción* para consultar fechas, productor, alcance, lugares y temas. El título abre la ficha completa según los permisos de consulta.

La ficha identifica el nivel del que provienen los datos comunes. «Sin dato registrado» indica que falta información. «Consulta completa en sala» identifica información protegida.

### Conservación y diagnóstico {#conservacion}

Consulte el diagnóstico inicial y el Sistema Integrado de Conservación publicados por el archivo. En la bienvenida, *Conoce el archivo* reúne la presentación, la valoración documental y la historia institucional cuando están disponibles.

En *Seguimiento ambiental*, pulse *Registrar medición*. Complete fecha, hora, ubicación, temperatura en grados Celsius, humedad relativa de 0 a 100 %, responsable, hallazgos, observaciones y acciones. Para rectificar una lectura use *Corregir* y explique el motivo. El historial conserva el original, el responsable y la cuenta que guardó cada cambio.

Filtre por fechas o ubicación. *Exportar a Excel* incluye todos los resultados de los filtros actuales. Marque *Incluir registros corregidos* para incorporar las versiones anteriores. Solo el equipo puede consultar las mediciones o descargarlas.

## 7. Preguntas frecuentes {#preguntas}

### 7.1 Del Excel al sistema {#excel}

En la matriz de Excel cada documento era una fila y cada columna se llenaba a mano. En el sistema cada documento es una ficha: se llena lo propio del documento y el resto lo pone el sistema. Desde que el equipo trabaja en el sistema, la matriz no se vuelve a editar: lo que antes se hacía en ella se hace aquí y, si se necesita en Excel, el administrador la exporta.

**Lo que antes se llenaba a mano en cada fila**

| Columna de la matriz | En el sistema |
|---|---|
| Código de referencia | Lo asigna el sistema al guardar, con la subsección, la caja, el legajo y el consecutivo. Si el documento cambia de caja o de legajo, recibe uno nuevo y el anterior queda en la ficha (P12) |
| Fondo, sección y subsección | Salen de la serie elegida en *Unidad superior* |
| Ubicación (depósito, estante, cara, entrepaño) | Está en la caja: se elige la caja y la ubicación sale de ella. Si la caja cambia de lugar, se corrige una sola vez |
| Número de folios | Se calcula con el folio inicial y el final |
| Fecha final igual a la inicial | Se copia de la inicial y queda marcada como copiada (P19) |
| Años para buscar y ordenar | Salen de las fechas |
| Descrito por y fecha de descripción | La cuenta que registra el documento y la fecha del día |
| Última edición | La cuenta de quien guarda cada cambio; la bitácora guarda lo que había antes |
| Índices de personas, lugares y temas | Se arman con los campos *Personas*, *Lugares* y *Temas* |
| Versión pública | La pone la tabla de control de acceso según la serie, también al registrar o al cambiar de serie un documento |
| Copiar la fila de arriba | *Guardar y registrar otro* o *Registrar otro como este* |

**¿Cómo registro un documento nuevo?** Antes: una fila nueva en la matriz.

1. *Estantería* › la caja del documento › *Agregar documento a esta caja*.
2. Revise la *Unidad superior* (la serie), la *Caja* y el *Legajo*.
3. Escriba el título, las fechas, los folios y lo demás del documento.
4. Pulse *Guardar descripción*.

**Son muchos documentos seguidos de la misma caja.** Antes: copiar la fila de arriba y cambiar lo propio.

Pulse *Guardar y registrar otro* en cada uno: el formulario siguiente trae la serie, la caja y el legajo. Para cientos de registros ya escritos en una hoja de cálculo, el administrador los carga con la plantilla única (MAN-03, 7.1).

**¿Cómo corrijo un dato?** Antes: editar la celda.

1. Busque el documento y abra su ficha.
2. Pulse *Editar descripción*, corrija y pulse *Guardar descripción*.

**¿Cómo cambio un documento de caja o de legajo?** Antes: cambiar la caja, la ubicación y el código en la fila.

- Uno: *Editar descripción* › *Caja* y *Legajo* › *Guardar descripción*.
- Varios: página de la caja › marque los documentos › *Caja de destino* (y *Legajo de destino*, si cambia) › *Mover los marcados*.

El código nuevo, la ubicación y el rastro del código anterior los pone el sistema.

**¿Cómo cambio un documento de serie?** Antes: cambiar las columnas de serie y subserie.

*Editar descripción* › *Unidad superior* › *Guardar descripción*. Luego valide la rama (6.7). Si la serie nueva está clasificada en la tabla de control de acceso, el documento pasa a versión pública; si deja de estarlo, sale de ella.

**La caja cambió de lugar en el estante. ¿Corrijo cada documento?** Antes: la ubicación de cada fila.

No. La ubicación es de la caja: corríjala una vez en *Recorrido digital* (6.8). Sus documentos, la vista de sala y el mapa de luces toman la ubicación nueva.

**¿Dónde anoto que un documento salió a consulta, préstamo o restauración?** Antes: una nota en la fila o en otra hoja.

En la ficha: *Estado* (6.2) o *Registrar consulta en sala o préstamo* (6.3). Al regresar el documento, *Registrar devolución*.

**¿Cómo marco que un documento tiene datos sensibles?** Antes: una columna de la matriz.

En la ficha, *Datos sensibles*, con el motivo (6.5).

**¿Dónde pongo la digitalización?** Antes: una carpeta aparte.

En la ficha, *Archivos digitales* › *Agregar archivo* (6.4).

**¿Cómo busco un documento, como con Ctrl+F?**

- Por palabras: *Buscar*.
- Por código, completo o una parte (también el código viejo de la matriz), o por signatura: *Buscar* › *Búsqueda avanzada* › *Por número*.
- Por caja y legajo: *Búsqueda avanzada* › *Por caja y legajo*.

**¿Cómo veo todos los documentos de una caja, como al filtrar la matriz?**

*Estantería* › pulse la caja. La página lista sus documentos por legajo y número, en el orden de la caja.

**Me equivoqué. ¿Cómo deshago un cambio?**

No hay botón de deshacer: edite de nuevo y escriba el valor correcto. Si no recuerda el anterior, el administrador lo ve en *Bitácora*, en *Valores anteriores* de esa edición. Un error grande, como una importación equivocada, se corrige restaurando el respaldo, y lo hace el administrador.

**Necesito la matriz en Excel.**

El administrador la descarga en *Exportes* › *FUID*, completa o por subsección. Para un solo documento, la ficha tiene *Exportar CSV*.

**¿Qué hace solo el administrador?**

Registrar una caja, cambiarle el número o la subsección; importar y exportar; eliminar descripciones; crear cuentas. Vea MAN-03, 7.1.

### 7.2 Situaciones frecuentes {#situaciones}

| Situación | Qué hacer |
|---|---|
| El formulario no guarda | Revise los campos marcados en rojo: fecha con formato AAAA-MM-DD, nota del archivero si la fecha es deducida, motivo si marca datos sensibles |
| «La caja N es de Judicial y la unidad superior está en Misceláneo» | Elija una caja de la subsección de la serie o cambie la serie: el código de cada documento lleva su subsección |
| Necesito una caja que no existe | Pídale al administrador que la registre (MAN-03, 6.9) |
| Al guardar, el sistema avisa que la unidad queda en versión pública | La tabla de control de acceso clasifica esa serie. Si el documento no tiene datos sensibles, haga la excepción con su motivo (6.5) |
| Una unidad quedó en una serie equivocada | Edítela y cambie la unidad superior; luego valide la rama |
| No puedo quitar la versión pública de una unidad | Es una marca de la TCA: use *Hacer una excepción a la TCA* con su motivo |
| Una caja no aparece donde dice el sistema | Regístrelo en el recorrido digital |
| Una caja aparece «sin ubicar» | Ubíquela en el recorrido digital, eligiéndola en el lugar donde está |
| Necesito importar, exportar o crear una cuenta | Solicítelo al administrador |

## 8. Términos {#terminos}

| Término | Definición |
|---|---|
| ISAD(G) | Norma internacional de descripción archivística que organiza la ficha en áreas |
| BANTER | Banco terminológico de series, subseries y unidades documentales (INS.03) |
| TCA | Tabla de control de acceso: clasifica cada serie como pública o clasificada (INS.05) |
| Versión pública | Descripción sin nombres ni contenido detallado; el documento completo se consulta en sala |
| Clasificación propuesta | Serie asignada por el sistema y pendiente de validar por el equipo |
| Verificada | Caja cuya ubicación confirmó el equipo en la sala |
| Legajo | Grupo de documentos dentro de una caja; va en el código de referencia |
| Consecutivo | Número del documento dentro de su legajo; va al final del código |
| Código anterior | El código que tenía el documento antes de cambiar de caja o de legajo; la búsqueda lo sigue encontrando |
| Bitácora | Registro encadenado de todas las acciones del sistema |

## 9. Control de cambios {#cambios}

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 2026-12-13 | Primera edición para la versión 2.0.0 |
| 1.1 | 2026-12-13 | Registrar, corregir y mover documentos (6.1); preguntas frecuentes del Excel al sistema (7.1), para la versión 2.0.4 |
| 1.2 | 2026-12-15 | Consulta, conservación y acceso a los documentos en la versión 2.1.0 |
| 1.3 | 2026-12-16 | Cántaro 2.1.1 |
