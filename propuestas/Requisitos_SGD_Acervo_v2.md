# Requisitos del SGD Acervo, consolidado v2

**Proyecto:** Sistema de gestión del Acervo Histórico, Instituto de Cultura de El Carmen de Viboral (Proyecto Archivo 2026)
**Responsable:** James Mosquera Rentería, componente de sistemas y base de datos
**Fecha:** 24 de noviembre de 2026
**Estado:** base para programar la versión 2. El 25 de noviembre Daniel resolvió las preguntas 8.1, 8.2 y 8.7 (código de referencia, ubicación física y subsecciones). Las demás de la sección 8 quedan para el acta o para su decisión.

## 0. De dónde sale este documento

| Fuente | Fecha | Qué aporta |
|---|---|---|
| Instrucción maestra del SGD (versión Slim Offline) | 8-nov | Objetivo, ISO 30301, SQLite, hardware de bajo consumo, navegación lumínica, IA local, un solo administrador, documentación integrada, personalización de la interfaz |
| Análisis de alcance (`analisis_alcance_base_datos_ICPA.md`) | 3-nov | Entregables del cronograma, protocolo PRO-SEG-01, normativa, datos existentes, fondo Colonia fuera de alcance, licencia |
| Plan de ejecución (documento del proyecto) | 3-nov | Criterios de éxito, 14 módulos del núcleo, modelo de datos, migración, cronograma, pruebas, riesgos |
| Decisiones v1.0 y v1.1 (`sgd_acervo_v1_decisiones.md`) | 8 y 13-nov | Stack, hardware real, MVP sin compras, vista de sala en pantalla, plano del depósito |
| Conversación «Tamaño del fondo» | 23-nov | Medidas de la pared y de las cajas, tramo de LED por caja |
| Respuestas del equipo técnico al cuestionario (archivista, historiadores, auxiliar de laboratorio) | 24-nov | Estructura final de los datos (P01 a P33) |
| Referencias de interfaz enviadas por el equipo | 24-nov | Buscador y ficha: Archivo Histórico de Medellín (Janium), PARES, Archivo Histórico del Banco de la República (SARIP) |

**Punto de partida:** la versión 1.1.0 ya existe. Usa Django 5.2, SQLite y waitress, pasa 39 pruebas y tiene cargado el Fondo Alcaldía (1.667 unidades). La versión 2 es la 1.1.0 más las decisiones del equipo y el buscador nuevo.

## 1. Reglas permanentes

1. **Solo local.** El sistema no funciona en la nube. Todo corre en los equipos del ICPA sin internet, incluidos los módulos de luz e IA. El «acceso libre» se cumple con consulta en sala y en la red local.
2. **Hardware MVP.** Corre en el servidor actual, sin compras: no hay UPS, ni discos de respaldo comprados, ni Raspberry Pi, ni tira LED. La localización se muestra en pantalla con la vista de sala. El soporte de LED queda en el código, apagado.
3. **Funciona completo con los módulos de luz e IA apagados.**
4. **La IA interpreta y la base de datos responde.** Lo que produce la IA es un borrador que una persona valida.
5. **Nada se corrige en silencio.** Todo dato normalizado guarda su valor original, el archivo, la hoja y la fila de origen, quién lo cambió y cuándo.
6. **Ninguna credencial** en el código, en el paquete ni en la documentación.
7. **Los datos son 100 % del ICPA**, con exportación en formatos abiertos.
8. **Licencia (decisión del 2026-11-26):** el autor, James Mosquera Rentería, cede por escrito al Instituto la totalidad de los derechos patrimoniales. El Instituto, como titular, decide si el software es solo para su uso o si lo publica con AGPL-3.0. La cesión y el software se registran en la DNDA.
9. **Reutilizable.** La aplicación `acervo` migra a PostgreSQL sin cambios y exporta JSON `sgd-acervo/1`.

## 2. Entregables del cronograma que dependen del sistema

| Act. | Entregable | Fecha | Estado |
|---|---|---|---|
| 5.2 | Informe de evaluación de la base existente | 22-nov | Por confirmar si se entregó |
| 5.3 | Apoyo a la ordenación: rótulos de caja | 22-nov | Falta. La v1.1.0 no genera rótulos |
| 5.8 | Sistema de Gestión de Archivo de los 8 ml, de fondo a unidad | **29-nov** | v1.1.0 funciona; necesita la estructura nueva (sección 4) |
| 5.6 | CCD exportado | **6-dic** | Ver la pregunta 8.3 |
| 5.1 | FUID físico y digital | 6-dic | La exportación existe; falta ajustarla a la estructura nueva |
| 3.2 | BANTER digital | 6-dic | Parcial |
| 5.7 | TCA y protocolo de acceso | 6-dic | Parcial: nivel por unidad; falta la marca «datos sensibles» |
| 7 | Sistema de consulta «como ICA-AtoM», de acceso libre | **13-dic** | Buscador y ficha por rehacer (sección 5) |
| 7.1 | Respaldo en disco externo | 13-dic | Respaldo verificable listo |
| 16.1 | Base respaldada y Plan de Gestión Documental | **13-dic** | Paquete y evidencias al cierre |

Las funciones se congelan el 7 de diciembre. Después de esa fecha solo hay pruebas, documentación y entrega.

## 3. Requisitos funcionales del núcleo

Estado frente a la v1.1.0: **Hecho**, **Parcial**, **Falta**, **Cambia** (está hecho, pero el equipo lo cambió).

| ID | Requisito | Origen | Estado |
|---|---|---|---|
| RF-01 | Descripción multinivel ISAD(G) / NTC 4095: fondo, sección, subsección, serie, subserie, unidad compuesta y unidad simple | Cronograma 5 y 5.8 | Cambia: estructura nueva en 4.1 |
| RF-02 | Cuadro de clasificación navegable y exportable | 5.6 | Cambia: sin codificación numérica (4.1) |
| RF-03 | Ubicación física en campos separados, con signatura corta | 5.3, P30 | Cambia: formato ES-CU-EN y nivel «cuerpo» (4.3) |
| RF-04 | Inventario en formato FUID | 5.1 | Hecho; ajustar a la estructura nueva |
| RF-05 | Vocabulario controlado (BANTER) y listas editables | 3.2, P21 | Parcial: las listas deben poder ampliarse desde el sistema |
| RF-06 | Índices de personas, lugares y temas | Plan, P26 a P28 | Cambia: reglas nuevas en 4.5 |
| RF-07 | Objetos digitales con huella SHA-256 y verificación de integridad | Plan; Ley 594, art. 19 | Hecho |
| RF-08 | Búsqueda simple, avanzada, por número y por índices | 7, referencias del equipo | Parcial: se rehace (sección 5) |
| RF-09 | Acceso: todo público salvo los casos con datos sensibles | 5.7, P29 | Parcial: falta la marca por unidad |
| RF-10 | Bitácora encadenada: quién cambió qué y cuándo | Plan, ISO 30301 | Hecho |
| RF-11 | Respaldo y restauración probados dos veces | 7.1, PRO-SEG-01 | Hecho; faltan las pruebas formales |
| RF-12 | Exportación: CSV para AtoM, catálogo HTML, JSON y EAD | 7, ficha tipo PARES | Parcial: falta EAD |
| RF-13 | Estadísticas de avance para los informes mensuales | 16 | Hecho |
| RF-14 | Importación con la plantilla única: Juzgado y Tesorería | P33, plan | Parcial: la plantilla existe; faltan las dos matrices |
| RF-15 | Calidad de datos: tabla de excepciones que el archivista resuelve | Plan | Hecho |
| RF-16 | Documentación dentro del sistema: arquitectura, manual y análisis del acervo | Instrucción maestra 7 | Hecho; actualizar |
| RF-17 | Personalización: logo, colores, fondo, tema claro u oscuro | Instrucción maestra 8 | Hecho |
| RF-18 | Navegación lumínica: vista de sala en pantalla ahora y tira LED en la estantería después, con el mismo estado | Instrucción maestra 4, decisión del 13-nov | Pantalla hecha; el mapa de LED pasa de estante a cuerpo (4.3) |
| RF-19 | IA local: intérprete por reglas y modelo pequeño opcional | Instrucción maestra 5 | Hecho por reglas; el modelo depende del equipo |
| RF-20 | Rótulos de caja (y código QR) generados desde el sistema | 5.3 | Falta |
| RF-21 | Valoración y disposición: conservación total | Plan | Hecho |
| RF-22 | Descripción de fondo, sección y serie: el sistema calcula fechas y volumen, y el equipo redacta | P10, P14, P15 | Parcial |

## 4. Estructura de datos decidida por el equipo (24-nov)

### 4.1 Jerarquía y clasificación

```
Archivo Histórico de El Carmen de Viboral (AHCV)
└── Fondo Alcaldía                                  (P03)
    └── Sección: Despacho del Alcalde
        ├── Subsección: Misceláneo
        ├── Subsección: Judicial                    (antes «Fondo Juzgado»)
        └── Subsección: Tesorería                   (antes «Fondo Tesorería»)
```

- **Cada unidad va a la subsección de la matriz de la que viene, no a la que sugiera su contenido (decisión 8.7):**
  - Las 1.667 unidades de la matriz Alcaldía van a **Misceláneo**, incluidas las querellas y los sumarios que tramitó la autoridad municipal.
  - La matriz del Juzgado va a **Judicial** y la de Tesorería a **Tesorería**.
  - Así se respeta el orden físico, que no se toca (P32), y la estructura sigue siendo provisional hasta la historia institucional (P06).
- Concejo, Consejo Administrativo y Junta de Caminos **no** tienen subsección por ahora (P04).
- Las subsecciones y secciones definitivas salen de la historia institucional al final del proyecto. Mientras tanto son **provisionales**, y Yeison entrega la estructura (P02, P06).
- **No se codifican secciones ni series.** El equipo considera que la codificación es propia de los archivos centrales (P06 a P08). El CCD se muestra y exporta por nombres; el campo de código queda opcional.
- Un documento recibido de otra entidad va en la serie de la dependencia que lo recibió. No existe una sección «de otras entidades» (P05).
- El Municipio es el responsable y propietario del fondo. La custodia del Centro de Historia consta en un acta de ingreso; no hay resolución de traslado. Según el equipo, la aprobación del CCD no aplica al material existente, solo a ingresos nuevos (P01).

### 4.2 Identificación

- **Repositorio:** Archivo Histórico de El Carmen de Viboral, sigla **AHCV** (P13).
- **Código de referencia (decisión 8.1):** se conserva el esquema del equipo, país-departamento-repositorio-fondo-caja-legajo (P11, P12), con dos segmentos más:

  `CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-001`

  | Segmento | Valor |
  |---|---|
  | CO170 | Colombia |
  | AN | Antioquia |
  | AHCV | Archivo Histórico de El Carmen de Viboral |
  | ALCALDIA | Fondo |
  | **MIS / JUD / TES** | **Subsección: Misceláneo, Judicial o Tesorería** |
  | C0001 | Caja, con cuatro dígitos |
  | 0001 | Legajo, con cuatro dígitos; «0000» si la matriz no trae legajo |
  | **001** | **Consecutivo de la unidad dentro del legajo** |

  - **Por qué el consecutivo:** sin él, el código nombra un legajo, no una unidad. Las 1.667 unidades de la matriz Alcaldía comparten 83 combinaciones de caja y legajo, con una mediana de 17 unidades por legajo y hasta 80 en uno. Con el consecutivo, los 1.667 códigos son distintos (comprobado sobre la matriz).
  - **Por qué la subsección:** al quedar un solo fondo, los números de caja de las tres matrices se repiten. El Juzgado numera sus 22 cajas desde la 01 y Tesorería usa las cajas 3 a 35, los mismos números que la Alcaldía (1 a 29). Sin la sigla, «caja 1» de Misceláneo y «caja 1» de Judicial darían el mismo código. La sigla además deja ver la jerarquía en el código, sin numerar el CCD.
  - **Cómo se asigna el consecutivo:** se ordenan las unidades del legajo por folio inicial y, si empatan, por la fila de la matriz. Se asigna una vez y no se recalcula. Si el Juzgado numera sus documentos dentro de la caja («Doc.01»), ese número es el consecutivo y el legajo va «0000».
  - **El código anterior se conserva** en su propio campo. Ejemplos sobre la matriz:
    - La fila 13 (`CO170-AN-AHCV-ALCALDIA-C0001-0001`, folios 1-2) pasa a `CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-001`.
    - La fila 14 (folio 3, mismo legajo) pasa a `…-MIS-C0001-0001-002`.
  - Como decidió el equipo, el código cambia si una unidad cambia de caja o de legajo (P12). El identificador interno de la base no cambia nunca.
- **Unidad simple o compuesta:** se revisa una por una (P09). Criterio del equipo:
  - Es **compuesta** si trata el mismo tema y los mismos individuos, aunque tenga saltos en el tiempo o pase por distintas instancias administrativas.
  - Si un mismo caso está partido en varias partes, en cajas distintas, **cada parte es una unidad simple**.

### 4.3 Ubicación física

- Campos separados y una signatura corta (P30).
- Formato del equipo: **ESTANTE (ES) – CUERPO (CU) – ENTREPAÑO (EN)**, por ejemplo `ES1-CU1-EN1` (P11). La caja y el legajo van en el código de referencia.
- **Definiciones (decisión 8.2):**
  - **Estante:** el tramo completo de estantería, con el número que usa el depósito. La pared de la foto es el **Estante 2** de la matriz.
    - *Actualización del 2026-11-26:* la matriz del equipo del 2026-11-23 escribe la columna UBICACIÓN como `ES1-CU1-EN1`. Daniel decidió que la pared es el **ES1** en la signatura. El «Estante 2» de los códigos viejos se lee como el mismo estante, porque no se movió nada (P32).
  - **Cuerpo:** cada módulo vertical de ese tramo, numerado de izquierda a derecha. La pared de la foto tiene 5 cuerpos.
  - **Entrepaño:** cada repisa del cuerpo, numerada de arriba hacia abajo, de 1 a 5.
  - Dentro del entrepaño, la caja ocupa una posición de 1 a 4, de izquierda a derecha. La posición sirve para la vista de sala; no va en la signatura.
  - El campo «cara» queda opcional, para estantes de doble cara. En este depósito no se usa.
- **Por qué esa lectura:** la matriz ubica el Fondo Alcaldía en «Estante 2, entrepaños 1 a 8», y un cuerpo tiene 5 entrepaños. Ocho entrepaños solo caben si la cuenta siguió del primer cuerpo al segundo. Con esa lectura, la caja 29, que la matriz pone en el entrepaño 8, queda en el entrepaño 3 del segundo cuerpo. Eso coincide con la respuesta P31 del equipo.
- **Conversión de la matriz Alcaldía:**

  | Matriz | Signatura | Cajas |
  |---|---|---|
  | Estante 2, entrepaños 1 a 5 | ES2-CU1-EN1 a ES2-CU1-EN5 | 1 a 20, cuatro por entrepaño |
  | Estante 2, entrepaño 6 | ES2-CU2-EN1 | 21, 23 y 24 |
  | Estante 2, entrepaño 7 | ES2-CU2-EN2 | 26 y 28 |
  | Estante 2, entrepaño 8 | ES2-CU2-EN3 | 29 |

  Las cajas 22, 25 y 27 no tienen unidades descritas. La vista de sala las dibuja como cajas sin registro. Los cuerpos 3 a 5 quedan para Judicial, Tesorería y lo que falta describir.
- **Luces en la estantería (fase futura, requisito desde el inicio).** Se va a instalar una tira LED, y el modelo de ubicación tiene que dejarla lista desde ya. Al pasar de «estante» a «cuerpo»:
  - **Parámetros por cuerpo:** cada cuerpo guarda su LED inicial, los LED por caja y la separación entre entrepaños. Hoy esos datos están en el estante.
  - **Excepción por caja:** cada caja conserva su LED inicial manual, por si no sigue el patrón del cuerpo.
  - **Valor por defecto: 13 LED por caja**, en lugar de 3. Sale de una tira de 60 LED/m y unos 22 cm de frente por caja Norma N.º 12.
  - **Dimensiones resultantes:** cerca de 54 LED por entrepaño y 270 por cuerpo; unos 22 a 23 m de tira para los 25 entrepaños de la pared.
  - **Una sola fuente de estado:** la vista de sala y la tira usan el mismo estado, así que lo que se ve en pantalla es lo que se enciende.
  - **Instalar sin programar:** basta conectar el microcontrolador (`firmware/`) y elegir el controlador serie o red en Configuración.
  - **Salvaguardas de conservación:** brillo máximo del 20 %, luz ámbar o blanco cálido, apagado automático y tira en el borde del entrepaño mirando al pasillo. La luz sobre las cajas se mide con el luxómetro del proyecto.
- **Verificación en sitio (no bloquea):** contar las cajas de los cuerpos 1 y 2 y confirmar que el cuerpo 1 es el de la izquierda. Toma unos 15 minutos. Si algo no coincide, se registra desde el sistema (*Estantería → Verificación en sitio*, desde el 2026-11-26) y el sistema recalcula las signaturas. Cada caja guarda su ubicación original de la matriz.
- No se reordena nada físicamente. El orden queda como está (P32).

### 4.4 Datos de cada unidad

| Dato | Regla |
|---|---|
| Fechas | AAAA-MM-DD; fechas parciales con la parte conocida; «s. f.» cuando no hay fecha (P16) |
| Fecha deducida por el archivista | Entre corchetes y con nota del archivero, por ejemplo [1916] (P17) |
| Fechas imposibles o vacías | Se revisan contra el original antes de corregir; el sistema solo propone (P18) |
| Fecha final | Si no tiene, se pone la misma fecha inicial (P19). El sistema marca que fue copiada |
| Folios | Recto (R) y vuelto (V). Sin letra se entiende recto (P20). Reemplaza la «B» actual |
| Listas controladas | Se aprueban las de soporte, nivel, conservación y disponibilidad. La de soporte debe poder ampliarse (VHS, microfilme, etc.) (P21) |
| Productor | Una forma autorizada por dependencia (P22) |
| Datos repetidos en todas las filas | Se registran una vez, en el nivel que corresponde (P23) |
| Notas | No se aprobó separar la nota del archivero. Las condiciones físicas van en «Observaciones» (P24). Ver la pregunta 8.5 |
| Título | Lo decide el historiador. No se impone la fórmula «Tipo, sobre asunto» (P25) |
| Fechas extremas del fondo | Las del material descrito, calculadas al cerrar la descripción (P15) |
| Descripción del fondo | Se corrige como se propuso: encabezado, título, volumen e historia archivística (P14) |

### 4.5 Personas, lugares y temas

- **Personas (P26):** una por línea con la forma `Apellidos, Nombres (Cargo/rol)`. Los roles y cargos **no** se estandarizan: se guardan tal como los escribe el descriptor. El índice de personas busca por nombre sin importar el rol.
- **Lugares (P27):** una ruta separada por «/», de lo general a lo particular, sin tipos de lugar. Ejemplo: `El Carmen de Viboral/ La Chapa/ Santo Domingo/ Quebrada la Paloma/ Finca la Linda`. El sistema guarda cada tramo para que se pueda buscar por cualquiera y arma con las rutas un índice geográfico en árbol.
- **Temas (P28):** el tema y el tipo documental siguen juntos, como hoy. Se pueden poner en líneas separadas, pero no se pierde la información.

### 4.6 Acceso

- **Todo es público salvo los casos con datos sensibles (P29).** No hay año de corte.
- Cada unidad tiene una marca «contiene datos sensibles» con su motivo. Una unidad marcada se describe en el catálogo sin los nombres de las personas, y su consulta completa es en sala.
- La marca la pone el archivista. El sistema puede sugerir casos por palabras clave (delitos sexuales, menores de edad, salud), pero no los marca solo.

## 5. Buscador y ficha de consulta (referencias del equipo)

Revisé las tres referencias en el navegador. La página de resultados del Banco de la República no la pude ver por dentro, porque pide aceptar sus términos y cookies; para ese punto sigo lo que el equipo describió, más su formulario de búsqueda avanzada, que sí está a la vista.

### 5.1 Lo que gustó de cada referencia

| Referencia | Qué tomar |
|---|---|
| Archivo Histórico de Medellín (Janium) | Búsqueda avanzada en filas: cada fila tiene un campo y un operador Y/O/NO. Restricción por fondo. Búsqueda por número de ficha. «Explora nuestros fondos». Resultados con el término resaltado, «1 al 50 de 169», salto a página y casillas para armar una selección |
| PARES (ficha de unidad) | Encabezado con el título y el archivo. Acciones Imprimir, Exportar EAD y Añadir a agenda. Áreas ISAD(G) en bloques con «etiqueta: valor». «Situación en el cuadro de clasificación». Soporte y volumen en una línea. Índices de descripción como enlaces. Condiciones de acceso y reproducción, lengua y tipo de escritura, estado de conservación y notas |
| Archivo Histórico del Banco de la República (SARIP) | Filtros que se suman sin borrar la búsqueda anterior. Búsqueda avanzada por campo (Todo, Título/Asunto, Tipo documental, Productores, Historia institucional, Alcance y contenido) con Y/O, rango de fechas, orden por título o por fecha, y selección de fondos. Favoritos |

### 5.2 Requisitos del buscador

| ID | Requisito |
|---|---|
| B-01 | **Búsqueda rápida:** una caja de texto, sin importar tildes ni mayúsculas, con restricción opcional por fondo o subsección |
| B-02 | **Búsqueda avanzada:** filas que se pueden agregar, cada una con un campo y un operador Y/O/NO. Campos: Todo, Título, Alcance y contenido, Personas, Lugares, Temas, Productor, Notas y Código de referencia. Rango de fechas desde y hasta. Restricción por fondo, sección y subsección. Orden por pertinencia, título o fecha |
| B-03 | **Búsqueda por número:** código de referencia, signatura, o caja y legajo |
| B-04 | **Resultados:** «1 a 50 de 169», paginación con salto a página y el término resaltado. Cada resultado muestra título, fechas, código, folios, ubicación y disponibilidad |
| B-05 | **Refinar sin perder la búsqueda:** facetas (subsección, década, tema, lugar, persona, nivel y soporte) que se suman como etiquetas, y cada etiqueta se quita con una «x». También se puede buscar dentro de los resultados. La dirección de la página conserva todo, así que el botón Atrás funciona y la búsqueda se puede guardar o compartir en la red local |
| B-06 | **Selección («mi lista»):** marcar resultados, verla, imprimirla y exportarla (CSV o PDF) para preparar una consulta en sala |
| B-07 | **Explorar fondos:** el árbol Fondo › Sección › Subsección › Serie, con conteos |
| B-08 | **Índices:** personas, lugares (árbol de rutas) y temas en orden alfabético, cada entrada con su conteo y enlace a la búsqueda |

### 5.3 Requisitos de la ficha

| ID | Requisito |
|---|---|
| F-01 | Encabezado con el título y la ruta «AHCV › Fondo Alcaldía › Despacho del Alcalde › Subsección», donde cada tramo es un enlace |
| F-02 | Acciones: Imprimir (vista de impresión limpia), Exportar (EAD y CSV), Añadir a mi lista, Copiar enlace permanente y Ver en la estantería |
| F-03 | Áreas ISAD(G) en bloques: Identificación, Contexto, Contenido y estructura, Acceso y uso, Documentación asociada, Notas y Control. Solo se muestran los campos que tienen dato |
| F-04 | Línea de soporte y volumen, por ejemplo «1 expediente en papel, 12 folios (f. 38R a 45V)» |
| F-05 | Índices de descripción (personas, lugares y temas) como enlaces que lanzan una búsqueda |
| F-06 | Condiciones de acceso: «Pública» o «Contiene datos sensibles: consulta en sala». En una ficha marcada, el catálogo público oculta los nombres |
| F-07 | Lengua y tipo de escritura (por ejemplo, manuscrita o mecanografiada) y estado de conservación |
| F-08 | Objetos digitales, si hay: miniatura y visor |

**Dónde corre:** la consulta pública usa el mismo servidor en la red local, en modo de solo lectura. El catálogo HTML estático se mantiene como exportación secundaria, con búsqueda simple y la ficha.

## 6. Requisitos no funcionales

| ID | Requisito |
|---|---|
| RNF-01 | Corre en el HP ProLiant ML110 Gen9 (Xeon E5-2603 v3, 8 GB, Windows Server 2012 R2) con Python 3.11 a 3.13 portable, y también en Linux o Raspberry Pi |
| RNF-02 | La búsqueda sobre todo el acervo (unas 4.100 unidades) responde en menos de 1 segundo, sin importar tildes |
| RNF-03 | Se instala sin internet, en menos de 10 minutos, desde una memoria o un disco |
| RNF-04 | La restauración se prueba dos veces: durante la ejecución y al cierre |
| RNF-05 | Integridad referencial: no se puede borrar un nivel que tenga hijos |
| RNF-06 | Evidencias PRO-SEG-01 con el nombre `AAAA-MM-DD_ACT-###_TIPO_DESCRIPCION_DG_V##.ext`: modelo, diccionario de datos, versión, registro de pruebas, manual y respaldo |
| RNF-07 | Interfaz limpia, legible y personalizable. La vista de sala sigue la foto del depósito |
| RNF-08 | Correspondencia con ISO 30301 documentada: el sistema aporta controles y evidencias; la política es del ICPA |

## 7. Usuarios

- **Instrucción maestra:** un único perfil de administrador, sin roles complejos.
- **Plan de ejecución:** cuatro roles (Administrador, Archivista, Descriptor y Consulta).
- **v1.1.0:** un administrador más consulta pública anónima de solo lectura.

La decisión está pendiente en la pregunta 8.6.

## 8. Preguntas que hay que cerrar antes de programar

**8.1 Código de referencia único. Resuelta el 25-nov:** se agregan la sigla de la subsección y el consecutivo de unidad (ver 4.2).

**8.2 Qué es un «cuerpo». Resuelta el 25-nov:** el estante es el tramo, el cuerpo es cada módulo y el entrepaño es cada repisa del cuerpo. Los entrepaños 6 a 8 de la matriz pasan al cuerpo 2 (ver 4.3). Queda una verificación en sitio que no bloquea.

**8.3 Un fondo o tres.** El cronograma (act. 5.6) dice «CCD de los tres fondos (Alcaldía, Tesorería, Judicial)», y el equipo decidió un solo fondo con tres subsecciones. Hay que confirmar con la coordinación que el entregable 5.6 será un CCD de un fondo. Una nota para la decisión: el Juzgado pertenece a la Rama Judicial, y el principio de procedencia (Acuerdo 001 de 2024, art. 4.3.1.2) normalmente lo separaría. La decisión es del equipo; conviene que quede en el acta con su razón.

**8.4 Codificación del CCD.** El Acuerdo 001 de 2024 (art. 4.3.1.4) pide una codificación que represente la jerarquía, y el equipo decidió no codificar. El sistema puede funcionar sin códigos y dejar el campo opcional por si la supervisión los pide. Conviene dejarlo en el acta.

**8.5 Notas (P24).** No se aprobó separar la nota del archivero, y las condiciones físicas van en «Observaciones». ¿Dónde queda quién describió cada unidad? Propuesta: un campo «Descrito por» que el sistema llena solo con el usuario y la fecha.

**8.6 Usuarios.** Con varias personas describiendo, una sola cuenta de administrador hace que la bitácora no muestre quién hizo cada cambio. Propuesta mínima: un administrador y cuentas de «Descriptor» para cada miembro del equipo, más la consulta pública anónima. Decide Daniel.

**8.7 Subsección de las unidades. Resuelta el 25-nov:** cada unidad va a la subsección de la matriz de la que viene. Alcaldía va a Misceláneo, Juzgado a Judicial y Tesorería a Tesorería (ver 4.1).

**8.8 Fechas de los insumos.** ¿Cuándo entrega Yeison las secciones provisionales? ¿Cuándo llegan las matrices de Juzgado y Tesorería en su versión vigente?

## 9. Orden de trabajo hacia el 13 de diciembre

**Bloque A, 25 al 29 de noviembre (entregable 5.8):**
1. Informar al equipo las decisiones 8.1, 8.2 y 8.7, y hacer la verificación de 15 minutos en el depósito.
2. Estructura nueva (4.1): reasignar las unidades a Misceláneo, CCD sin códigos y marca de provisional.
3. Código de referencia con subsección y consecutivo; signatura ES-CU-EN; plano de la sala con cuerpos.
4. Reglas de datos de 4.4 y 4.5: fechas, folios R/V, personas, rutas de lugares y temas por línea.
5. Marca de datos sensibles (4.6).
6. Importar Juzgado y Tesorería con la plantilla única.

**Bloque B, 30 de noviembre al 6 de diciembre (entregables 5.6, 5.1, 3.2 y 5.7):**
7. Buscador nuevo (B-01 a B-08).
8. Ficha nueva (F-01 a F-08), con impresión y exportación EAD.
9. CCD, FUID, BANTER y TCA con la estructura nueva; listas editables.
10. Rótulos de caja (RF-20).

**Bloque C, 7 al 13 de diciembre (congelamiento y entrega):**
11. Pruebas, segunda prueba de restauración, manual y paquete.
12. Evidencias PRO-SEG-01; licencia y acta de entrega.
