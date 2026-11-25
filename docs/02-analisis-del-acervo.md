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

## Qué contiene

**Volumen.** 1.667 unidades documentales en 26 cajas (numeradas del 1 al 29; las cajas 22, 25 y 27 no tienen unidades descritas), aproximadamente 16.200 folios, todas en papel.

**Ubicación.** Todo el fondo descrito está en el Depósito 3, Estante 2, cara A, en ocho entrepaños con cuatro cajas cada uno. La relación caja–entrepaño es perfectamente consistente en los datos (cajas 1 a 4 en el entrepaño 1, 5 a 8 en el 2, y así sucesivamente), lo que permitió construir el mapa físico y el mapa de luces sin supuestos.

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

La primera fila de la matriz trae el esquema de código que el propio equipo diseñó: `CO170-AN-AHCV-ALCALDIA-C0001-0001` (país, departamento, archivo, fondo, caja, consecutivo). El resto de filas tenía la ubicación en esa columna. El sistema generó el código para todas las unidades con ese mismo esquema y conservó la ubicación en campos propios.

## Cuadro de clasificación propuesto

El sistema propone secciones a partir del productor (100 Despacho del Alcalde, 200 Secretaría de Gobierno, 300 Hacienda y Tesorería, 400 Concejo o Consejo Administrativo, 500 Junta de Caminos, 600 Planeación, 700 Educación, 900 documentos recibidos) y series a partir de la tipología documental del título (01 Querellas de policía, 02 Sumarios, 03 Conminaciones, 10 Decretos, 13 Actas, 14 Comunicaciones oficiales, etc.). El 99 % de las unidades quedó en una serie con nombre; 14 quedaron en «sin serie asignada» para revisión. Todo queda marcado como propuesta hasta su validación por el archivista (*Cuadro de clasificación → Validar esta rama*).

## Datos personales

Sumarios y querellas incluyen nombres de personas y la conducta que se les atribuyó. Aunque la reserva legal de los documentos públicos cesa a los treinta años (Ley 594 de 2000, art. 28), los registros más recientes pueden referirse a personas vivas o a sus familias directas. Se recomienda que el equipo de archivística revise, al diligenciar la Tabla de Control de Acceso, si alguna serie o periodo debe marcarse como «clasificada» (Ley 1712 de 2014, art. 18). El sistema ya oculta al público las descripciones marcadas así.
