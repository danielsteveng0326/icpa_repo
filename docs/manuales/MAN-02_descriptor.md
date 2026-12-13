# MAN-02 · Manual del descriptor

| Código | Versión | Fecha | Rol | Sistema |
|---|---|---|---|---|
| MAN-02 | 1.0 | 2026-12-13 | Descriptor | SGD Acervo 2.0.0 |

Elaboró: James Mosquera Rentería. Aplica al equipo del Archivo Histórico del Instituto de Cultura de El Carmen de Viboral.

## 1. Objetivo {#objetivo}

Establecer cómo el descriptor registra, corrige y controla la descripción del acervo en el sistema, de acuerdo con la norma ISAD(G) y con las decisiones del equipo de archivo.

## 2. Alcance {#alcance}

Cubre la descripción de unidades, los estados y las consultas en sala, los objetos digitales, la calidad de datos, los datos sensibles y la versión pública, la validación del cuadro de clasificación, la verificación en sitio, el BANTER, las listas controladas y los rótulos de caja. La consulta (búsqueda, índices, fichas) está en el manual MAN-01. La importación, los respaldos, los usuarios y los instrumentos los maneja el administrador (MAN-03).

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
| *Calidad de datos* | Observaciones de la importación por registro | [6.6](#calidad) |
| *Verificación en sitio* | Confirmar en la sala dónde está cada caja | [6.8](#verificacion) |
| *BANTER* | Árbol de series, subseries y unidades documentales del equipo | [6.9](#banter) |
| *Instrumentos archivísticos* | Instructivos y tablas del equipo, con sus versiones | [6.10](#instrumentos) |
| *Listas controladas* | Valores de soporte y tipo de escritura | [6.11](#listas) |
| *Rótulos de caja* | Rótulos con código QR para el frente de las cajas | [6.12](#rotulos) |

## 6. Procedimientos

### 6.1 Crear o editar una descripción {#describir}

1. Abra la ficha de la unidad y pulse *Editar descripción*. Para una unidad nueva, abra la serie en el cuadro de clasificación y pulse *Agregar descripción dependiente*.
2. Complete los campos por áreas ISAD(G). Reglas de digitación:

| Campo | Regla |
|---|---|
| Fechas | AAAA-MM-DD, AAAA-MM o AAAA. Si dedujo la fecha, marque «fecha deducida» y explíquelo en la nota del archivero (obligatoria) |
| Fecha final | Vacía: el sistema pone la inicial y la marca como copiada |
| Folios | Folio inicial y final con su cara (R o V). Sin cara se entiende recto. El número de folios se calcula |
| Personas | Una por línea: `Apellidos, Nombres (Cargo/rol)` |
| Lugares | Una ruta por línea, de lo general a lo particular: `El Carmen de Viboral/ La Chapa/ Santo Domingo` |
| Unidad documental (tipo) | El tipo del BANTER del equipo, por ejemplo *BOLETAS DE CAPTURA* |
| Código de referencia | Lo asigna el sistema; no se escribe |

3. Pulse *Guardar*.

Resultado: la ficha registra quién describió la unidad y quién la editó por última vez. Si cambió la caja o el legajo, el sistema asigna un código de referencia nuevo y guarda el anterior.

Control: cada cambio queda en la bitácora con el usuario, la fecha y los campos modificados.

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
| UBICACIÓN en un estante que no existe | La digitación de la matriz; ubique la caja en la verificación en sitio |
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

Se hace en la sala, con un portátil o una tableta, en *Verificación en sitio*.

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

## 7. Situaciones frecuentes {#situaciones}

| Situación | Qué hacer |
|---|---|
| El formulario no guarda | Revise los campos marcados en rojo: fecha con formato AAAA-MM-DD, nota del archivero si la fecha es deducida, motivo si marca datos sensibles |
| Una unidad quedó en una serie equivocada | Edítela y cambie la unidad superior; luego valide la rama |
| No puedo quitar la versión pública de una unidad | Es una marca de la TCA: use *Hacer una excepción a la TCA* con su motivo |
| Una caja no aparece donde dice el sistema | Regístrelo en la verificación en sitio |
| Una caja aparece «sin ubicar» | Ubíquela en la verificación en sitio, eligiéndola en el lugar donde está |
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
| Bitácora | Registro encadenado de todas las acciones del sistema |

## 9. Control de cambios {#cambios}

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 2026-12-13 | Primera versión, para SGD Acervo 2.0.0 |
