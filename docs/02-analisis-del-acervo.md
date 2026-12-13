# Análisis del acervo

Este documento explica qué contiene la base de datos, qué valor tiene y qué tan confiable es hoy. La primera parte es un análisis escrito a partir de la matriz del Fondo Alcaldía entregada el 6 de noviembre de 2026; la segunda, al final, son indicadores que el sistema recalcula en vivo cada vez que se abre esta página.

## Qué se analizó

La matriz en Excel *Cuadro de Clasificación Documental, Fondo Alcaldía* tiene tres hojas con la estructura de descripción ISAD(G) usada por el proyecto:

| Hoja | Contenido encontrado |
|---|---|
| FONDO | Un registro: Fondo Alcaldía, 1828–1970, 7 metros lineales, Papel, productor Alcaldía Municipal. El encabezado de la hoja dice «FONDO JUZGADO» por error de plantilla. |
| SERIE | Encabezados sin descripciones. |
| UNIDAD DOCUMENTAL | 1.667 unidades documentales descritas, con 25 filas vacías de color café que separan las cajas. |

A pesar del nombre del archivo, la matriz no es aún un Cuadro de Clasificación: es una descripción a nivel de unidad documental. El sistema **propone** el cuadro a partir de esos datos (ver más abajo) para que el equipo de archivística lo valide.

### Actualización del equipo (matriz del 2026-11-23)

El líder del proyecto envió una versión nueva de la matriz, cargada el 2026-11-26.

| Hoja o columna | Cambio |
|---|---|
| UNIDAD DOCUMENTAL | 1.936 unidades: **1.819 de la Alcaldía** (Misceláneo, unas 180 más que antes) y **117 del Juzgado** (Judicial, cajas 1, 2 y 4), en la misma hoja |
| UBICACIÓN | Columna nueva con la signatura del equipo: `ES1-CU1-EN1` para la caja 1 de la Alcaldía y `ES1-CU3-EN2` para la caja 1 del Juzgado. Por eso la pared de la sala pasa a ser el **ES1**; los códigos viejos la llaman «Estante 2» y se leen como el mismo estante |
| CÓDIGO DE REFERENCIA | Las filas revisadas usan el código del equipo (`CO170-AN-AHCV-ALCALDIA-C0001-0001`, caja y legajo; `…-JUZGADO-…` para el Juzgado). Las demás conservan el texto «DEPÓSITO 3, ESTANTE 2, …». El sistema asigna el código definitivo con subsección y consecutivo, y guarda el de la matriz como código anterior (decisión 8.1) |
| CARPETA | Columna nueva; en las filas que la tienen coincide con el legajo. Se guarda aparte, sin reemplazar el legajo |
| FONDO | Columna nueva: «Juzgado» en las filas del Juzgado. Cada fila va a la subsección de su matriz (decisión 8.7) |
| CENTRO COSTOS | Columna nueva, vacía, para el código del cuadro (pregunta 8.4) |
| Personas y temas | La fila de instrucciones pide «Apellidos, Nombre (Cargo)» separados por «/» y temas «Etiqueta/ Etiqueta». El sistema separa por «/» fuera de paréntesis y guarda el original |

En la matriz nueva, la caja 1 de la Alcaldía reúne los legajos 1 a 7, y las unidades que antes estaban en la caja 2 aparecen ahora en la caja 1. La caja 2 queda sin descripciones; hay que confirmarlo en la verificación en sitio. Del Juzgado falta la caja 3.

### Corte de avance del equipo (2026-11-30)

El último corte del equipo de historiadores y archivistas llegó el 2026-12-13 con tres piezas. Es el que viene cargado en una instalación nueva (`datos/corte.json`).

| Pieza | Dónde queda | Contenido |
|---|---|---|
| Matriz *Cuadro de Clasificación Documental, Fondo Alcaldía* del 2026-11-30 | `datos/matriz_fondo_alcaldia.xlsx` | 2.031 unidades: **1.839 de la Alcaldía** (Misceláneo, cajas 1 a 29; vuelve a haber descripciones en la caja 2), **189 del Juzgado** (Judicial, cajas 1 a 7) y **3 de la Tesorería** (caja 1) |
| Instructivo para el banco terminológico, INS.03 v1 | `datos/instrumentos/INS.03_BANTER_v1.docx` | 60 categorías *serie › subserie › unidad documental*, cada una con su definición: el cuadro de clasificación del equipo |
| Instructivo para el control de acceso, INS.05 v1 | `datos/instrumentos/INS.05_TCA_v1.docx` | La clasificación Pública o Clasificada de esas 60 categorías |
| Fotografía del Centro de Historia | `datos/fotografias/` | Portada y pantalla de ingreso |

Lo que el importador encontró en la matriz, sin corregirlo en silencio:

| Hallazgo | Tratamiento |
|---|---|
| La caja 3 del Juzgado dice `ES3-CU3-EN3` en 35 filas, y la sala no tiene un estante 3 | La caja queda «sin ubicar» y cada fila trae la alerta con la sugerencia «¿ES1-CU3-EN3?» para revisar la digitación |
| Una UBICACIÓN dice «0.0» | Se ignora y se avisa; la caja se toma del código |
| El código de una unidad termina en «0122bis» y su legajo dice «122 bis» | El código usa el número (122) y el legajo conserva «122 bis» |
| Los códigos de la Tesorería dicen «TESORERÍA», con tilde | Se leen como Tesorería: la subsección TES |
| La caja 1 de la Tesorería y la caja 29 de Misceláneo piden el mismo lugar (ES1-CU2-EN3) | Gana la que trae la columna UBICACIÓN del equipo (Tesorería); la 29 pasa al siguiente lugar libre y queda en el informe para verificarla en sitio |
| Cajas del Juzgado sin UBICACIÓN | Quedan provisionalmente junto a la caja 1 del Juzgado, marcadas para la verificación en sitio |

**Cuadro de clasificación del equipo.** Cada unidad va a la serie, subserie y unidad documental del BANTER que corresponde a su título, con las reglas de `datos/reglas_clasificacion.json`. Con el corte del 2026-11-30, el 91,8 % de las unidades (1.865 de 2.031) queda en una categoría del BANTER. Las 166 restantes van a «Documentos sin serie asignada (revisar)»: sobre todo juicios ejecutivos (35), cuentas de la Tesorería (unas 20), libros de registro de ganado y censos. Son tipos de documento que el BANTER todavía no tiene; el equipo puede ampliarlo con una versión nueva del instructivo.

**Tabla de control de acceso.** La TCA del equipo clasifica seis categorías: Querellas, Boletas de captura, Boletas de detención, Boletas de encarcelamiento, Diligencias policivas y Órdenes de retención (Ley 1712 de 2014, art. 18). Por decisión de Daniel (2026-12-13), sus unidades se publican en versión pública: sin nombres ni contenido detallado, con la consulta completa en sala. Con el corte cargado son 536 unidades (462 querellas, 73 diligencias policivas y 1 boleta de captura).

## Qué contiene

**Volumen.** 1.667 unidades documentales en 26 cajas (numeradas del 1 al 29; las cajas 22, 25 y 27 no tienen unidades descritas), aproximadamente 16.200 folios, todas en papel.

**Ubicación.** Todo el fondo descrito está en el Depósito 3, Estante 2, cara A, en ocho entrepaños con cuatro cajas cada uno. La relación caja–entrepaño es perfectamente consistente en los datos (cajas 1 a 4 en el entrepaño 1, 5 a 8 en el 2, y así sucesivamente), lo que permitió construir el mapa físico y el mapa de luces sin supuestos. Como un cuerpo del estante tiene cinco entrepaños, la matriz contó seguido del primer cuerpo al segundo: los entrepaños 6 a 8 son los entrepaños 1 a 3 del cuerpo 2 (decisión 8.2). La caja 29 queda en el entrepaño 3 del cuerpo 2 (hoy ES1-CU2-EN3), como respondió el equipo (P31).

*Ajuste de la versión 1.1.0:* la fotografía de la sala muestra estantes de cinco entrepaños, no de ocho. Por decisión del proyecto, el sistema sigue la foto: las cajas 1 a 20 quedan en el estante 2 y las cajas 21 a 29 continúan en el estante 3. Cada una conserva la ubicación de la matriz en sus notas, para verificarla en sitio (ver *Navegación lumínica*).

**Fechas.** Las unidades descritas van de 1893 a 1974. Casi la mitad (745 unidades, 45 %) son de la década de 1950; le siguen los años cuarenta (307) y los diez (171).

**Productores.** La Secretaría de Gobierno produjo el 73 % de las unidades (1.217) y el Despacho del Alcalde el 22 % (374). El resto viene del Concejo o Consejo Administrativo Municipal, la Junta Municipal de Caminos, Hacienda, Planeación, Educación y documentos recibidos de otras entidades (Notaría, Presidencia de la República).

**Tipologías.** Dos series concentran más de la mitad del fondo:

- **Querellas de policía** (unas 450): conflictos entre vecinos resueltos por el alcalde. Los motivos más frecuentes son atropellamiento de propiedad (110), caminos de servidumbre (78), invasión de terrenos (30), cercas medianeras (29), perjuicios en cultivos y servidumbres de agua.
- **Sumarios de instrucción** (unas 420): investigaciones adelantadas por la alcaldía. Los delitos más mencionados son hurto (74), lesiones personales (65), robo (46), abigeato (43), violación de conminación (18) y abuso de confianza (17).

Completan el fondo decretos (más de 100), comunicaciones oficiales, solicitudes y peticiones, conminaciones, diligencias policivas, juicios ejecutivos, actas (incluidas las de la Junta de Caminos), resoluciones, acuerdos, exhortos, contratos e informes.

**Lugares.** Además de la cabecera, aparecen veredas y sitios como Santo Domingo, La Madera, El Cerro, Chaverras, El Salado, La Chapa, Rivera, Cimarronas, Santa Rita, Guamito, Aldana y Vallejuelo, y referencias a la feria de ganado de Rionegro, la Escuela Urbana de Varones, la Escuela Urbana de Niñas y la Escuela Nacional de Cerámica.

## Qué valor tiene

1. **Historia social y agraria del municipio.** Las querellas sobre linderos, servidumbres de paso y de agua, cercas y cultivos documentan, casi predio por predio, cómo se ocupó y se usó la tierra en las veredas durante la primera mitad del siglo XX.
2. **Historia de la justicia local.** Sumarios y querellas muestran la función policiva y de instrucción que ejercía el alcalde, qué conductas se perseguían y cómo se resolvían los conflictos cotidianos.
3. **Un periodo crítico.** El pico de sumarios entre 1954 y 1958 coincide con los años de La Violencia en Colombia. Es una **hipótesis de investigación**, no una conclusión: confirmarla exige leer los expedientes.
4. **Patrimonio cerámico.** Hay menciones a la Escuela Nacional de Cerámica y una relación de empresas productoras de cerámica de 1944, fuentes directas sobre la tradición que identifica a El Carmen de Viboral.
5. **Genealogía e identidad.** 1.522 unidades registran nombres de personas con su rol (ofendido, sindicado, querellante, propietario). Es la puerta de entrada más probable para el público: familias que buscan a sus antepasados.

## Qué tan confiable es

El importador revisó cada registro. Nada se corrigió en silencio: cada observación quedó en el registro afectado y en el panel *Calidad de datos*.

| Prioridad | Hallazgo | Casos |
|---|---|---|
| Alta | Las fechas extremas del fondo (1828) no tienen respaldo en las unidades descritas, que inician en 1893 | — |
| Alta | Fechas imposibles o mal digitadas (por ejemplo 0196-01-22, 0148-06-17, 1592-01-28, 2008-03-15); cada una trae una sugerencia de año por contexto | 11 |
| Media | 20 unidades son de 1971 a 1974, después del cierre declarado del fondo (1970) | 20 |
| Media | Fechas escritas como texto en formatos mezclados (día/mes, mes/día, rangos, solo año) | 23 |
| Media | El «volumen» se calculó como folio final menos folio inicial, le falta uno; el sistema recalcula los folios desde el rango | 730 |
| Media | 36 grafías distintas del productor (23 si se ignoran espacios); se normalizaron a 12 formas | — |
| Media | Encabezado de la hoja FONDO dice «Juzgado» y la hoja SERIE está vacía | — |
| Media | Legajo distinto entre la columna y el texto de ubicación | 4 |
| Baja | «DEPOSITO» sin tilde y «DEPÓSITO» conviven en la ubicación | 282 |
| Baja | Rango de folios vacío, invertido o que no coincide con el volumen | 25 |
| Baja | Un registro trae el código de referencia en lugar de la ubicación; otro no trae ubicación (ambas se infirieron de las filas vecinas) | 2 |
| Baja | Características físicas, reglas o normas y fecha de la descripción vacías en toda la matriz | — |

**Conclusión.** La matriz es una base sólida: la ubicación física es completa y consistente, los títulos y el alcance y contenido son ricos, y los puntos de acceso (temas, lugares, nombres) están presentes en casi todos los registros. Los problemas son de digitación y de normalización, no de fondo, y afectan a menos del 5 % de los registros si se excluye el cálculo del volumen, que el sistema ya resuelve.

## Código de referencia

La primera fila de la matriz trae el esquema de código que el propio equipo diseñó: `CO170-AN-AHCV-ALCALDIA-C0001-0001` (país, departamento, archivo, fondo, caja, legajo; P11 y P12). El resto de filas tenía la ubicación en esa columna. Las 1.667 unidades comparten 83 combinaciones de caja y legajo, con hasta 80 unidades en un mismo legajo, así que ese código nombra un legajo y no una unidad. Por la decisión 8.1, el sistema agrega la sigla de la subsección y un consecutivo de la unidad dentro del legajo: `CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-001`. Con eso, los 1.667 códigos son distintos (lo comprueba una prueba automática). El valor que traía la matriz queda en «código anterior» y la ubicación, en campos propios.

## Cuadro de clasificación (decisiones del equipo del 24 de noviembre y del 30 de noviembre)

El equipo decidió el 24 de noviembre un solo fondo, Alcaldía, con la sección Despacho del Alcalde y tres subsecciones provisionales: Misceláneo, Judicial y Tesorería (P03). Las 1.667 unidades de la matriz Alcaldía van a Misceláneo, incluidas las querellas y los sumarios que tramitó la autoridad municipal (decisión 8.7). Concejo, Consejo Administrativo y Junta de Caminos no tienen subsección por ahora (P04), y no existe una sección de documentos de otras entidades (P05). Desde el corte del 2026-11-30, las series y subseries de cada subsección son las del BANTER del equipo (INS.03): por ejemplo *PROCESOS POLICIVOS › QUERELLAS*, *ACTOS ADMINISTRATIVOS › DECRETOS* o *SUMARIOS*. Van por nombre y sin código: el equipo considera que la codificación es propia de los archivos centrales (P06 a P08). Todo queda marcado como propuesta hasta su validación por el archivista (*Cuadro de clasificación → Validar esta rama*).

## Datos personales

Sumarios y querellas incluyen nombres de personas y la conducta que se les atribuyó. El equipo decidió que todo es público salvo los casos con datos sensibles, sin año de corte (P29), y su TCA (INS.05) clasifica las querellas, las boletas de captura, detención y encarcelamiento, las diligencias policivas y las órdenes de retención. Una unidad con datos sensibles (marcada por el archivista) o de una categoría clasificada (marcada por la TCA) se describe en la consulta pública y en el catálogo sin los nombres de las personas ni el contenido detallado, y su consulta completa es en sala. El archivista puede hacer una excepción a la TCA con su motivo; la TCA la respeta. El sistema sugiere candidatos a datos sensibles por palabras clave en Calidad de datos, pero no marca solo. Las descripciones con nivel de acceso clasificado o reservado (Ley 1712 de 2014, arts. 18 y 19) siguen ocultas al público.
