# Componente tecnológico del Plan de Gestión Documental

Anexo para el Plan de Gestión Documental (PGD) del Instituto de Cultura de El Carmen de Viboral, entregable 16.1 del Proyecto Archivo 2026.

El PGD es un instrumento institucional (Decreto 1080 de 2015, art. 2.8.2.5.10). Lo formula y aprueba el ICPA, con su equipo de archivo y la instancia competente. Este anexo describe solo lo que el SGD Acervo aporta a cada proceso: cómo se hace en el sistema, qué evidencia deja y quién responde. Las cifras actualizadas salen en la versión que genera el sistema (`python manage.py generar_evidencias`, tipo ANX).

## 1. Alcance

- **Acervo:** archivo histórico de El Carmen de Viboral (AHCV): un fondo, Alcaldía, con la sección Despacho del Alcalde y las subsecciones Misceláneo, Judicial y Tesorería, provisionales hasta la historia institucional (P02, P03, P06).
- **Sistema:** SGD Acervo, que corre en la red local del Centro de Historia, sin servicios en la nube (requisitos v2, regla 1).
- **Fuera de alcance:** la valoración y la aprobación de los instrumentos (CCD, TCA), la política de gestión documental y la revisión por la dirección. Son del ICPA.

## 2. Procesos de la gestión documental y su apoyo en el sistema

| Proceso (Decreto 1080 de 2015) | Cómo lo apoya el sistema | Evidencia que deja |
|---|---|---|
| Planeación | Diccionario de datos, modelo y estructura del cuadro en archivos editables (`datos/estructura.json`, `datos/reglas_clasificacion.json`) | Modelo y diccionario de datos (evidencias MOD y DIC) |
| Producción y recepción | Plantilla única de carga (P33) e importación con informe de calidad | Lote de importación con la huella del archivo y bitácora |
| Gestión y trámite | Registro de consultas en sala y préstamos; estado de cada unidad (disponible, en consulta, en intervención) | Bitácora de consultas y devoluciones |
| Organización: clasificación | Cuadro de clasificación por nombres, sin códigos (P06 a P08), con series propuestas que el archivista valida | CCD en Excel (5.6) |
| Organización: ordenación y descripción | Descripción ISAD(G) multinivel; código de referencia único (decisión 8.1); signatura ES-CU-EN (decisión 8.2) | FUID (5.1), EAD 2002, catálogo público |
| Transferencias | No aplica al archivo histórico; los ingresos nuevos se cargan con la plantilla única | Lote de importación |
| Disposición de documentos | Disposición final por unidad; conservación total por defecto en el histórico | Campo disposición final en la ficha |
| Preservación a largo plazo | Respaldo verificable, prueba de restauración, formatos abiertos, huellas SHA-256 | Respaldos con manifiesto e informes de prueba de restauración (7.1) |
| Valoración | Banco terminológico (BANTER, 3.2) y datos para la valoración; la decisión es del comité | BANTER en Excel |

## 3. Acceso y consulta

- **Todo es público salvo los casos con datos sensibles (P29).** El archivista marca cada caso con su motivo; el sistema sugiere candidatos por palabras clave y nunca marca solo.
- Una unidad marcada se describe al público sin nombres de personas ni contenido detallado, y no se encuentra por esos datos. La consulta completa es en sala.
- La Tabla de Control de Acceso (TCA, 5.7) se genera por serie, con la lista de unidades marcadas.
- **Perfiles (pregunta 8.6):** un administrador, una cuenta de descriptor por persona del equipo y la consulta pública de solo lectura. Las cuentas no se borran: se desactivan.

## 4. Preservación y continuidad

| Control | Frecuencia | Cómo |
|---|---|---|
| Respaldo de la base y de los archivos digitales | Diario, a las 6:00 p. m. | Tarea programada (`scripts/inicio_automatico_windows.bat`) o *Respaldos → Crear respaldo ahora* |
| Destino del respaldo | Permanente | Disco duro externo configurado en *Respaldos*. En el servidor actual C: y D: comparten un solo disco, así que un respaldo en D: no protege |
| Verificación del respaldo | En cada respaldo | Huella SHA-256 de cada pieza e `integrity_check` de SQLite |
| Prueba de restauración | Dos veces durante el proyecto (en ejecución y al cierre, RNF-04) y, en adelante, cada seis meses | *Respaldos → Probar la restauración* o `python manage.py prueba_restauracion`: restaura en una carpeta aparte sin tocar los datos y deja un informe |
| Copia fuera de línea | Anual | Un respaldo grabado en M-DISC con la unidad del servidor |
| Integridad del sistema | Mensual | `python manage.py verificar_sistema` (integridad de la base, cadena de auditoría, mapa de LED y códigos únicos) |
| Formatos abiertos | Permanente | Excel, CSV, JSON `cividata-acervo/1`, EAD 2002 y HTML; nada queda atado al software |

## 5. Autenticidad, integridad y trazabilidad

- **Bitácora encadenada:** cada cambio de datos deja un evento con la huella SHA-256 del anterior. Una alteración directa en la base se detecta al verificar la cadena (Ley 594 de 2000, art. 19).
- **Nada se corrige en silencio:** todo dato normalizado guarda su valor original y su procedencia (archivo, hoja y fila). Lo que no encaja en una regla va a *Calidad de datos*.
- **Quién hizo cada cambio:** cada ficha registra quién la describió y quién la editó por última vez (pregunta 8.5).

## 6. Infraestructura y riesgos

| Riesgo | Medida |
|---|---|
| Falla del disco del servidor | Respaldo diario en disco externo, copia anual en M-DISC, verificación del arreglo RAID |
| Sistema operativo sin soporte (Windows Server 2012 R2) | Servidor sin conexión a internet; migración a un equipo con soporte o a una Raspberry Pi cuando sea posible: el mismo paquete corre en ambos |
| Corte de energía | UPS, SQLite en modo WAL y arranque automático |
| Pérdida de la contraseña del administrador | *¿Olvidó la contraseña?* en el navegador del propio servidor, con un código de un solo uso escrito en su disco, o `python manage.py changepassword` en la consola; queda en la bitácora |
| Dependencia del proveedor | Código, documentación y datos en formatos abiertos; paquete de instalación con todas las dependencias |

## 7. Responsables

| Rol | Responsabilidad en el sistema |
|---|---|
| Coordinación del archivo (ICPA) | Aprobar los instrumentos, la política y la estructura del cuadro; designar el administrador |
| Administrador del sistema | Respaldos, pruebas de restauración, cuentas, importaciones, exportes y configuración |
| Descriptores (equipo de archivo) | Descripción, calidad de datos, marca de datos sensibles, validación de series, consultas en sala |
| Titular del protocolo PRO-SEG-01 | Recibe y custodia las evidencias del proyecto |

## 8. Indicadores sugeridos

- Unidades descritas, cajas ubicadas y porcentaje con observaciones de calidad resueltas (*Análisis del acervo*).
- Días desde el último respaldo verificado y desde la última prueba de restauración (*Respaldos*).
- Integridad de la cadena de auditoría (*Auditoría → Verificar la cadena*).
