# Cambios de Cántaro

Fechas en AAAA-MM-DD. Las decisiones del equipo de archivo se citan con su pregunta (P01 a P33) o con la decisión de la sección 8 de los requisitos v2.

## 2.1.1 · 2026-12-16 · Cántaro

- Actualización del nombre en la aplicación, los documentos y el instalador. Se conservan los nombres personalizados y los datos de las instalaciones anteriores.

## 2.1.0 · 2026-12-15 · Consulta y conservación

- La entidad del acervo es la Alcaldía de El Carmen de Viboral. La presentación y sus documentos se gestionan en la aplicación.
- Ficha con procedencia de datos comunes, vista rápida de caja, Recorrido digital y BANTER de consulta.
- Equivalencias de temas y entidades aprobadas por el archivista. Los índices conservan las transcripciones.
- Instrumentos con originales por versión y fecha de copia. Seguimiento ambiental interno con historial y exportación.
- Vista previa del Excel, selección de filas nuevas, protección de ubicaciones y respaldo previo verificado. El reemplazo completo se confirma aparte.

## 2.0.4 · 2026-12-13 · del Excel al sistema

- **Corrección de privacidad (4.6), presente desde la 2.0.0.** Al marcar en bloque las unidades de las series clasificadas, la TCA no recalculaba el texto de la consulta libre.
  - Esas unidades seguían apareciendo al buscar sin sesión el nombre de una persona, y el catálogo HTML público llevaba ese texto.
  - Ahora la TCA lo recalcula y la migración 0010 repara el texto ya guardado. Solo cambia ese índice derivado, no ningún dato descriptivo.
  - `verificar_sistema` lo comprueba en la fila nueva «Versión pública fuera de la búsqueda libre».
- **La TCA también rige lo que se registra o se cambia de serie a mano.** Una unidad nueva en una serie clasificada queda en versión pública, y una unidad que pasa a una serie pública sale de ella. Un mensaje lo avisa en los dos casos, y se respetan las marcas y excepciones del archivista.
- **Registrar documentos como en la matriz, sin llenar columnas a mano:**
  - *Agregar documento a esta caja* (página de la caja) trae la caja y la serie y el legajo del último documento.
  - *Guardar y registrar otro* y *Registrar otro como este* traen la serie, la caja, el legajo y los datos generales del anterior.
  - Bajo una serie o subserie, el nivel propuesto es la unidad documental simple, y el botón dice *Agregar documento a esta serie*.
  - La *Unidad superior* muestra su subsección: «Serie · SUMARIOS (MIS)».
- **Mover varios documentos de caja o de legajo** desde la página de la caja: se marcan y se elige la caja de destino. Cada uno recibe su código nuevo y conserva el anterior en la ficha y en la bitácora (P12). La página de la caja ordena los documentos por legajo y consecutivo.
- **Una caja de otra subsección no se acepta:** el código lleva la subsección (decisiones 8.1 y 8.7), así que se evitan códigos repetidos.
- **Renumerar una caja** actualiza el código de sus documentos. Cada documento conserva su legajo y su consecutivo, y el código anterior queda guardado (P12). La subsección de una caja con documentos no se cambia. `verificar_sistema` tiene la fila nueva «Códigos al día con su caja».
- **Importar sin perder lo hecho en el sistema:**
  - Reemplazar una subsección se detiene, sin cambiar nada, si en ella hay trabajo hecho en el sistema: ediciones, registros nuevos, archivos digitales, consultas, marcas, ramas validadas o estados. El mensaje explica qué se perdería.
  - La casilla *Reemplazar aunque se pierda ese trabajo* (o `--forzar-reemplazo`) reemplaza de todos modos, y la bitácora guarda el resumen.
  - El mismo archivo no se agrega dos veces.
  - El corte de instalación informa el bloqueo en vez de detenerse.
- **Bitácora:** cada edición muestra sus *Valores anteriores*, que sirven para deshacer un cambio a mano.
- **Manuales:** MAN-02 6.1 (registrar, corregir y mover documentos) y preguntas frecuentes «Del Excel al sistema» en MAN-02 y MAN-03 (7.1). También se actualizaron MAN-03 6.4 (importar) y 6.9 (cajas), y MAN-04 con los comandos.

## 2.0.3 · 2026-12-13 · bienvenida

- **Bienvenida al abrir el sistema** (`/bienvenida/`). Muestra:
  - lo que contiene el acervo, con datos en vivo: unidades, fechas extremas, cajas, folios, subsecciones, series principales, instrumentos publicados y corte de datos;
  - lo que se puede hacer;
  - el estado preliminar de la descripción;
  - el ingreso del equipo del archivo y *Entrar como invitado*.
- Quien abre `/` sin cuenta y sin haber entrado como invitado ve primero la bienvenida. Los QR de los rótulos, las fichas y las búsquedas guardadas abren directo.
- Para invitados, *Terminar la visita* al pie de la barra lateral borra la visita, incluida «mi lista», y vuelve a la bienvenida. Sirve para el equipo de la sala.
- Con la consulta libre desactivada, la bienvenida solo ofrece el ingreso. Al cerrar sesión, el equipo vuelve a la bienvenida.

## 2.0.2 · 2026-12-13 · instrumentos archivísticos ordenados

- **Alta con documento:** *Nuevo instrumento* pide el documento (versión 1) en el mismo formulario. El sistema lo guarda y propone el código siguiente (INS.06 después del INS.05). Si es un .docx del equipo, el código, el nombre y la versión que se dejen vacíos salen de su encabezado, y avisa si no coinciden.
- **Una carpeta por instrumento:** los documentos quedan en `instancia/media/instrumentos/<código>/<código>_v<n>.<ext>`, junto a los del INS.03 y el INS.05. La migración 0009 pasa los existentes a su carpeta y la ficha muestra la ruta en el servidor. El código ya no cambia después de creado y solo admite letras sin tilde, números, punto y guion.
- **Versiones:** la versión nueva se numera sola y puede actualizar el BANTER o la TCA en el mismo paso. Una versión cargada por error se anula con motivo: queda en el historial y el archivo no se borra. *Hacer vigente* devuelve la vigencia a una anterior.
- **Lista con filtros** por texto, tipo y estado, y aviso de revisiones vencidas.
- **Modo desarrollador:** *Incluir en el paquete de instalación* copia los documentos a `datos/instrumentos/` y registra el instrumento en `catalogo.json`, para que la próxima instalación desde la USB lo traiga cargado.
- Mensajes de advertencia con su color.

## 2.0.1 · 2026-12-13 · inicio

- En el inicio, la vista de sala (las cajas de la estantería) pasa justo debajo del buscador, a todo el ancho.
- La fotografía se muestra solo en la pantalla de ingreso; el inicio ya no la lleva (decisión de Daniel, 2026-12-13).

## 2.0.0 · 2026-12-13 · corte del equipo, roles, manuales, instrumentos y entrega

- **Corte de avance del equipo del 2026-11-30** (viene cargado en una instalación nueva; `datos/corte.json`):
  - matriz con 2.031 unidades: 1.839 en Misceláneo, 189 en Judicial (cajas 1 a 7) y 3 en Tesorería;
  - código del equipo con tilde («TESORERÍA») y con sufijo («0122bis»: el legajo conserva «122 bis»);
  - una UBICACIÓN en un estante que no existe (`ES3-CU3-EN3`) deja la caja «sin ubicar» con la sugerencia «¿ES1-CU3-EN3?»; una UBICACIÓN «0.0» se ignora y se avisa;
  - cuando dos cajas piden el mismo lugar, gana la que lo trae de la columna UBICACIÓN del equipo.
- **BANTER del equipo (INS.03) y cuadro de clasificación:** el instructivo se lee del .docx (60 categorías serie › subserie › unidad documental con su definición) y forma un árbol de términos validados. Cada unidad va a la serie y subserie del BANTER que corresponde a su título (91,8 % del corte); lo demás queda en «Documentos sin serie asignada (revisar)» con su alerta. Las series y subseries siguen como propuesta (P06 a P08). Campo nuevo `tipo_documental`.
- **TCA del equipo (INS.05) en versión pública** (decisión de Daniel, 2026-12-13): las unidades de las seis categorías clasificadas (querellas, boletas de captura, detención y encarcelamiento, diligencias policivas y órdenes de retención) se describen sin nombres ni contenido detallado y se consultan completas en sala. El archivista puede hacer una excepción con motivo; la TCA la respeta. Exporte de la TCA con la tabla del equipo y el conteo de unidades. Campo nuevo `origen_sensible`.
- **Instrumentos archivísticos** (*Gestión → Instrumentos archivísticos*): registro de instructivos, cuadros, tablas, inventarios, planes, políticas, guías, formatos y actas, con versiones (archivo, huella, fecha y cambios), estado, próxima revisión, normas y relación con el cuadro. Nada se borra: se deroga o se archiva. Con el BANTER y la TCA, «Actualizar el sistema desde esta versión» aplica el documento nuevo. La consulta libre ve los instrumentos públicos.
- **Roles:** desarrollador (el superusuario, «modo desarrollador»), administrador (el archivista: todo menos lo técnico), descriptor y consulta libre. La configuración se divide en *Institución y acceso* (administrador) y *Apariencia técnica* (desarrollador); luces, IA, estantes y cuerpos son del desarrollador. Los usuarios se crean con su rol y el rol se cambia sin borrar la cuenta. La migración 0008 crea el grupo «Administrador».
- **Manuales por rol** (MAN-01 a MAN-04) con estructura ejecutiva, a un clic: el botón *Manual* de la barra lateral abre el manual del rol en la sección de la página actual. Reemplazan el manual único; las evidencias generan los cuatro.
- **Fotografías** de la portada y del ingreso desde `instancia/fotografias/` (se llena con `datos/fotografias/` una sola vez), con su crédito (`creditos.json` o el nombre del archivo), rotación, subida y retiro sin borrar. Los nombres de archivo del paquete van sin tildes para que el .zip se descomprima igual en cualquier Windows.
- **Instalación desde la memoria USB:** `INSTALAR.bat` copia, verifica, prepara, instala Firefox ESR 115 si solo hay Internet Explorer, registra el arranque con Windows, el respaldo diario y el firewall, crea los accesos directos y arranca. `manage.py preparar_instalacion` carga el corte y escribe el diagnóstico del equipo. `empaquetar --navegador` incluye el instalador del navegador. `scripts/reiniciar_servidor.bat` detiene y reinicia.
- Menú: «Instrumentos y exportes» pasa a «Exportes»; «Auditoría» a «Bitácora»; «Verificación en sitio» entra al menú de Gestión.

### Incluido desde la 2.0.0-rc1

- **Verificación en sitio desde el sistema:** *Estantería → Verificación en sitio* permite:
  - elegir en cada lugar la caja que se encontró;
  - marcar los cuerpos revisados;
  - ajustar el número del estante, cómo lo nombra la matriz vieja y el lado del cuerpo 1.

  Las cajas verificadas ya no se mueven al reimportar, y las no encontradas quedan «sin ubicar». La estantería vive en la base; `datos/plano_deposito.json` solo siembra una instalación vacía. La migración 0007 conserva los datos.
- **Matriz del equipo del 2026-11-23:**
  - columnas UBICACIÓN (tiene prioridad), CARPETA (campo nuevo, no pisa el legajo), CENTRO COSTOS y FONDO;
  - cada fila va a su subsección: el Juzgado, a Judicial (decisión 8.7);
  - personas y temas separados por «/» fuera de paréntesis;
  - las cajas sin UBICACIÓN se ponen junto a otra de su subsección, para verificar.

  Se cargó: 1.819 unidades en Misceláneo y 117 en Judicial.
- **La pared de la sala es el ES1** (antes ES2), como escribe el equipo. Los códigos viejos («ESTANTE 2») se leen como el mismo estante.
- Autoría y titularidad: el autor es James Mosquera Rentería, que cede al Instituto los derechos patrimoniales (borrador de cesión en `licencias/`; reemplaza los escenarios A y B). Se retiran las menciones a marcas y plataformas ajenas: el producto se llama Cántaro y el JSON completo usa el formato `sgd-acervo/1`.
- Tema claro y oscuro ordenado: colores de texto legibles en el oscuro, barra lateral más sobria, selector Auto, Claro u Oscuro por navegador, impresión siempre en claro y catálogo HTML con tema oscuro.
- Restablecer la contraseña del administrador sin consola: enlace *¿Olvidó la contraseña?* en el ingreso. Funciona solo desde el propio servidor y con un código de un solo uso que el sistema escribe en `instancia/RECUPERAR_CLAVE.txt`. Vence a los 15 minutos, se anula tras 5 intentos y queda en la bitácora.

## 2.0.0-rc1 · 2026-11-25 · cierre y entrega (Bloque C)

- Prueba formal de restauración sin tocar los datos en uso, con informe y dos rondas: durante la ejecución y al cierre (RNF-04, RF-11, 7.1).
- Paquete de instalación sin internet, con Python portable opcional, `SHA256SUMS.txt` y `scripts/verificar_paquete.py` (RNF-03).
- Evidencias PRO-SEG-01 con nombres configurables en `datos/evidencias.json`: modelo, diccionario, versión, registro de pruebas, manuales, respaldo, instrumentos, anexo del PGD, ficha para la DNDA, acta de entrega e índice con huellas (RNF-06).
- Componente tecnológico del Plan de Gestión Documental (16.1).
- Lista de componentes de terceros y borradores de licencia (luego reemplazados por la cesión de derechos al Instituto).

## 2.0.0-b1 · 2026-11-25 · buscador, ficha e instrumentos (Bloque B)

- Buscador: rápido con ámbito, avanzado con filas Y/O/NO por campo, por número; resultados paginados, facetas acumulables, buscar dentro; toda la consulta en la URL (B-01 a B-05).
- Índices de personas (P26), lugares en árbol (P27) y temas; «mi lista» con CSV e impresión (B-06 a B-08).
- Ficha nueva con impresión, EAD 2002, CSV, enlace permanente, índices como enlaces, lengua y escritura y visor de objetos digitales (F-01 a F-08).
- FUID por subsección (5.1), CCD con firmas (5.6), TCA (5.7), BANTER con términos en borrador (3.2), EAD del fondo.
- Listas controladas editables: soporte ampliable (P21) y tipo de escritura.
- Rótulos de caja media carta con QR (RF-20, 5.3); se incluye segno 1.6.6 en `vendor/`.

## 2.0.0-a1 · 2026-11-25 · estructura de datos del equipo (Bloque A)

- Un fondo con la sección Despacho del Alcalde y las subsecciones Misceláneo, Judicial y Tesorería, provisionales; series por nombre sin código (P02 a P08, decisión 8.7).
- Código de referencia con subsección y consecutivo; código anterior conservado (decisión 8.1, P12).
- Ubicación ES-CU-EN con cuerpos y mapa de LED por cuerpo (13 LED por caja, brillo máximo 20 %); verificación en sitio (decisión 8.2, P30, P31).
- Reglas de datos: fechas AAAA-MM-DD y parciales, fecha deducida, fecha final copiada, folios R/V, personas por línea, lugares como rutas; valores originales guardados (P16 a P28).
- Datos sensibles: sugerencia y marca del archivista; la consulta pública los describe sin nombres (P29).
- Cuentas de descriptor y «Descrito por» (preguntas 8.5 y 8.6); plantilla única para Juzgado y Tesorería (P33).

## 1.1.0 · 2026-11-13

- Vista de sala animada según la fotografía del depósito; plano del depósito.

## 1.0.0 · 2026-11-08

- Primera versión: descripción ISAD(G) multinivel, importación de la matriz del Fondo Alcaldía, búsqueda en lenguaje natural, estantería y luces, calidad de datos, bitácora encadenada, respaldos verificables, FUID, CCD, CSV para AtoM, catálogo HTML y JSON.
