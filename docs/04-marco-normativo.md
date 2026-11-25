# Marco normativo

Este documento relaciona las normas que guían el diseño del sistema con lo que el sistema hace. Un software por sí solo no «cumple» una norma de sistemas de gestión: la cumple la institución con sus políticas, responsables y procesos. Lo que sí hace el sistema es implementar los controles operativos y producir la evidencia que esas normas piden.

## Normas de referencia

| Norma | Qué exige, en lo pertinente | Cómo responde el sistema |
|---|---|---|
| **ISO 30301:2019** Sistemas de gestión para los documentos. Requisitos | Un sistema de gestión documental con contexto, liderazgo, planificación, apoyo, operación, evaluación y mejora, y controles para los procesos de documentos | Ver la tabla de correspondencia más abajo |
| **ISAD(G), 2.ª ed.** (Consejo Internacional de Archivos) y **NTC 4095** (ICONTEC) | Descripción multinivel en 26 elementos y 7 áreas | Modelo de datos con los 26 elementos y los 7 niveles; ficha y formulario organizados por áreas |
| **Ley 594 de 2000**, Ley General de Archivos | Art. 19: uso de tecnologías con organización archivística previa y garantías de autenticidad, integridad e inalterabilidad. Art. 26: inventario. Art. 27: acceso y consulta. Art. 28: la reserva legal cesa a los 30 años | Bitácora encadenada SHA-256, respaldos con manifiesto de huellas, FUID, consulta pública, niveles de acceso |
| **Acuerdo AGN 001 de 2024**, Acuerdo Único de la Función Archivística (29 de febrero de 2024) | Instrumentos archivísticos: Cuadro de Clasificación Documental (art. 4.3.1.4 y anexo 5), inventario documental en FUID (anexo 3), descripción con normas técnicas (art. 4.3.1.6), administración de archivos históricos (art. 3.1.6) | CCD navegable y exportable, FUID en Excel, descripción ISAD(G), gestión del archivo histórico |
| **Ley 1712 de 2014** y **Decreto 103 de 2015** (compilado en el Decreto 1081 de 2015) | Información clasificada (art. 18) y reservada (art. 19); índice de información clasificada y reservada | Campo nivel de acceso con fundamento; el público no ve contenido restringido; catálogo público sin registros restringidos |
| **Decreto 1080 de 2015** | Reglamentación del sector cultura, incluido el patrimonio documental | Conservación total por defecto para el archivo histórico |
| **Decreto 1499 de 2017** (MIPG) | Política de gestión documental y de seguridad digital | Respaldo verificable, control de acceso, auditoría |
| **Ley 1581 de 2012** | Protección de datos personales | Recomendación de revisar series con datos de personas vivas al diligenciar la TCA |

Antes de presentar este cuadro como soporte formal, conviene verificar los artículos citados contra el texto vigente: el Acuerdo 001 de 2024 reorganizó en un solo cuerpo normas del AGN que antes estaban dispersas.

## Correspondencia con ISO 30301

| Capítulo de la norma | Responsabilidad institucional (ICPA) | Apoyo del sistema |
|---|---|---|
| 4. Contexto de la organización | Identificar requisitos legales, partes interesadas y alcance del sistema de gestión | *Análisis del acervo* (alcance, contenido, valor, calidad); este marco normativo |
| 5. Liderazgo y política | Aprobar la política de gestión documental y asignar responsables | El perfil administrador concentra las responsabilidades técnicas y queda trazado en la auditoría |
| 6. Planificación | Valorar riesgos y fijar objetivos | Riesgos técnicos identificados en *Instalación y operación* (disco único, sistema operativo sin soporte, datos personales) |
| 7. Apoyo e información documentada | Competencias, comunicación, control de documentos | Documentación integrada, manual, diccionario de datos generado del modelo, registro de pruebas |
| 8. Operación: controles de los procesos de documentos | Ejecutar y supervisar los procesos | Captura e ingreso (importador y formularios), registro (código de referencia único), clasificación (CCD propuesto y validable), control de acceso (niveles y perfil único), almacenamiento (ubicación física, respaldo verificable), uso y trazabilidad (consultas y préstamos), migración y conversión (exportes en formatos abiertos), disposición (campo disposición final; conservación total en el histórico) |
| 9. Evaluación del desempeño | Auditorías internas y revisión por la dirección | Bitácora verificable, panel de calidad de datos, indicadores en vivo, comando `verificar_sistema` |
| 10. Mejora | Acciones correctivas | Observaciones de calidad con corrección y cierre trazados |

## Instrumentos del cronograma y dónde están

| Actividad del proyecto | Producto | En el sistema |
|---|---|---|
| 5 | Base de datos descriptiva ISAD(G) y NTC 4095 | Modelo y fichas |
| 5.2 | Evaluación de la base de datos existente | *Análisis del acervo* e informe de importación |
| 5.6 | CCD de los fondos, físico y digital | *Cuadro de clasificación*; exporte CCD en Excel |
| 5.7 | TCA y protocolo de acceso | Nivel de acceso y fundamento por descripción |
| 5.8 | Sistema de gestión para los fondos | Descripción multinivel y estantería |
| 5.1 | FUID físico y digital | Exporte FUID |
| 3.2 | BANTER | Tabla de términos (panel técnico) y reglas de clasificación |
| 7 | Sistema de gestión documental de acceso libre, equivalente a ICA-AtoM | Consulta pública en sala y red local, catálogo HTML sin servidor, exporte CSV compatible con AtoM |
| 7.1 | Respaldo en disco duro externo | *Respaldos* con destino configurable y verificación |
| 16.1 | Base de datos respaldada y plan de gestión documental | Respaldo verificable y esta documentación |

## Lo que el sistema no reemplaza

- La valoración archivística y la aprobación del CCD y de la TCA por el comité competente.
- La política de gestión documental, la designación de responsables y la revisión por la dirección.
- La revisión de los documentos físicos para resolver las observaciones de calidad.
