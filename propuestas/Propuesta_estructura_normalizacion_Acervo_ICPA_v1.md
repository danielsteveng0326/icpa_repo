# Propuesta de estructura y normalización de los datos del Acervo Histórico

**Instituto de Cultura de El Carmen de Viboral, Centro de Historia Municipal**
**Proyecto Archivo 2026, componente de base de datos**

| | |
|---|---|
| Documento | Propuesta de estructura de datos y de ajustes de normalización, para revisión y aprobación del equipo |
| Versión | 1.0.1, borrador para aprobación (14 de noviembre de 2026: citas del Acuerdo 001 de 2024 corregidas a nivel de artículo) |
| Fecha | 8 de noviembre de 2026 |
| Elaboró | Daniel Steven González Londoño, componente de sistemas y base de datos |
| Revisa | Equipo de archivística e historia del proyecto |
| Aprueba | El equipo del proyecto. Los instrumentos archivísticos formales (CCD, TCA, TVD) siguen además la ruta de la sección 2.3 |
| Fuente analizada | Matriz «2026-11-06 Cuadro de Clasificación Documental Fondo Alcaldía.xlsx»: hojas FONDO, SERIE y UNIDAD DOCUMENTAL, 1.667 unidades documentales descritas |
| Estado | **Propuesta.** Ningún ajuste se aplica a los documentos ni a la base de datos hasta que el equipo lo apruebe |

---

## Contenido

1. Para qué sirve este documento y cómo se aprueba
2. Marco normativo aplicado
3. Estado actual de la matriz
4. Estructura que debe quedar
5. Ajustes propuestos (AJ-01 a AJ-28)
6. Decisiones que debe tomar el equipo
7. Orden de implementación
8. Formato de acta de aprobación
9. Anexos: listas controladas, equivalencias de productor, fechas a revisar, glosario
10. Fuentes

---

## 1. Para qué sirve este documento y cómo se aprueba

Este documento propone **cómo debe quedar la estructura de la base de datos del acervo** y **qué ajustes hay que hacer a los datos** de la matriz del Fondo Alcaldía para llegar a esa estructura. Es una postulación: el equipo revisa cada ajuste y lo aprueba, lo modifica o lo rechaza. Solo lo aprobado se aplica.

Para cada ajuste se indica si **lo exige una norma** (y por tanto no es opcional), si **lo recomienda un estándar** o si es **una decisión propia de este acervo**. En todos los casos se cita el respaldo normativo.

### 1.1 Las tres categorías

| Marca | Qué significa | Qué decide el equipo |
|---|---|---|
| **N, obligatorio** | Lo exige una norma vigente (ley, decreto o acuerdo del AGN), o una norma técnica que la regulación o el alcance contratado vuelven exigible. El Acuerdo 001 de 2024 obliga a describir «conforme a las normas técnicas de descripción» (art. 4.3.1.6) y la actividad 5 del cronograma exige expresamente ISAD(G) y NTC 4095. | Solo **cómo** y **cuándo** se aplica. No se puede omitir. |
| **R, recomendado** | Lo recomienda una norma técnica o un estándar (ISAAR(CPF), ISO 8601, ISO 3166) sin que una norma lo imponga. Mejora la búsqueda, la calidad y el intercambio con otros sistemas. | **Si** se adopta y con qué alcance. |
| **C, caso actual** | Decisión propia de este acervo: nombres, siglas, vocabularios, convenciones. Se apoya en un principio normativo, pero ninguna norma fija la solución concreta. | **Todo.** La propuesta es una recomendación técnica. |

Cuando un ajuste combina categorías (por ejemplo, la norma obliga a codificar el cuadro de clasificación, pero la sigla elegida es decisión del caso), se marca cada parte por separado.

### 1.2 Reglas que se aplican a todos los ajustes

1. **Los documentos físicos no se tocan.** Lo que aquí se normaliza es la descripción. Reordenar, recajar o refoliar es un ajuste aparte (AJ-27), con aprobación propia. Respaldo: principio de orden original, Acuerdo 001 de 2024, art. 4.3.1.3.
2. **Se conserva el dato original.** Cada valor corregido guarda su forma original, quién lo cambió y cuándo. Respaldo: Acuerdo 001 de 2024, art. 4.3.1.8, numeral 8 (los sistemas deben garantizar autenticidad e integridad); Ley 594 de 2000, art. 19.
3. **Lo que el sistema propuso automáticamente sigue siendo propuesta.** El cuadro de clasificación generado por el sistema y las lecturas de fechas quedan marcados como «propuesta» hasta que el equipo los valide.
4. **Los ajustes aprobados se aplican en bloque** y quedan registrados en la auditoría del sistema, con referencia al acta que los aprobó.

### 1.3 Ruta de aprobación

| Paso | Quién | Resultado |
|---|---|---|
| 1. Revisión técnica | Archivista(s) e historiador(es) del proyecto | Observaciones sobre cada ajuste (sección 5) |
| 2. Decisión del equipo | Equipo del proyecto | Acta con la decisión de cada ajuste (sección 8) |
| 3. Aprobación formal de instrumentos | Comité Institucional de Gestión y Desempeño, o quien haga sus veces, de la entidad responsable del fondo (ver D-01) | CCD aprobado (Acuerdo 001 de 2024, art. 4.3.1.8, parágrafo). TCA y TVD según su propia ruta |
| 4. Implementación | Componente de base de datos | Datos ajustados en el sistema, con auditoría |
| 5. Verificación | Archivista + componente de base de datos | Informe de calidad antes y después |

---

## 2. Marco normativo aplicado

### 2.1 Normas y lo que se toma de cada una

| Norma | Artículos y contenido que respaldan esta propuesta |
|---|---|
| **Ley 594 de 2000**, Ley General de Archivos | Art. 3: el documento de archivo es información «producida o recibida» por una entidad en razón de sus actividades o funciones. Art. 11: obligación de crear, organizar, preservar y controlar los archivos. Art. 19: uso de tecnologías; los originales con valores históricos no pueden destruirse aunque se reproduzcan. Art. 26: inventario documental obligatorio. Art. 27: derecho de toda persona a consultar los documentos de archivos públicos. Art. 28: la reserva legal cesa a los treinta años de expedido el documento. |
| **Decreto 1080 de 2015**, art. 2.8.2.5.8 (compila el art. 8 del Decreto 2609 de 2012) | Instrumentos archivísticos de la gestión documental: Cuadro de Clasificación Documental (CCD), Tabla de Retención Documental, Programa de Gestión Documental, PINAR, Inventario Documental, modelo de requisitos para documentos electrónicos, **bancos terminológicos de tipos, series y subseries documentales**, mapas de procesos y funciones, y **Tablas de Control de Acceso** (TCA). |
| **Acuerdo AGN 001 de 2024**, Acuerdo Único de la Función Archivística | Art. 1.1.3 y Anexo 1: definiciones. **Art. 1.2.2 y parágrafos**: la Historia Institucional es soporte de los instrumentos archivísticos y debe presentar «la línea del tiempo y fechas extremas, organigramas, descripción y análisis del contexto [...] y análisis de la producción documental, por cada uno de los periodos orgánico-funcionales». Art. 1.3.4, parágrafo: las restricciones de acceso deben señalarse en los instrumentos de acceso a la información pública (Título 7). **Art. 4.3.1.2**: principio de procedencia. **Art. 4.3.1.3**: principio de orden original. **Art. 4.3.1.4**: clasificación y codificación que represente la jerarquía (subfondos «de ser el caso», secciones, subsecciones, series y subseries); Anexo 5, formato del CCD. **Art. 4.3.1.5**: ordenación a partir de las series del CCD. **Art. 4.3.1.6**: instrumentos de descripción «conforme a las normas técnicas de descripción»; parágrafo 2: FUID (Anexo 3). **Art. 4.3.1.7**: unidades documentales simples y complejas. **Art. 4.3.1.8**: foliación (num. 4), rotulación con fondo, sección, serie, folios, fechas extremas, caja y carpeta (num. 6), autenticidad e integridad del almacenamiento (num. 8); parágrafo: el CCD lo aprueba el Comité Institucional de Gestión y Desempeño o quien haga sus veces. Art. 4.4.5: inventario, catálogos e índices para la documentación de conservación permanente. Art. 4.5.3, parágrafo: tratamiento preferente de las series de conservación permanente. **Arts. 5.2.1 a 5.2.7** (Título 5, Capítulo 2): fondos documentales acumulados; el diagnóstico registra fechas extremas «desde la más antigua hasta la más reciente» y el volumen en metros lineales (art. 5.2.2), y la organización empieza por la historia institucional y la clasificación con sus CCD (art. 5.2.4, num. 1 y 2); Anexo 7: Tabla de Valoración Documental (TVD). **Art. 6.1.1.1**: Sistema Integrado de Conservación. **Arts. 7.1.1 a 7.1.4** (Título 7, Capítulo 1): acceso y consulta; versiones públicas que impidan identificar a los titulares de datos (art. 7.1.3, parágrafo 1, num. 2). |
| **Ley 1712 de 2014**, transparencia y acceso | Art. 18: información clasificada; literal a), derecho a la intimidad; parágrafo: «estas excepciones tienen una duración ilimitada». Art. 19: información reservada. Art. 20: índice de información clasificada y reservada. Art. 22: la reserva del art. 19 no puede exceder quince años. |
| **Ley 1581 de 2012**, datos personales | Art. 5: datos sensibles. Art. 6, literal e): se permite el tratamiento de datos sensibles con finalidad histórica, estadística o científica, pero «deberán adoptarse las medidas conducentes a la supresión de identidad de los Titulares». |
| **ISAD(G)**, 2.ª ed. (Consejo Internacional de Archivos, 2000), adoptada en Colombia como **NTC 4095** | 26 elementos en siete áreas. Seis elementos esenciales para el intercambio: código de referencia (3.1.1), título (3.1.2), productor (3.2.1), fechas (3.1.3), volumen y soporte (3.1.5) y nivel de descripción (3.1.4). Cuatro reglas de descripción multinivel: de lo general a lo particular, información pertinente para el nivel, vinculación de las descripciones y **no repetición de la información**. |
| **ISAAR(CPF)**, 2.ª ed. (CIA, 2004) | Formas autorizadas de los nombres de instituciones, personas y familias (control de autoridades). |
| **ISDIAH** (CIA, 2008) | Identificación y descripción de la institución que custodia los fondos. |
| **ISO 3166-1 / ISO 3166-2** | Código de país (CO) y de departamento (CO-ANT, Antioquia). ISAD(G) 3.1.1 pide el código de país según ISO 3166. |
| **ISO 8601** | Formato de fecha AAAA-MM-DD. |
| **DIVIPOLA (DANE)** | Código del municipio de El Carmen de Viboral: 05148. |
| **Instructivo del FUID (AGN)** | Fechas extremas con los cuatro dígitos del año; «Cuando la documentación no tenga fecha, se anotará s.f.»; número total de folios por unidad; soporte; frecuencia de consulta; notas. |

### 2.2 Normas derogadas que se siguen citando

Los Acuerdos 005 de 2013 (clasificación, ordenación y descripción), 002 de 2004 (organización de fondos acumulados) y 004 de 2019 (elaboración y convalidación de TRD y TVD) **están derogados por el Acuerdo 001 de 2024**. Aquí solo se mencionan como antecedente. Por ejemplo, el Acuerdo 004 de 2019 detallaba que la TVD de un fondo acumulado se acompaña de un CCD por cada periodo de la historia institucional y que, en entidades territoriales, la evaluación y convalidación corresponde a los Consejos Territoriales de Archivos. Esas materias hoy están en el Título 5 del Acuerdo 001 de 2024.

### 2.3 Quién aprueba qué

| Instrumento | Aprueba | Respaldo |
|---|---|---|
| Ajustes de normalización de la descripción | Equipo del proyecto, con acta | Decisión técnica interna |
| Cuadro de Clasificación Documental (CCD) | Comité Institucional de Gestión y Desempeño, o quien haga sus veces | Acuerdo 001 de 2024, art. 4.3.1.8, parágrafo |
| Tabla de Valoración Documental (TVD), si se elabora | Comité Institucional de Gestión y Desempeño; evaluación y convalidación por el Consejo Territorial (Departamental) de Archivos | Acuerdo 001 de 2024, Título 5, Cap. 1, Secciones 1 y 2 |
| Tabla de Control de Acceso (TCA) e índice de información clasificada y reservada | Entidad responsable, con concepto jurídico | Decreto 1080 de 2015, art. 2.8.2.5.8 lit. i; Ley 1712 de 2014, art. 20 |

Qué entidad aprueba (el Municipio, productor del fondo, o el Instituto de Cultura, que lo custodia) es la decisión D-01.

### 2.4 Alcance de la verificación normativa

- Los artículos citados del Acuerdo 001 de 2024 se verificaron contra el texto compilado del Gestor Normativo de la CRA, incluidos los de los Títulos 5, 6 y 7 (arts. 5.2.2, 5.2.4, 6.1.1.1 y 7.1.3). Solo el Título 5, Capítulo 1 (aprobación y convalidación de la TVD, sección 2.3) se cita a nivel de capítulo. **El archivista del equipo debe confirmar los números de artículo contra el PDF oficial del AGN** antes de citarlos en un acto administrativo.
- Corrección del 14 de noviembre de 2026: la versión 1.0 citaba el art. 2.2.2 como «guía de fondos» (ese artículo regula las transferencias secundarias a los Archivos Generales Territoriales) y el art. 4.1.2 como Sistema Integrado de Conservación (ese artículo trata de la producción documental; el SIC está en el art. 6.1.1.1). Ambas citas se reemplazaron.
- El texto del instructivo del FUID corresponde al instructivo del AGN tal como lo publican las entidades. Conviene confirmarlo contra el Anexo 3 vigente.
- Las decisiones de acceso (AJ-25) requieren concepto jurídico de la entidad. Este documento da el marco y las opciones, no un concepto legal.

---

## 3. Estado actual de la matriz

| Aspecto | Hallazgo | Registros |
|---|---|---|
| Hojas | FONDO con un registro; SERIE solo con encabezados (una celda suelta); UNIDAD DOCUMENTAL con las descripciones | — |
| Encabezados | La hoja FONDO está rotulada «FONDO JUZGADO» y describe el Fondo Alcaldía. Erratas: «ALCALCE Y CONTENIDO», «CARACTERÍSTCAS FÍSICAS» | — |
| Filas | 1.667 unidades con título, más 26 filas de color usadas como separadores de caja | 1.693 |
| Código de referencia | Contiene la ubicación física («CO 170 ANT, CHM, DEPÓSITO 3, ESTANTE 2, CARA A, ENTREPAÑO 1, CAJA 1, LEGAJO 1»); una fila trae un código real («CO170-AN-AHCV-ALCALDIA-C0001-0001»); una vacía | 1.665 / 1 / 1 |
| Grafía de la ubicación | «DEPOSITO» sin tilde y «DEPÓSITO» | 282 / 1.383 |
| Nivel de descripción | Todas «Unidad documental»; no distingue simples de expedientes | 1.667 |
| Fechas | 1.606 fechas de Excel, 57 textos, 4 vacías. Columna «fecha final» vacía en todas | 1.667 |
| Fechas problemáticas | 10 imposibles o ilegibles (0196-01-22, 1592-01-28...), 1 fuera de rango (2008), 23 en formatos mezclados, 16 «sin fecha» | 50 |
| Fechas extremas | El fondo declara 1828–1970; las unidades descritas van de 1893 a 1974 (20 posteriores a 1970) | — |
| Volumen y folios | Folios como texto («38-45», «122B-123») o número. En 734 filas el volumen es «folio final menos folio inicial», le falta uno. 32 rangos usan la letra B | 1.667 |
| Soporte | «Papel», salvo una fila con «2» (fila 1344: el volumen quedó en la columna de soporte) | 1 |
| Productor | 36 grafías distintas para 12 formas reales; prefijo «Municipio de El Carmen de Viboral» repetido; 6 incompletos | 1.667 |
| Forma de ingreso | El mismo texto en todas las filas | 1.667 |
| Organización | «Cronológica» en todas las filas | 1.667 |
| Características físicas, reglas o normas, fecha de descripción | Vacías | 0 llenos |
| Nota del archivista | Mezcla nombres de quien describió con notas de contenido | 13 llenas |
| Lugares | 160 formas distintas; «El Carmen de Viboral» y «Viboral» conviven | 514 llenos |
| Nombres / cargos | 2.727 menciones; personas y cargos mezclados; 171 formas de escribir el rol («sindicado», «sindicados», «ofendido;»...) | 1.522 llenos |
| Temas | 894 combinaciones distintas que mezclan tema y tipo documental («Camino de servidumbre - Querella de policía» tiene al menos 12 variantes) | 1.663 llenos |
| Ubicación física | Depósito 3, Estante 2, cara A; 8 entrepaños × 4 cajas; cajas 1 a 29 (sin unidades en 22, 25 y 27); legajos 1 a 110 numerados de forma continua | — |
| Orden físico | Cada caja reúne entre 2 y 16 series distintas, en orden aproximadamente cronológico (por ejemplo, la caja 10 tiene querellas, sumarios, diligencias y solicitudes de 1947 y 1948) | — |

---

## 4. Estructura que debe quedar

### 4.1 Niveles de descripción **[N]**

```
Fondo
└── Subfondo .................... solo «de ser el caso»
    └── Sección ................. dependencia productora
        └── Subsección .......... solo de ser el caso
            └── Serie ........... función o asunto
                └── Subserie .... solo de ser el caso
                    ├── Unidad documental compuesta (expediente)
                    └── Unidad documental simple
```

| Nivel | ¿Obligatorio? | Respaldo |
|---|---|---|
| Fondo | Sí | ISAD(G) 3.1.4; Acuerdo 001 de 2024, art. 4.3.1.4 |
| Subfondo | Solo si el productor tuvo partes con autonomía (ver AJ-06) | Art. 4.3.1.4: «subfondos (de ser el caso)» |
| Sección | Sí | Art. 4.3.1.2 (procedencia, estructura orgánico-funcional) y 4.3.1.4 |
| Subsección | Solo de ser el caso | Art. 4.3.1.4 |
| Serie | Sí | Art. 4.3.1.4 |
| Subserie | Solo de ser el caso | Art. 4.3.1.4 |
| Unidad documental simple o compuesta | Sí, y se debe distinguir cuál es | Art. 4.3.1.7; ISAD(G) 3.1.4 |

**La ubicación física no es un nivel de descripción.** Es una estructura aparte: depósito, estante y cara, entrepaño, caja y legajo o carpeta (sección 4.6). Una unidad pertenece a una serie (lugar intelectual) y está en una caja (lugar físico). Mezclar ambas cosas es lo que hoy ocurre en la columna «código de referencia».

### 4.2 Fondos del acervo **[N el principio, C la aplicación]**

El principio de procedencia (art. 4.3.1.2) exige un fondo por cada productor. Aplicado a este acervo:

```
Archivo Histórico (repositorio custodiado por el Instituto de Cultura, Centro de Historia Municipal)
├── Fondo Alcaldía Municipal de El Carmen de Viboral
├── Fondo Tesorería Municipal de El Carmen de Viboral
├── Fondo Juzgado Municipal de El Carmen de Viboral
└── Por decidir (D-02): Concejo Municipal y Junta Municipal de Caminos
```

- **Juzgado Municipal**: siempre fondo propio. Pertenece a la Rama Judicial, no a la administración municipal.
- **Tesorería Municipal**: el proyecto la trata como fondo propio. Es defendible si la historia institucional muestra que tuvo producción documental autónoma. Si no, sería una sección del Fondo Alcaldía.
- **Concejo Municipal** y **Junta Municipal de Caminos**: la matriz los trata como productores dentro del Fondo Alcaldía (39 y 20 unidades). Si fueron corporaciones o juntas con existencia propia, sus documentos originales forman fondo o subfondo propio; las copias que recibió la Alcaldía (por ejemplo, acuerdos enviados para sanción) se quedan en las series de la Alcaldía. Ver AJ-06.

### 4.3 Cuadro de clasificación del Fondo Alcaldía

#### 4.3.1 Lo obligatorio **[N]**

- Las secciones reflejan la **estructura orgánico-funcional del productor** (art. 4.3.1.2).
- Esa estructura cambia con el tiempo, así que la historia institucional debe analizar la producción documental **por cada periodo orgánico-funcional** (art. 1.2.2, parágrafo 2). En un fondo acumulado, la organización empieza por la historia institucional y la clasificación con los CCD de la estructura orgánica de cada productor (art. 5.2.4, numerales 1 y 2; antes Acuerdo 004 de 2019).
- La codificación debe **representar la jerarquía** (art. 4.3.1.4) y usar el formato del Anexo 5.
- El CCD lo **aprueba** el Comité Institucional de Gestión y Desempeño o quien haga sus veces (art. 4.3.1.8, parágrafo).
- La **ordenación** y el **inventario** se hacen a partir de las series del CCD (arts. 4.3.1.5 y 4.3.1.6).

#### 4.3.2 Lo que muestran los datos

Cuando el sistema agrupó las unidades por el productor que anotó la matriz, la misma función quedó repartida en varias secciones:

| Serie | Reparto por productor anotado |
|---|---|
| Querellas de policía | 452 en Secretaría de Gobierno, 1 en Despacho del Alcalde, 1 en Notaría |
| Sumarios | 421 en Secretaría de Gobierno, 4 en Despacho del Alcalde |
| Decretos | 105 en Despacho del Alcalde, 10 en Secretaría de Gobierno, 2 en Concejo, 2 en Presidencia de la República |

Además, la matriz atribuye documentos a la «Secretaría de Gobierno» desde 1903, a «Planeación Municipal» en 1910, y registra un «Consejo Administrativo Municipal» en 1955 y 1957, distinto del Concejo. Pueden ser atribuciones correctas o pueden ser nombres actuales aplicados a documentos antiguos. **Solo la historia institucional, con los actos de creación de cada dependencia, lo puede decidir.** Por eso las secciones definitivas dependen de ella (AJ-08).

#### 4.3.3 Propuesta interina de secciones **[C]**

Mientras se elabora la historia institucional, se propone conservar las secciones que se desprenden de la matriz, corregidas según AJ-07, y marcadas como provisionales:

| Código | Sección (provisional) | Unidades | Observación |
|---|---|---|---|
| 100 | Despacho del Alcalde | ~380 | Recibe los decretos hoy atribuidos a Presidencia y al Concejo si se confirma que los firmó el alcalde |
| 200 | Secretaría de Gobierno | ~1.217 | Verificar desde qué año existió |
| 300 | Secretaría de Hacienda | 5 | Relación con el Fondo Tesorería por definir |
| 400 | Concejo Municipal / Consejo Administrativo Municipal | ~37 | Pendiente de AJ-06 |
| 500 | Junta Municipal de Caminos | 20 | Pendiente de AJ-06; incluye «Tesorería municipal de Caminos» |
| 600 | Planeación Municipal | 1 | Verificar: única unidad, de 1910 |
| 700 | Educación | 1 | — |

Las secciones «900 Documentos de otras entidades» y «990 Sección sin asignar» que creó el sistema **desaparecen** (AJ-07).

#### 4.3.4 Catálogo de series propuesto **[N la codificación, C los nombres]**

Los códigos de serie son los que ya usa el sistema, para no generar cambios innecesarios. Los nombres aprobados pasan al Banco Terminológico (BANTER, actividad 3.2 del cronograma), cada uno con su definición.

| Código | Serie propuesta | Qué reúne | Tipo de unidad | Unidades | Fechas |
|---|---|---|---|---|---|
| 01 | Querellas de policía | Conflictos entre particulares tramitados ante la autoridad municipal: linderos, servidumbres, cercas, perjuicios, atropellamiento de propiedad | Compuesta | 454 | 1898–1959 |
| 02 | Sumarios de instrucción | Investigaciones penales adelantadas por la autoridad municipal | Compuesta | 425 | 1910–1974 |
| 03 | Conminaciones | Órdenes de conducta bajo apremio y su trámite | Compuesta | 79 | 1915–1959 |
| 04 | Diligencias policivas | Multas, contravenciones, decomisos, depósitos de animales, informes policivos | Compuesta | 95 | 1905–1965 |
| 05 | Juicios ejecutivos | Cobros judiciales y por jurisdicción coactiva. Subseries posibles: jurisdicción coactiva; procesos civiles | Compuesta | 63 | 1927–1959 |
| 06 | Exhortos y despachos comisorios | Encargos de diligencias entre autoridades | Compuesta | 27 | 1916–1959 |
| 07 | Fianzas y cauciones | Garantías personales y de cumplimiento | Simple o compuesta | 8 | 1935–1955 |
| 08 | Denuncios | Denuncias presentadas ante la autoridad | Simple | 6 | 1942–1954 |
| 10 | Decretos | Actos administrativos del alcalde | Simple | 119 | 1905–1971 |
| 11 | Resoluciones | Actos administrativos de alcance particular | Simple | 43 | 1905–1970 |
| 12 | Acuerdos | Acuerdos del Concejo o del Consejo Administrativo (originales o copias, según AJ-06) | Simple | 23 | 1916–1970 |
| 13 | Actas | Subseries posibles por órgano: Junta de Caminos, Concejo, visitas, posesiones | Simple | 44 | 1915–1966 |
| 14 | Comunicaciones oficiales | Oficios, circulares, telegramas, cartas enviadas y recibidas | Simple | 113 | 1893–1971 |
| 15 | Solicitudes y peticiones | Peticiones de particulares y su respuesta | Simple o compuesta | 90 | 1893–1959 |
| 16 | Contratos | Contratos y sus soportes | Compuesta | 22 | 1916–1953 |
| 17 | Informes | Informes de gestión y de servicios | Simple | 13 | 1939–1959 |
| 18 | Certificados y declaraciones | Certificaciones y declaraciones juradas | Simple | 9 | 1929–1960 |
| 19 | Cuentas, presupuestos y comprobantes | Presupuestos, cuentas, recibos, paz y salvos | Simple | 16 | 1915–1970 |
| 20 | Escrituras y títulos de propiedad | Copias de escrituras y títulos | Simple | 4 | 1908–1952 |
| 99 | Pendientes de clasificar | Ver lista abajo | — | 14 | 1916–1971 |

Las 14 unidades pendientes y una propuesta para cada una: «Relación de empresas productoras de cerámica», «Formulario # 32 sobre producción de cabuya», «Inscripción para el directorio de la industria manufacturera» y «Devolución de formulario» podrían formar una serie nueva **21 Informes estadísticos y encuestas**. «Expediente relacionado con la concesión de jubilación» y «Presentación de un agente de policía» podrían formar **22 Asuntos de personal**. «Cuaderno de pruebas del opositor» debe unirse al juicio al que pertenece. «Discurso [...] homenaje», «Objetivos y fisiología de la acción comunal» (2), «Transcripciones de órdenes del día», «Copia de acta de defunción», «Expediente administrativo» e «Inventario de negocios y enseres del juzgado» requieren revisión del documento.

**Alternativa para el equipo (D-05).** Muchas tablas de retención municipales agrupan las series 01, 03 y 04 como subseries de una serie «Procesos policivos». Es válido si el equipo lo prefiere: lo obligatorio es que la jerarquía esté codificada y definida en el BANTER.

#### 4.3.5 Forma definitiva: CCD por periodos **[N]**

Cuando exista la historia institucional, el CCD tendrá esta forma:

```
ALC   Fondo Alcaldía Municipal de El Carmen de Viboral
      Periodo 1: [fecha inicial – fecha final] según actos de estructura
      ├── 100  Despacho del Alcalde
      │   ├── 100.10  Decretos
      │   └── ...
      └── [otras dependencias que existieron en ese periodo]
      Periodo 2: [...]
      └── ...
```

Una misma serie puede aparecer en varios periodos bajo dependencias distintas, si la función cambió de oficina.

### 4.4 Campos por nivel (diccionario objetivo)

Convenciones: **●** se debe diligenciar; **○** se diligencia si hay información; **—** no se repite en ese nivel (regla de no repetición de ISAD(G)).

| # | Campo | ISAD(G) | Fondo | Serie | Unidad | Cat. | Formato o vocabulario |
|---|---|---|---|---|---|---|---|
| 1 | Código de referencia | 3.1.1 | ● | ● | ● | N | Ver 4.7 |
| 2 | Título | 3.1.2 | ● | ● | ● | N | Unidad: «Tipo documental, asunto» |
| 3 | Fecha inicial | 3.1.3 | ● | ● | ● | N | AAAA-MM-DD (R: ISO 8601). Año siempre con cuatro dígitos (FUID) |
| 4 | Fecha final | 3.1.3 | ● | ● | ● | N | Obligatoria en expedientes; en unidades simples es igual a la inicial |
| 5 | Fecha tal como aparece | — | ○ | ○ | ○ | C | Texto original, para trazabilidad |
| 6 | Fecha atribuida | — | — | — | ○ | C | Sí/No. Las atribuidas se muestran entre corchetes: [1916] |
| 7 | Nivel de descripción | 3.1.4 | ● | ● | ● | N | Lista controlada (Anexo A) |
| 8 | Volumen | 3.1.5 | ● | ● | ● | N | Fondo: metros lineales. Serie: n.º de unidades. Unidad: n.º de folios |
| 9 | Folio inicial y folio final | — | — | — | ● | C | Números; vuelto según D-07 |
| 10 | Soporte | 3.1.5 | ● | ○ | ● | N | Lista controlada (FUID) |
| 11 | Productor | 3.2.1 | ● | ● | ○ | N | Forma autorizada (R: ISAAR(CPF)). En la unidad se hereda de la sección |
| 12 | Historia institucional | 3.2.2 | ● | ○ | — | N | Documento de Historia Institucional (art. 1.2.2) |
| 13 | Historia archivística | 3.2.3 | ● | ○ | — | R | Traslados y custodias sucesivas |
| 14 | Forma de ingreso | 3.2.4 | ● | — | — | R | Cómo llegó el fondo al Instituto |
| 15 | Alcance y contenido | 3.3.1 | ● | ● | ● | R | Texto. Es el campo principal de búsqueda |
| 16 | Valoración y disposición final | 3.3.2 | ● | ● | — | N* | Conservación total. *Obligatorio si hay TVD (Anexo 7) |
| 17 | Organización | 3.3.4 | ● | ● | — | R | Sistema de ordenación de la serie |
| 18 | Condiciones de acceso | 3.4.1 | ● | ● | ○ | N | Pública / Clasificada / Reservada + fundamento (TCA) |
| 19 | Condiciones de reproducción | 3.4.2 | ● | ○ | — | R | — |
| 20 | Lengua | 3.4.3 | ● | — | — | R | Español |
| 21 | Características físicas y estado de conservación | 3.4.4 | ○ | ○ | ● | R | Lista controlada (Anexo A) |
| 22 | Instrumentos de descripción | 3.4.5 | ● | — | — | R | FUID, CCD, catálogo |
| 23 | Originales y copias (digitalización) | 3.5.1–3.5.2 | ○ | ○ | ○ | R | — |
| 24 | Notas | 3.6.1 | ○ | ○ | ○ | R | — |
| 25 | Nota del archivero | 3.7.1 | ● | ● | ● | R | Quién describió y con qué fuentes |
| 26 | Reglas o normas | 3.7.2 | ● | — | — | R | «ISAD(G); NTC 4095; Acuerdo AGN 001 de 2024» |
| 27 | Fecha de la descripción | 3.7.3 | ● | ● | ● | R | Automática en el sistema |
| 28 | Tipo documental | — | — | ○ | ● | R | Término del BANTER |
| 29 | Personas (con rol) | Puntos de acceso | — | — | ○ | R/C | Anexo A |
| 30 | Instituciones y cargos | Puntos de acceso | ○ | ○ | ○ | R/C | Forma autorizada |
| 31 | Lugares | Puntos de acceso | ○ | ○ | ○ | R/C | Lugar (tipo), municipio |
| 32 | Temas | Puntos de acceso | ○ | ○ | ○ | C | Lista de descriptores |
| 33 | Código de clasificación (CCD) | — | ● | ● | ● | N | ALC 200.01 |
| 34 | Unidad de conservación: caja y legajo o carpeta | — | — | — | ● | N | FUID; rotulación (art. 4.3.1.8, num. 6) |
| 35 | Ubicación topográfica | — | — | — | ● | C | Ver 4.6 |
| 36 | Frecuencia de consulta | — | — | — | ● | N | FUID. El sistema la calcula a partir de las consultas registradas |
| 37 | Disponibilidad | — | — | — | ● | C | Disponible / En consulta / En intervención / No localizado |
| 38 | Origen del dato y valor original | — | ● | ● | ● | C | Archivo, hoja, fila y valor antes de normalizar |

### 4.5 Reglas de normalización de valores

| Dato | Regla | Ejemplo actual → normalizado | Cat. |
|---|---|---|---|
| Texto en general | Sin espacios dobles ni finales; tildes correctas; mayúscula inicial | «Secretaria de Gobierno␠» → «Secretaría de Gobierno» | C |
| Fecha exacta | Tipo fecha, AAAA-MM-DD | «01/16/1939» → 1939-01-16 | N contenido, R formato |
| Fecha parcial | Se guarda lo que se sabe: año, o año y mes | «/1939» → 1939 | N |
| Sin fecha | «s. f.» | «   SIN FECHA» → s. f. | N (FUID) |
| Fecha atribuida por el archivista | Entre corchetes y con nota | [1916] | C |
| Rango de fechas | Fecha inicial y fecha final en campos distintos | «17/12/1927- 11/02/1928» → 1927-12-17 / 1928-02-11 | N |
| Folios | Folio inicial, folio final, número de folios | «38- 45» → 38 / 45 / 8 | N (número) y C (formato) |
| Productor | Forma autorizada de la dependencia, sin repetir el municipio | «Municipio de El Carmen Secretaría de Gobierno␠» → «Secretaría de Gobierno» | N/R |
| Persona | Una por línea: «Apellidos, Nombres», rol de lista controlada | «Tobón Pérez Samuel, ofendido» → «Tobón Pérez, Samuel» · rol: Ofendido | R/C |
| Lugar | «Nombre (tipo), municipio» | «La Madera» → «La Madera (vereda), El Carmen de Viboral» | C |
| Tema | Solo el asunto; el tipo documental va en su campo | «Camino de servidumbre - Querella de policía» → tema «Caminos de servidumbre»; tipo «Querella» | C |
| Soporte, nivel, acceso, conservación | Listas controladas del Anexo A | «2» → «Papel» | N |

### 4.6 Ubicación física **[C, con la rotulación N]**

La ubicación se guarda en campos separados: depósito, estante, cara, entrepaño, caja, legajo o carpeta. De ellos se arma una **signatura topográfica** corta para rótulos e inventarios:

| Campo | Ejemplo |
|---|---|
| Depósito | 3 |
| Estante y cara | 2, A |
| Entrepaño | 1 |
| Caja | 1 |
| Legajo | 15 |
| Signatura topográfica | D3-E2A-EP1-C001-L015 |

La rotulación de cajas y carpetas sí es obligatoria y debe incluir fondo, sección, serie, número de expediente, folios, fechas extremas, caja y carpeta (Acuerdo 001 de 2024, art. 4.3.1.8, num. 6). El nivel de detalle de la ubicación (cara, entrepaño) es propio de este depósito y además alimenta la navegación lumínica del sistema.

### 4.7 Códigos **[N que existan y sean únicos, C su formato]**

| Código | Propuesta | Ejemplo |
|---|---|---|
| Repositorio | País ISO 3166 + DIVIPOLA del municipio + sigla del repositorio (D-03) | CO-05148-CHM |
| Fondo | Repositorio + sigla del fondo | CO-05148-CHM-ALC (también TES y JUZ) |
| Unidad (código de referencia) | Fondo + consecutivo permanente de cinco dígitos, que no cambia aunque la unidad cambie de caja o de serie | CO-05148-CHM-ALC-00001 |
| Clasificación | Sigla del fondo + código CCD, en campo propio | ALC 200.01 |
| Signatura topográfica | Ver 4.6, en campo propio | D3-E2A-EP1-C001-L001 |
| Código anterior | Se conserva para trazabilidad | CO170-AN-AHCV-ALCALDIA-C0001-0001 |

---

## 5. Ajustes propuestos

Cada ajuste indica su categoría, la situación actual, la propuesta, el fundamento y los registros que toca. La casilla de decisión se diligencia en la reunión del equipo.

### A. Identificación y estructura

#### AJ-01. Separar el código de referencia de la ubicación física
- **Categoría:** N (debe existir un identificador único); C (su formato, AJ-02).
- **Hoy:** la columna «CÓDIGO DE REFERENCIA» guarda la ubicación física en 1.665 filas; una fila (13) tiene un código real y otra (1143) está vacía.
- **Propuesta:** el código de referencia y la ubicación topográfica pasan a ser datos distintos (sección 4.6 y AJ-26).
- **Fundamento:** ISAD(G) 3.1.1, el código de referencia identifica de forma única la unidad de descripción e incluye código de país (ISO 3166), código del archivo y referencia local. NTC 4095. Acuerdo 001 de 2024, art. 4.3.1.6. La ubicación no identifica: cambia si la caja se mueve.
- **Registros:** 1.667. Automático.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

#### AJ-02. Código de referencia estable, sin número de caja
- **Categoría:** C, sobre un requisito N (identificación única y estable).
- **Hoy:** el esquema que diseñó el equipo, «CO170-AN-AHCV-ALCALDIA-C0001-0001», incluye el número de caja. Si una unidad cambia de caja (por ejemplo, en una ordenación física), su código cambia.
- **Propuesta:** opción B.
  - A, mínimo cambio: conservar el esquema actual. Riesgo: el código depende de la caja.
  - **B, recomendada:** fondo + consecutivo permanente: CO-05148-CHM-ALC-00001. La caja y la serie se guardan en sus propios campos.
  - C: fondo + código CCD + consecutivo: CO-05148-CHM-ALC-200.01-0001. Más legible, pero cambia si el CCD se ajusta, y hoy el CCD está en revisión.
- **Fundamento:** ISAD(G) 3.1.1 (identificación única). El consecutivo permanente coincide con el número de orden del inventario, que es obligatorio (Ley 594 de 2000, art. 26; FUID).
- **Registros:** 1.667. Automático; el código anterior se conserva.
- **Decisión:** ☐ A ☐ B ☐ C ☐ Otra. Observaciones: ____________________

#### AJ-03. Identificador del repositorio y del lugar
- **Categoría:** C, con base R (ISO 3166, ISDIAH).
- **Hoy:** conviven «CO 170 ANT, CHM» (1.665 filas) y «CO170-AN-AHCV» (2 filas). «170» es el código numérico ISO de Colombia; «AN» no es el código ISO de Antioquia (es «ANT»); «CHM» y «AHCV» nombran al repositorio de dos formas. El encabezado de las hojas dice «Archivo Histórico Municipal».
- **Propuesta:** fijar un nombre oficial del repositorio y una sigla única (D-03). Usar «CO» (ISO 3166-1 alfa-2) y el código DIVIPOLA 05148, que identifica el municipio sin ambigüedad. Describir la institución custodia con ISDIAH.
- **Fundamento:** ISAD(G) 3.1.1 (código de país según ISO 3166 y código del archivo); ISO 3166-2:CO; DIVIPOLA del DANE; ISDIAH.
- **Registros:** todos los códigos. Automático una vez decidido.
- **Decisión:** Nombre: ____________ Sigla: ______ ☐ Aprobado ☐ Rechazado

#### AJ-04. Corregir la descripción del nivel fondo
- **Categoría:** N.
- **Hoy:** la hoja FONDO está rotulada «FONDO JUZGADO»; el título dice «Fondo Alcaldía, Municipio de El Carmen de Viboral» con saltos de línea; el código «CO170-AN-AHCV-ALCALDIA-C0001-C-0029» incluye el rango de cajas; el volumen dice «7Metros lineales» seguido de cientos de espacios; el texto de forma de ingreso describe en realidad la historia de la custodia.
- **Propuesta:** encabezado «FONDO ALCALDÍA»; título «Alcaldía Municipal de El Carmen de Viboral»; código de fondo según AJ-02/AJ-03; volumen «7 metros lineales, 29 cajas, papel»; el texto de custodia pasa a historia archivística (3.2.3) y se diligencia la forma de ingreso real (3.2.4) cuando se aclare D-01.
- **Fundamento:** los seis elementos esenciales de ISAD(G) deben ser correctos en el nivel más alto; ISAD(G) 3.1.2, 3.1.5, 3.2.3 y 3.2.4. El diagnóstico del fondo acumulado registra sus fechas extremas, «desde la más antigua hasta la más reciente», y su volumen en metros lineales (Acuerdo 001 de 2024, art. 5.2.2).
- **Registros:** 1 (el fondo). Manual.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

#### AJ-05. Fechas extremas del fondo
- **Categoría:** N.
- **Hoy:** el fondo declara 1828–1970. Las unidades descritas van de 1893 a 1974: ninguna anterior a 1893 y 20 posteriores a 1970 (10 de 1971 y 10 de 1974).
- **Propuesta:** revisar si las cajas 22, 25 y 27 o documentos aún no descritos contienen material de 1828 a 1892. Si no, fijar las fechas extremas en las del material existente. Revisar las 20 unidades posteriores a 1970: si pertenecen al fondo, la fecha final del fondo pasa a 1974.
- **Fundamento:** ISAD(G) 3.1.3, las fechas del fondo son las del material que lo integra. El diagnóstico del fondo acumulado las toma «desde la más antigua hasta la más reciente» (Acuerdo 001 de 2024, art. 5.2.2). FUID.
- **Registros:** 1 fondo; 20 unidades por revisar. Manual.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

#### AJ-06. Delimitar los fondos por procedencia
- **Categoría:** N el principio; C su aplicación.
- **Hoy:** el Concejo Municipal (37 unidades), el Consejo Administrativo Municipal (2) y la Junta Municipal de Caminos con su tesorería (20) figuran como productores dentro del Fondo Alcaldía.
- **Propuesta:** con la historia institucional, decidir para cada uno:
  - si fue un productor con existencia propia: sus originales forman **fondo o subfondo** propio;
  - si fue una dependencia de la Alcaldía: queda como **sección**;
  - las copias que la Alcaldía recibió (por ejemplo, acuerdos enviados para sanción) se quedan en las series de la Alcaldía.
- **Fundamento:** principio de procedencia (Acuerdo 001 de 2024, art. 4.3.1.2); subfondos «de ser el caso» (art. 4.3.1.4); Ley 594 de 2000, art. 3 (lo recibido también es documento de archivo de quien lo recibe).
- **Registros:** 59. Manual, después de D-02.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

#### AJ-07. Suprimir la sección «Documentos de otras entidades» y corregir productores mal atribuidos
- **Categoría:** N.
- **Hoy:** el sistema agrupó en una sección «900» y en una «990» los documentos con productor externo o incompleto. Casos concretos:
  - «Decreto # 1975 de la Alcaldía Municipal» (1955) y «Decreto # 1135 Alcaldía Municipal» (1952): el título dice Alcaldía y el productor dice Presidencia de la República.
  - «Escritura de propiedad» (1908) y «Querella de policía, sobre Escrituras de propiedad» (1898): atribuidas a Notaría; la querella la tramitó la autoridad municipal.
  - «Decreto # 3, sobre instalación legal Concejo Municipal» (1948) y «Decreto # 2 del Concejo Municipal» (1970): atribuidos al Concejo, que expide acuerdos; verificar quién los firmó.
  - «Circular Nº 6931, sobre formación de Estadísticas» (1910): atribuida a Planeación Municipal; verificar el emisor.
  - 6 actas de 1932 con productor incompleto («Municipio de El Carmen de Viboral,»).
- **Propuesta:** no existe una sección para «lo recibido». Un documento recibido pertenece a la serie de la dependencia que lo recibió y tramitó. El productor anotado se corrige cuando contradice el propio documento.
- **Fundamento:** Ley 594 de 2000, art. 3 (documento de archivo es el «producido o recibido» por la entidad en razón de sus funciones); principio de procedencia (art. 4.3.1.2); ISAD(G) 3.2.1.
- **Registros:** 10 por revisar. Manual.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

#### AJ-08. Secciones según la estructura de cada periodo
- **Categoría:** N la obligación de basar las secciones en la estructura orgánica por periodos; C la estructura interina.
- **Hoy:** las secciones salen del productor que anotó cada descriptor (ver 4.3.2). La misma serie queda repartida entre dependencias y hay atribuciones que pueden ser anacrónicas.
- **Propuesta:**
  1. Elaborar la **historia institucional** del municipio con los actos de creación y supresión de dependencias, y fijar los periodos orgánico-funcionales.
  2. Mientras tanto, usar la estructura interina de 4.3.3, marcada como provisional.
  3. Con la historia institucional, armar el CCD por periodos (4.3.5) y reasignar las unidades.
- **Fundamento:** Acuerdo 001 de 2024, art. 1.2.2, parágrafo 2 (análisis de la producción documental por cada periodo orgánico-funcional); art. 4.3.1.2 (procedencia según la estructura orgánico-funcional); arts. 5.2.2 y 5.2.4 (diagnóstico y etapas de la organización de fondos acumulados) y Anexo 7.
- **Registros:** 1.667. Manual (historia institucional), luego automático (reasignación).
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Responsable de la historia institucional: ____________

#### AJ-09. Catálogo de series y codificación jerárquica
- **Categoría:** N la codificación jerárquica y que las series estén definidas en un banco terminológico; C los nombres y la agrupación.
- **Hoy:** la hoja SERIE está vacía; la serie solo se deduce del título de cada unidad.
- **Propuesta:** adoptar el catálogo de 4.3.4 con codificación «sección.serie.subserie» (por ejemplo, 200.01). Cada serie aprobada pasa al BANTER con su definición. Resolver las 14 unidades pendientes y la alternativa «Procesos policivos» (D-05).
- **Fundamento:** Acuerdo 001 de 2024, art. 4.3.1.4 (codificación que represente la jerarquía) y Anexo 5; Decreto 1080 de 2015, art. 2.8.2.5.8, lit. a (CCD) y lit. g (bancos terminológicos de tipos, series y subseries).
- **Registros:** 1.667. Automático una vez aprobado el catálogo.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

#### AJ-10. Distinguir unidad documental simple y compuesta
- **Categoría:** N.
- **Hoy:** las 1.667 unidades figuran como «Unidad documental». Sin embargo, 1.243 tienen más de un folio, entre ellas 404 de los 425 sumarios y 397 de las 454 querellas: son expedientes.
- **Propuesta:** nivel «Unidad documental compuesta (expediente)» para las series de trámite (01 a 06 y 16) y «Unidad documental simple» para las demás, con revisión de los casos dudosos (07 y 15). Las compuestas exigen fecha inicial y final (AJ-14).
- **Fundamento:** Acuerdo 001 de 2024, art. 4.3.1.7 (unidades simples y complejas que reúnen los documentos de un mismo trámite); ISAD(G) 3.1.4.
- **Registros:** 1.667. Automático por serie, con revisión.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

#### AJ-11. Describir los niveles fondo, sección y serie
- **Categoría:** N.
- **Hoy:** solo están descritos el fondo (con errores, AJ-04) y las unidades. Secciones y series no tienen descripción.
- **Propuesta:** describir cada sección (productor, historia institucional resumida, fechas) y cada serie (título, fechas extremas, volumen, alcance y contenido, organización, condiciones de acceso, disposición final). El sistema calcula fechas extremas y volumen; el equipo redacta alcance y contenido.
- **Fundamento:** reglas de descripción multinivel de ISAD(G): de lo general a lo particular, información pertinente para cada nivel y vinculación de las descripciones; Acuerdo 001 de 2024, arts. 4.3.1.6 y 4.4.5 (instrumentos de descripción para conservación permanente).
- **Registros:** unas 30 descripciones de nivel superior. Manual, con datos calculados.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

### B. Datos de cada unidad

#### AJ-12. Fechas: formato, fechas parciales y sin fecha
- **Categoría:** N el contenido; R el formato; C la convención de corchetes.
- **Hoy:** 57 fechas escritas como texto en formatos mezclados: mes/día («01/16/1939»), barras dobles («02/02//1947»), solo año («/1939»), asteriscos («1958*»), rangos («01-07/09/1939»); 16 «SIN FECHA» con espacios al inicio.
- **Propuesta:** todas las fechas como dato de fecha en formato AAAA-MM-DD; fechas parciales con la parte conocida (año, o año y mes); «s. f.» cuando no hay fecha; fecha atribuida entre corchetes con nota del archivero. Se conserva el texto original.
- **Fundamento:** ISAD(G) 3.1.3; instructivo del FUID (cuatro dígitos del año; «s.f.»); ISO 8601 (R).
- **Registros:** 73. Automático para los formatos legibles; lista en el Anexo C.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

#### AJ-13. Fechas imposibles o fuera de rango
- **Categoría:** N.
- **Hoy:** 11 fechas que no pueden ser del fondo: 0196-01-22, 0199-03-01, 0148-06-17, 1592-01-28, 1598-11-16, 0159-10-18, 0970-06-25, 22/021916, 28/061929, 21/111959 y 2008-03-15. Además 4 fechas vacías y 4 con día o mes imposible (14/16/1916, 00/09/1916, 31/06/1956, 0405/1913).
- **Propuesta:** **no corregir sin ver el documento.** El sistema propone una lectura probable y un año por contexto (Anexo C); el equipo confirma contra el original y registra la decisión en la nota del archivero.
- **Fundamento:** ISAD(G) 3.1.3 y 3.7.1; integridad del dato (Acuerdo 001 de 2024, art. 4.3.1.8, num. 8).
- **Registros:** 19. Manual.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

#### AJ-14. Fecha final de los expedientes
- **Categoría:** N.
- **Hoy:** la columna «FECHA FINAL» está vacía en las 1.667 unidades. Un sumario o una querella se tramitan durante semanas o años.
- **Propuesta:** diligenciar la fecha del último documento del expediente en las unidades compuestas (AJ-10). En las simples, la fecha final es igual a la inicial y la calcula el sistema.
- **Fundamento:** ISAD(G) 3.1.3; FUID (fecha inicial y final de cada unidad); rotulación con fechas extremas (Acuerdo 001 de 2024, art. 4.3.1.8, num. 6).
- **Registros:** unos 1.150 expedientes. Manual, durante la revisión física o a partir de las digitalizaciones.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

#### AJ-15. Folios y volumen
- **Categoría:** N el número de folios; C el formato y la notación del vuelto.
- **Hoy:** el rango de folios está como texto («38- 45») o como número; en 734 filas el volumen es folio final menos folio inicial (le falta uno: «38-45» son 8 folios, no 7); 32 rangos usan la letra B; 25 casos con rangos vacíos, invertidos o que no cuadran. La foliación es continua dentro de cada legajo, no por expediente.
- **Propuesta:** tres campos: folio inicial, folio final y número de folios (calculado). Mantener la foliación por legajo como está (no refoliar). Unificar la notación de la cara posterior según D-07.
- **Fundamento:** foliación obligatoria (Acuerdo 001 de 2024, art. 4.3.1.8, num. 4); FUID (número total de folios); ISAD(G) 3.1.5.
- **Registros:** 1.667 (734 con corrección de volumen). Automático, con revisión de los 25 casos.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

#### AJ-16. Soporte
- **Categoría:** N.
- **Hoy:** «Papel» en 1.666 filas y «2» en la fila 1344 (el volumen quedó digitado en la columna de soporte).
- **Propuesta:** lista controlada (Anexo A); corregir la fila 1344 a «Papel» y revisar su volumen.
- **Fundamento:** FUID (campo soporte); ISAD(G) 3.1.5.
- **Registros:** 1. Automático.
- **Decisión:** ☐ Aprobado ☐ Rechazado

#### AJ-17. Productor: formas autorizadas
- **Categoría:** N que el productor sea correcto; R su forma autorizada.
- **Hoy:** 36 grafías para 12 formas reales (Anexo B): por ejemplo, «Secretaria de Gobierno » (934), «Municipio de El Carmen Secretaría de Gobierno » (132) y «Secretaría de Gobierno» (71) son la misma dependencia. El prefijo «Municipio de El Carmen de Viboral» se repite en todas las filas.
- **Propuesta:** una lista de formas autorizadas por dependencia, con sus variantes históricas como formas paralelas. En la unidad, el productor se hereda de la sección; solo se anota cuando difiere.
- **Fundamento:** ISAD(G) 3.2.1; ISAAR(CPF) (forma autorizada del nombre); regla de no repetición de ISAD(G).
- **Registros:** 1.667. Automático con la tabla del Anexo B.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

#### AJ-18. Información repetida en todas las filas
- **Categoría:** N (regla de no repetición de la norma técnica de descripción adoptada).
- **Hoy:** la forma de ingreso («Unidad documental, trasladada del depósito 2 al depósito 3 por Fondo Acumulado.») y la organización («Cronológica») se repiten idénticas en las 1.667 filas.
- **Propuesta:** registrar ese dato una sola vez en el nivel que corresponde: la historia de la custodia en el fondo (3.2.3); la organización en cada serie (3.3.4). En las unidades queda vacío.
- **Fundamento:** ISAD(G), regla de no repetición de la información; ISAD(G) 3.2.3, 3.2.4 y 3.3.4.
- **Registros:** 1.667. Automático.
- **Decisión:** ☐ Aprobado ☐ Rechazado

#### AJ-19. Área de control de la descripción
- **Categoría:** R.
- **Hoy:** la «Nota del archivista» mezcla nombres de quienes describieron («Franco, Paula», «Franco, Paula, Grisales, Adriana») con notas de contenido («Se anexan pruebas de la querella»). «Reglas y normas» y «Fecha de descripción» están vacías.
- **Propuesta:** quién describió y con qué fuentes en la nota del archivero (3.7.1); las notas de contenido en notas (3.6.1); la norma usada una sola vez en el fondo (3.7.2); la fecha de descripción la registra el sistema en cada cambio (3.7.3).
- **Fundamento:** ISAD(G) 3.6.1, 3.7.1, 3.7.2 y 3.7.3.
- **Registros:** 13 notas; fondo. Automático y manual.
- **Decisión:** ☐ Aprobado ☐ Rechazado

#### AJ-20. Estado de conservación
- **Categoría:** R.
- **Hoy:** «Características físicas» vacía en todas las filas.
- **Propuesta:** registrar el estado con la lista del Anexo A (bueno, regular, malo) y los deterioros observados (biológico, químico, físico), empezando por las unidades que se consulten o digitalicen.
- **Fundamento:** ISAD(G) 3.4.4; Sistema Integrado de Conservación (Acuerdo 001 de 2024, art. 6.1.1.1); tratamiento preferente de las series de conservación permanente (art. 4.5.3, parágrafo).
- **Registros:** progresivo. Manual.
- **Decisión:** ☐ Aprobado ☐ Rechazado

#### AJ-21. Títulos
- **Categoría:** N que exista título; C la fórmula.
- **Hoy:** los títulos siguen una fórmula consistente («Tipo documental, sobre/por asunto»). Uno está incompleto: «Querella de policía, sobre» (fila 305).
- **Propuesta:** adoptar la fórmula como regla del manual de descripción; completar la fila 305 contra el documento.
- **Fundamento:** ISAD(G) 3.1.2 (título formal o atribuido).
- **Registros:** 1. Manual.
- **Decisión:** ☐ Aprobado ☐ Rechazado

### C. Puntos de acceso

#### AJ-22. Personas, roles y cargos
- **Categoría:** R el control de autoridades; C la lista de roles y el formato.
- **Hoy:** 2.727 menciones en 1.522 filas con la forma «Apellido Nombre, rol», sin separar apellidos de nombres; 171 formas de escribir el rol («sindicado» 800, «ofendido» 644, «sindicados» 238, «ofendido;» 137, «ofendida» 98...); personas y cargos mezclados («agente de policía», «personero municipal», «tesorero de caminos»).
- **Propuesta:** una persona por línea, «Apellidos, Nombres», y el rol tomado de una lista controlada en singular (Anexo A). Los cargos van al campo de instituciones y cargos.
- **Fundamento:** ISAAR(CPF) (formas autorizadas de nombres de personas); control de autoridades como base de los puntos de acceso.
- **Registros:** 1.522. Automático en su mayor parte, con revisión de los casos ambiguos.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

#### AJ-23. Lugares
- **Categoría:** R el control de autoridades; C la lista de lugares.
- **Hoy:** 160 formas distintas en 514 filas. «El Carmen de Viboral» (284) y «Viboral» (6) conviven; «Feria de ganado de Rionegro» mezcla un evento con un lugar.
- **Propuesta:** lista de lugares con forma «Nombre (tipo), municipio», tomando los municipios de DIVIPOLA y las veredas del listado oficial del municipio. Los eventos pasan a temas.
- **Fundamento:** control de autoridades; DIVIPOLA (DANE).
- **Registros:** 514. Automático con revisión.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

#### AJ-24. Temas y tipos documentales
- **Categoría:** N el banco terminológico de tipos, series y subseries; C la lista de temas.
- **Hoy:** 894 combinaciones distintas en 1.663 filas, que mezclan el tema con el tipo documental («Camino de servidumbre - Querella de policía», «camino de servidumbre-querella de policia», «Caminos de servidumbre»...).
- **Propuesta:** separar el **tipo documental** (querella, sumario, decreto...), que pasa al BANTER, del **tema** (caminos de servidumbre, abigeato, lesiones personales...), que pasa a una lista de descriptores aprobada por el equipo.
- **Fundamento:** Decreto 1080 de 2015, art. 2.8.2.5.8, lit. g (bancos terminológicos de tipos, series y subseries); actividad 3.2 del cronograma (BANTER).
- **Registros:** 1.663. Automático con revisión.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

### D. Acceso y datos personales

#### AJ-25. Clasificación de acceso por serie (TCA)
- **Categoría:** N la TCA, el índice de información clasificada y reservada y la protección de datos sensibles; C el umbral concreto.
- **Hoy:** todas las descripciones son públicas en el sistema. Unas 1.157 unidades pertenecen a series de policía y justicia (sumarios, querellas, conminaciones, diligencias, denuncios, fianzas, juicios, exhortos), con nombres de sindicados y ofendidos; 305 sumarios son de 1950 en adelante. Hay asuntos sensibles, por ejemplo «Sumario por el delito de infanticidio» (1957).
- **Propuesta:**
  1. Elaborar la TCA por serie: series administrativas (decretos, resoluciones, acuerdos, actas, comunicaciones, contratos, cuentas) **públicas**.
  2. Series de policía y justicia: la descripción de la serie y de la unidad es **pública**; los **nombres de personas** y las imágenes digitales de unidades posteriores a un año de corte (a fijar por el equipo con concepto jurídico) se consultan solo en sala, y no aparecen en el catálogo público.
  3. Casos con datos sensibles (delitos sexuales, salud, menores de edad): **información clasificada** sin importar la fecha, salvo acceso con fines de investigación y supresión de identidad en lo que se publique.
  4. Publicar el índice de información clasificada y reservada.
- **Fundamento:** Decreto 1080 de 2015, art. 2.8.2.5.8, lit. i (TCA); Ley 1712 de 2014, art. 18 lit. a (intimidad) y parágrafo (duración ilimitada), y art. 20 (índice); Ley 1581 de 2012, arts. 5 y 6 lit. e (finalidad histórica con supresión de identidad); Ley 594 de 2000, arts. 27 y 28 (derecho de consulta; la reserva legal cesa a los 30 años, lo que no elimina la protección de la intimidad); Acuerdo 001 de 2024, art. 1.3.4, parágrafo, y art. 7.1.3, parágrafo 1, numeral 2 (versiones públicas que impidan la identificación de los titulares).
- **Registros:** todas las series. El sistema ya aplica niveles de acceso por registro; se agrega la regla por serie y año.
- **Decisión:** Año de corte: ______ ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Concepto jurídico: ☐ Solicitado ☐ Recibido

### E. Estructura física y captura

#### AJ-26. Ubicación topográfica en campos y signatura
- **Categoría:** C; la rotulación es N.
- **Hoy:** la ubicación está como texto libre dentro del código. 4 filas tienen un legajo distinto en la columna y en el texto de ubicación (filas 1263, 1264, 1417 y 1486). Dos filas no traen ubicación propia (13 y 1143) y se infirieron de las vecinas.
- **Propuesta:** campos separados y signatura topográfica según 4.6; revisar las 4 discrepancias de legajo y confirmar las 2 ubicaciones inferidas en el estante.
- **Fundamento:** rotulación con fondo, sección, serie, número de expediente, folios, fechas extremas, caja y carpeta (Acuerdo 001 de 2024, art. 4.3.1.8, num. 6); FUID (unidad de conservación).
- **Registros:** 1.667 automáticos; 6 manuales.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

#### AJ-27. Ordenación física: no reordenar todavía
- **Categoría:** N los dos principios en tensión; C la decisión.
- **Hoy:** las cajas guardan legajos numerados de 1 a 110 en orden aproximadamente cronológico, con varias series mezcladas en cada caja (entre 2 y 16).
- **Propuesta:** **no reordenar físicamente por series por ahora.** La clasificación por series se hace en la base de datos (el sistema localiza cada unidad y la ilumina en el estante, sin importar la serie). Antes de cualquier reordenación, la historia archivística debe establecer si el orden por legajos cronológicos es el orden original de la Alcaldía o uno impuesto en intervenciones posteriores. Si es original, se respeta. Si fue impuesto, la reordenación se planea después de aprobado el CCD, con su propio plan de trabajo.
- **Fundamento:** principio de orden original (Acuerdo 001 de 2024, art. 4.3.1.3); ordenación a partir de las series del CCD aprobado (arts. 4.3.1.5 y 4.3.1.8, parágrafo).
- **Registros:** ninguno por ahora.
- **Decisión:** ☐ No reordenar (recomendado) ☐ Reordenar después del CCD ☐ Otra. Observaciones: ____________________

#### AJ-28. Plantilla de captura y trazabilidad
- **Categoría:** C; la integridad del dato es N.
- **Hoy:** la matriz usa 26 filas de color como separadores de caja; la ubicación, la serie y el estado se deducen del formato o del texto (en la matriz del Fondo Juzgado, el estado se marca con colores de celda, que se pierden al importar).
- **Propuesta:** una plantilla única para los tres fondos, con una fila por unidad, sin filas separadoras, sin información en colores, con listas desplegables para los campos controlados y columnas propias para la ubicación (ya incluida en el paquete del sistema como `datos/plantilla_carga.xlsx`, que se ajustará a lo que se apruebe). El sistema guarda el archivo, la hoja y la fila de origen y el valor original de todo dato normalizado.
- **Fundamento:** autenticidad e integridad del almacenamiento (Acuerdo 001 de 2024, art. 4.3.1.8, num. 8); calidad del dato.
- **Registros:** aplica a toda captura futura y a los fondos Juzgado y Tesorería.
- **Decisión:** ☐ Aprobado ☐ Aprobado con cambios ☐ Rechazado. Observaciones: ____________________

---

## 6. Decisiones que debe tomar el equipo

| ID | Decisión | Opciones | Recomendación | Ajustes que dependen |
|---|---|---|---|---|
| D-01 | Entidad responsable del Fondo Alcaldía y forma de la custodia por el Instituto | Municipio (productor) con custodia del Instituto mediante acto o convenio / Instituto | Aclararlo por escrito: define quién aprueba el CCD, la TCA y la TVD, y la «forma de ingreso» del fondo | AJ-04, AJ-08, AJ-25 |
| D-02 | Tratamiento del Concejo, el Consejo Administrativo y la Junta Municipal de Caminos | Fondo propio / subfondo / sección del Fondo Alcaldía | Sección provisional hasta la historia institucional | AJ-06 |
| D-03 | Nombre oficial y sigla del repositorio | «Centro de Historia Municipal» (CHM) / «Archivo Histórico Municipal» / otra | Un solo nombre y una sola sigla para los tres fondos | AJ-03, AJ-02 |
| D-04 | Formato del código de referencia | A, B o C (ver AJ-02) | B: consecutivo permanente sin caja | AJ-02 |
| D-05 | Nombres y agrupación de series | Catálogo de 4.3.4 / agrupar 01, 03 y 04 en «Procesos policivos» | Catálogo de 4.3.4, con definiciones en el BANTER | AJ-09 |
| D-06 | Criterio de unidad simple o compuesta | Por serie / por número de folios / revisión individual | Por serie, con revisión de las series 07 y 15 | AJ-10, AJ-14 |
| D-07 | Notación de la cara posterior del folio | Conservar «B» / adoptar «v» (vuelto) | Confirmar primero qué significa «B» en la nota del archivista; luego una sola notación | AJ-15 |
| D-08 | Año de corte para nombres en series de policía y justicia | A definir con concepto jurídico | Definirlo antes de abrir el catálogo público | AJ-25 |
| D-09 | Ordenación física | No reordenar / reordenar después del CCD | No reordenar hasta conocer la historia archivística | AJ-27 |
| D-10 | Responsables de la historia institucional y de la revisión física | Nombres | — | AJ-05, AJ-08, AJ-13, AJ-14 |

---

## 7. Orden de implementación

| Fase | Ajustes | Requiere | Lo hace |
|---|---|---|---|
| 1. Sin tocar documentos, automático | AJ-01, AJ-02, AJ-03, AJ-12 (formatos legibles), AJ-15, AJ-16, AJ-17, AJ-18, AJ-19, AJ-22, AJ-23, AJ-24 (separación), AJ-26, AJ-28 | Aprobación del acta y decisiones D-03, D-04, D-07 | Componente de base de datos, con informe antes y después |
| 2. Revisión contra el documento | AJ-04, AJ-05, AJ-07, AJ-10, AJ-13, AJ-14, AJ-20, AJ-21 | Acceso al depósito y listas del Anexo C | Equipo de archivística; el sistema genera las listas de trabajo |
| 3. Instrumentos formales | AJ-06, AJ-08, AJ-09, AJ-11, AJ-25, AJ-27 | Historia institucional, D-01, D-02, D-08, concepto jurídico | Equipo; aprobación del Comité (sección 2.3) |

Los fondos Juzgado y Tesorería entran directamente con la estructura aprobada, usando la plantilla de AJ-28.

---

## 8. Formato de acta de aprobación

**Acta de revisión de la propuesta de estructura y normalización de datos, versión 1.0**

Fecha: ____________ Lugar: ____________

Asistentes:

| Nombre | Rol en el proyecto | Firma |
|---|---|---|
| | | |
| | | |
| | | |

Decisiones:

| Ajuste | Aprobado | Con cambios | Rechazado | Cambios u observaciones | Responsable |
|---|---|---|---|---|---|
| AJ-01 | ☐ | ☐ | ☐ | | |
| AJ-02 | ☐ | ☐ | ☐ | Opción: | |
| AJ-03 | ☐ | ☐ | ☐ | Nombre y sigla: | |
| AJ-04 | ☐ | ☐ | ☐ | | |
| AJ-05 | ☐ | ☐ | ☐ | | |
| AJ-06 | ☐ | ☐ | ☐ | | |
| AJ-07 | ☐ | ☐ | ☐ | | |
| AJ-08 | ☐ | ☐ | ☐ | | |
| AJ-09 | ☐ | ☐ | ☐ | | |
| AJ-10 | ☐ | ☐ | ☐ | | |
| AJ-11 | ☐ | ☐ | ☐ | | |
| AJ-12 | ☐ | ☐ | ☐ | | |
| AJ-13 | ☐ | ☐ | ☐ | | |
| AJ-14 | ☐ | ☐ | ☐ | | |
| AJ-15 | ☐ | ☐ | ☐ | Notación: | |
| AJ-16 | ☐ | ☐ | ☐ | | |
| AJ-17 | ☐ | ☐ | ☐ | | |
| AJ-18 | ☐ | ☐ | ☐ | | |
| AJ-19 | ☐ | ☐ | ☐ | | |
| AJ-20 | ☐ | ☐ | ☐ | | |
| AJ-21 | ☐ | ☐ | ☐ | | |
| AJ-22 | ☐ | ☐ | ☐ | | |
| AJ-23 | ☐ | ☐ | ☐ | | |
| AJ-24 | ☐ | ☐ | ☐ | | |
| AJ-25 | ☐ | ☐ | ☐ | Año de corte: | |
| AJ-26 | ☐ | ☐ | ☐ | | |
| AJ-27 | ☐ | ☐ | ☐ | | |
| AJ-28 | ☐ | ☐ | ☐ | | |

Decisiones D-01 a D-10: ____________________________________________

Próxima revisión: ____________

---

## 9. Anexos

### Anexo A. Listas controladas propuestas

**Nivel de descripción [N]:** Fondo · Subfondo · Sección · Subsección · Serie · Subserie · Unidad documental compuesta · Unidad documental simple.

**Soporte [N]:** Papel · Pergamino · Fotografía · Plano · Microfilme · Digital (nacido digital) · Otro (especificar).

**Condiciones de acceso [N]:** Pública · Pública con datos protegidos (consulta en sala) · Clasificada (Ley 1712, art. 18) · Reservada (Ley 1712, art. 19). Siempre con fundamento.

**Disposición final [N si hay TVD]:** Conservación total · Selección · Microfilmación o digitalización · Eliminación. Para el archivo histórico: conservación total.

**Estado de conservación [R]:** Bueno · Regular · Malo. Deterioros: biológico (hongos, insectos, roedores) · químico (oxidación de tintas, acidez) · físico (rasgaduras, faltantes, dobleces, humedad) · intervenciones previas (cintas, ganchos metálicos).

**Disponibilidad [C]:** Disponible · En consulta o préstamo · En restauración o digitalización · No localizado.

**Roles de personas [C]:** Sindicado · Ofendido · Querellante · Querellado · Denunciante · Denunciado · Solicitante · Testigo · Declarante · Fiador · Occiso · Comprador · Vendedor · Heredero · Propietario · Apoderado · Otro (especificar). El género y el número no se codifican en el rol; si importa, va en la nota.

### Anexo B. Equivalencias del productor (36 grafías → 12 formas)

| Forma autorizada propuesta | Grafías encontradas en la matriz | Unidades |
|---|---|---|
| Secretaría de Gobierno | «..., Secretaria de Gobierno » (934); «Municipio de El Carmen Secretaría de Gobierno » (132); «..., Secretaría de Gobierno» (71); «..., Secretaría de Gobierno » (48); «...,  Secretaría de Gobierno » (21); «..., Secretaria de Gobierno» (9); «..., Secretaria de Gobierno  » (2) | 1.217 |
| Alcaldía Municipal (Despacho del Alcalde) | «..., Alcaldía Municipal » (232); «..., Alcaldía municipal» (60); «..., Alcaldía Municipal  » (31); «..., Alcaldía Municipal» (24); «..., Alcaldia Municipal » (12); «...,  Alcaldía Municipal » (6); «... Viboral. Alcaldía Municipal  » (4); «..., Alcaldía Municipal.» (3); «..., Alcaldía Municipal   » (1); «..., Alcalde Municipal » (1) | 374 |
| Concejo Municipal | «..., Concejo Municipal » (13); «..., Concejo Municipal» (9); «..., Concejo  Municipal » (9); «Municipio de El Carmen, Concejo Municipal » (3); «..., Concejo Municipal  » (2); «... Viboral. Concejo Municipal » (1) | 37 |
| Consejo Administrativo Municipal | «..., Consejo Administrativo Municipal » (2) | 2 |
| Junta Municipal de Caminos | «..., Junta de Caminos» (14); «Municipio de El Carmen, Junta Municipal de Caminos» (1); «Municipio de El Carmen, Junta de Caminos » (1) | 16 |
| Tesorería Municipal de Caminos | «..., Tesorería municipal de Caminos» (3); «Municipio de El Carmen, Tesorería municipal de Caminos» (1) | 4 |
| Secretaría de Hacienda | «..., Secretaría de Hacienda » (4); «..., Secretaría de Hacienda  » (1) | 5 |
| Notaría | «..., Notaría» (2) — revisar (AJ-07) | 2 |
| Presidencia de la República | «..., Presidencia de la República» (2) — revisar (AJ-07) | 2 |
| Planeación Municipal | «..., Planeación Municipal» (1) — revisar (AJ-07) | 1 |
| Secretaría de Educación | «..., Secretaria de Educación » (1) | 1 |
| Incompleto | «Municipio de El Carmen de Viboral,» (6) — revisar (AJ-07) | 6 |
| **Total** | | **1.667** |

«...» equivale a «Municipio de El Carmen de Viboral». Las comillas conservan los espacios sobrantes tal como están en la matriz.

### Anexo C. Fechas para revisar contra el documento

Las filas corresponden a la hoja UNIDAD DOCUMENTAL de la matriz. «Lectura probable» es lo que sugiere el propio texto; «contexto» es la mediana de los años de las filas vecinas. Ninguna se aplica sin confirmación.

**C.1 Imposibles o fuera de rango (11)**

| Fila | Valor en la matriz | Unidad | Lectura probable | Contexto |
|---|---|---|---|---|
| 166 | 2008-03-15 | Sumario de instrucción, por delito de juegos prohibidos | — | 1916 |
| 185 | 0196-01-22 | Querella de policía, sobre invasión de terrenos | 1916-01-22 | 1916 |
| 241 | 22/021916 | Querella de policía, sobre atropellamiento de propiedad | 1916-02-22 | 1916 |
| 270 | 0199-03-01 | Querella de policía, sobre perjuicios causados | 1919-03-01 | 1919 |
| 730 | 0148-06-17 | Sumario por violación de conminación | 1948-06-17 | 1947 |
| 832 | 1592-01-28 | Sumario por el delito de calumnia | 1952-01-28 | 1952 |
| 1265 | 28/061929 | Solicitud para presentaciones cinematográficas | 1929-06-28 | 1959 (no coincide: revisar) |
| 1443 | 1598-11-16 | Sumario por el delito de lesiones personales | 1958-11-16 | 1958 |
| 1486 | 0159-10-18 | Solicitud de desglose de escritura | 1959-10-18 | 1959 |
| 1613 | 0970-06-25 | Informe de servicios y suministros para la Cooperativa | 1970-06-25 | 1967 |
| 1652 | 21/111959 | Querella civil de policía, sobre división de aguas | 1959-11-21 | 1959 |

**C.2 Día o mes imposible (4)**

| Fila | Valor | Observación |
|---|---|---|
| 137 | 0405/1913 | ¿04/05/1913? Falta una barra |
| 180 | 14/16/1916 | No existe el mes 16 |
| 191 | 00/09/1916 | No existe el día 00 |
| 1358 | 31/06/1956 | Junio no tiene 31 días |

**C.3 Vacías (4):** filas 93, 134, 181 y 275.

**C.4 Formatos mezclados con lectura clara (19)**

| Fila | Valor | Lectura |
|---|---|---|
| 303 | 1927. | 1927 |
| 346 | 01/16/1939 | 1939-01-16 (mes/día) |
| 358 | 01-07/09/1939 | 1939-09-01 a 1939-09-07 |
| 388 | /1939 | 1939 |
| 418 | 01/15/1928 | 1928-01-15 (mes/día) |
| 423 | 1402/1928 | 1928-02-14 |
| 468 | /1942 | 1942 |
| 525 | /1945 | 1945 |
| 531 | 04/011/1945 | 1945-11-04 |
| 535 | /1946 | 1946 |
| 544 | /1945 | 1945 |
| 556 | 20/05 /1944 | 1944-05-20 |
| 561 | /1943 | 1943 |
| 701 | 02/02//1947 | 1947-02-02 |
| 1202 | 1956/ | 1956 |
| 1321 | 1958* | 1958 (¿el asterisco indica fecha atribuida?) |
| 1324 | 1958* | 1958 (ídem) |
| 1373 | 01/24/1953 | 1953-01-24 (mes/día) |
| 1542 | /11/1960 | noviembre de 1960 |

**C.5 «SIN FECHA» (16):** se registran como «s. f.».

**C.6 Posteriores al cierre declarado del fondo (20):** 10 unidades de 1971 y 10 de 1974. No son errores de digitación; se resuelven con AJ-05.

### Anexo D. Glosario breve

- **Fondo acumulado:** conjunto de documentos reunidos sin criterios archivísticos de organización ni conservación. Su valoración se rige por los artículos 5.2.1 a 5.2.7 (Título 5, Capítulo 2) del Acuerdo 001 de 2024.
- **Procedencia:** principio según el cual los documentos de un productor no se mezclan con los de otro y se clasifican según su estructura orgánico-funcional.
- **Orden original:** principio según el cual se conserva la secuencia en que los documentos se produjeron y tramitaron.
- **Unidad documental compuesta (expediente):** conjunto de documentos de un mismo trámite. **Simple:** un solo documento.
- **Punto de acceso:** nombre, lugar o tema por el que se busca una descripción.
- **Forma autorizada:** forma normalizada de un nombre, que se usa siempre igual; las variantes se registran como formas paralelas.
- **BANTER:** banco terminológico de tipos, series y subseries documentales.
- **TCA:** Tabla de Control de Acceso: define por serie las condiciones de acceso y su fundamento.
- **Signatura topográfica:** código corto que indica dónde está físicamente una unidad.

---

## 10. Fuentes

- Ley 594 de 2000, Ley General de Archivos. Gestor Normativo CRA: https://normas.cra.gov.co/gestor/docs/ley_0594_2000.htm
- Decreto 2609 de 2012, art. 8, compilado en el art. 2.8.2.5.8 del Decreto 1080 de 2015: https://jurinfo.jep.gov.co/Normograma/Compilacion/docs/decreto_2609_2012.htm
- Acuerdo AGN 001 de 2024, Acuerdo Único de la Función Archivística. Texto compilado: https://normas.cra.gov.co/Gestor/docs/acuerdo_archivo_0001_2024.htm. Texto oficial firmado (AGN): https://normativa.archivogeneral.gov.co/wp-content/uploads/2024/04/2024-02_29_AcuerdoAGN-FIRMADO.pdf
- Estado de vigencia de los Acuerdos 005 de 2013, 002 de 2004 y 004 de 2019 (derogados por el Acuerdo 001 de 2024): https://normativa.archivogeneral.gov.co/acuerdo-005-de-2013/ · https://normativa.archivogeneral.gov.co/acuerdo-002-de-2014-2/ · https://normativa.archivogeneral.gov.co/acuerdo-004-de-2019/
- Ley 1712 de 2014: https://normas.cra.gov.co/gestor/docs/ley_1712_2014.htm
- Ley 1581 de 2012: https://normas.cra.gov.co/gestor/docs/ley_1581_2012.htm
- ISAD(G), Norma Internacional General de Descripción Archivística, 2.ª ed. (CIA, 2000); texto de referencia en español: https://file.adabi.org.mx/recursos/publicaciones/articulos_especiales/archivistica/civil/articulos/normaInternacionalGeneral.pdf
- Instructivo del Formato Único de Inventario Documental (AGN), versión publicada por la Universidad de los Llanos: https://www.unillanos.edu.co/documentos/archivo/formato_unico_inventario_instructivo.pdf
- DIVIPOLA, código 05148 El Carmen de Viboral: https://citypopulation.de/en/colombia/admin/antioquia/05148__el_carmen_de_viboral
- Datos: matriz «2026-11-06 Cuadro de Clasificación Documental Fondo Alcaldía.xlsx», analizada con el importador del SGD Acervo v1.0.0 el 8 de noviembre de 2026.
