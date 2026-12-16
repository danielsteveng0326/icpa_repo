# Registro de pruebas

## Cántaro · 2.1.1

Las pruebas revisan el nombre en la bienvenida, la plantilla y el manifiesto del ZIP. Al actualizar se verifican el catálogo y las cuentas contra el respaldo previo.

## Consulta y conservación · 2.1.0

El 15 de diciembre de 2026 pasaron las **258 pruebas** de `python manage.py test acervo` en 309 segundos con Python 3.12. Se repitieron 41 pruebas de consulta, ficha, buscador y recorrido digital al terminar los ajustes de impresión y exportación. El lector de Excel advierte de fechas fuera de rango en F84 y G84 de una matriz de origen.

La migración conservó las 2.031 unidades documentales, 34 cajas, 7.716 puntos de acceso, 94 términos y 2 versiones de instrumentos. Las siete comprobaciones de restauración pasaron antes y después de la actualización, incluida una muestra de 20 unidades. La caja 3 JUD sigue sin ubicación confirmada.

Las doce pruebas de `acervo.tests.test_consulta_210` cubren fichas y cajas sensibles, BANTER de consulta, equivalencias, originales y publicación, seguimiento ambiental con historial y Excel, revisión de fechas, confirmación de filas y reanudación de cargas parciales, cambios concurrentes, fallos de respaldo o de acceso y sustitución explícita. La verificación de la actualización compara las unidades, códigos, cajas, marcas de acceso y términos con el respaldo previo.

## Registro anterior

Versión 2.0.4, 13 de diciembre de 2026: del Excel al sistema (registrar documentos desde la caja o seguidos, moverlos de caja con su código nuevo, renumerar cajas, importar sin perder lo hecho en el sistema) y corrección de privacidad: lo que marca la TCA ya no se encuentra por el nombre en la consulta libre. Versión 2.0.3 (13 de diciembre): bienvenida al abrir el sistema, con el ingreso del equipo y la entrada como invitado. Versión 2.0.2 (13 de diciembre): instrumentos archivísticos con su documento desde el alta, una carpeta por instrumento, versiones anulables y paquete de instalación en modo desarrollador. Versión 2.0.1 (13 de diciembre): en el inicio, la vista de sala pasa justo debajo del buscador y la fotografía queda solo en la pantalla de ingreso. Versión 2.0.0 (13 de diciembre): corte de avance del equipo del 2026-11-30 (BANTER INS.03 y TCA INS.05), roles con su manual, instrumentos archivísticos, fotografías e instalación desde la memoria USB. Versiones anteriores: 2.0.0-rc1 (25 de noviembre, cierre y entrega, Bloque C), 2.0.0-b1 (25 de noviembre, buscador, ficha, instrumentos y rótulos, Bloque B), 2.0.0-a1 (25 de noviembre, estructura de datos del equipo, Bloque A), 1.1.0 (13 de noviembre, vista de sala animada) y 1.0.0 (8 de noviembre). Evidencia para el protocolo de seguimiento: registro de pruebas, apertura y restauración, integridad referencial, permisos y cero credenciales expuestas.

## Pruebas automáticas

Se ejecutan con `python manage.py test acervo`. Resultado: **246 de 246 aprobadas** en Python 3.12 (SQLite 3.49), en unos 3 minutos (las más largas importan la matriz real del equipo y preparan una instalación completa con el corte). La salida completa queda como evidencia con `generar_evidencias --con-pruebas`. El sistema sigue siendo compatible con Python 3.11 a 3.13. Python 3.10 no sirve: el Markdown incluido en `vendor/` exige 3.11.

| Grupo | Qué verifica | Pruebas |
|---|---|---|
| Normalización | Tildes, eñe, palabras vacías y plurales en la búsqueda | 2 |
| Fechas (v1) | Fecha de Excel, formato mes/día, rangos, fechas imposibles sin corrección silenciosa, fuera de rango, «sin fecha», solo año | 7 |
| Fechas v2 (P16 a P18) | AAAA-MM-DD y fechas parciales (AAAA, AAAA-MM), «s. f.», fecha deducida entre corchetes, validación del formato | 7 |
| Folios (P20) | Sin letra se entiende recto; la «B» de la matriz pasa a vuelto; un solo folio; casos raros a calidad | 4 |
| Personas (P26) | Una por línea «Nombre (Rol)»; formas de la matriz con coma, punto y coma y paréntesis; no se invierten nombres ni se estandarizan roles; líneas con varias personas a revisión | 5 |
| Lugares y temas (P27, P28) | Rutas con «/»; las celdas antiguas en varias líneas se proponen como ruta; una ruta por línea; tema y tipo documental juntos | 4 |
| Índices | Personas, lugares y temas se reconstruyen al guardar; la búsqueda encuentra cualquier tramo de la ruta; fechas y folios en la ficha | 2 |
| Limpieza | Productores canónicos, cálculo de folios y alerta de volumen | 2 |
| Intención | Pregunta en lenguaje natural, rangos, décadas, conteo y fondo | 3 |
| Importación | Matriz mínima con la jerarquía Fondo › Despacho del Alcalde › Misceláneo › serie › subserie del BANTER, sin código; reimportación sin duplicar. **Corte real del equipo (2026-11-30):**<br>• 2.031 unidades: 1.839 en Misceláneo, 189 en Judicial y 3 en Tesorería, con **2.031 códigos distintos**;<br>• el Juzgado en Judicial (cajas 1 a 7) y la Tesorería con el código «TESORERÍA»;<br>• «0122bis»: código con el número y legajo «122 bis»;<br>• la caja 3 del Juzgado en un estante que no existe (`ES3-CU3-EN3`) queda sin ubicar, con la sugerencia «¿ES1-CU3-EN3?» en sus 35 filas; la UBICACIÓN «0.0» se avisa;<br>• la caja 1 de Tesorería gana ES1-CU2-EN3 a la caja 29 de Misceláneo y el choque queda en el informe;<br>• cajas 22, 25 y 27 sin descripción; 34 cajas;<br>• datos repetidos registrados una vez (P23);<br>• reimportación sin cambiar códigos | 3 |
| Código de referencia (8.1, P12) | Formato con subsección y consecutivo; consecutivo por folio inicial y fila; «Doc.01» del Juzgado; continuidad sin reemplazar; cambio de legajo o de caja recodifica, conserva el código anterior y el identificador interno; unidad nueva recibe código | 7 |
| Plano de la sala (8.2) | Entrepaños de la matriz seguidos pasan al cuerpo siguiente; una sola tira (el cuerpo 2 empieza en el LED 270); excepción del recorrido digital; choques al siguiente lugar libre; retiro de estantes vacíos fuera del plano; idempotente | 4 |
| Luces y vista de sala | Índices por caja, zigzag, sin superposición, **13 LED por caja, 54 por entrepaño y 270 por cuerpo**, excepción manual por caja, **brillo limitado al 20 %**, órdenes con parpadeo, animación en pantalla, orden de relevancia, controlador serie por bucle de prueba | 8 |
| Datos sensibles (4.6) | El sistema solo sugiere (no marca); «violación de conminación» no se sugiere; sin sesión no se ven nombres ni contenido y buscar el nombre no revela la unidad; el catálogo HTML sale sin nombres; marcar exige motivo y queda en la bitácora | 5 |
| Usuarios (8.5, 8.6) | El administrador crea un descriptor; el descriptor edita, queda como «última edición» y en la bitácora con su usuario; no importa, no exporta, no configura, no elimina; una cuenta desactivada o sin perfil no entra | 3 |
| Plantilla única (P33) | La plantilla generada se lee; una carga de Judicial va a su subsección con código JUD, «Doc.01» como consecutivo, fecha deducida, folios R/V, ubicación ES1-CU3-EN1 y datos sensibles; la caja 1 de Judicial y la de Misceláneo son distintas; recargar Judicial no toca Misceláneo | 2 |
| Migración (regla de CLAUDE.md) | La migración 0003 pasa cada estante de la v1.1 a su cuerpo 1 sin mover cajas ni LED, y guarda el código anterior; la 0005 agrega columnas y llena las de búsqueda de los datos existentes (la prueba deja la base en la última migración) | 1 |
| Auditoría | La cadena SHA-256 detecta una alteración directa en la base | 1 |
| Respaldo | Crear, verificar, borrar datos y **restaurar**; un respaldo alterado se rechaza. La copia previa a la restauración ya no se escribe en la instancia real durante las pruebas | 2 |
| Exportes | FUID con código nuevo, signatura y fechas AAAA-MM-DD; CCD por nombres con sección y subsección, sin códigos; CSV con columnas de AtoM; JSON con cuerpos y puntos de acceso; catálogo público sin registros reservados | 3 |
| Buscador (B-01 a B-05) | Sin tildes ni mayúsculas; filas Y/O/NO por campo; años, ámbito y orden por título y fecha; «1 a 50 de 61» y salto a una página fuera de rango; facetas que se suman (década, tema, lugar por tramo) y buscar dentro; por número: código parcial, signatura, caja y legajo, y el código exacto abre la ficha; el público no encuentra unidades sensibles por personas ni por «Todo» y no ve la faceta de personas; etiquetas con su «×» en la página; árbol del cuadro enlazado a sus documentos | 11 |
| Índices y mi lista (B-06, B-08) | Una entrada por persona aunque tenga dos roles; árbol de lugares; temas por letra; agregar, ver por caja, CSV, quitar y vaciar; el público no agrega descripciones restringidas; compatibilidad de la búsqueda simple | 3 |
| Ficha (F-01 a F-08) | Ruta enlazada desde AHCV; las seis acciones; enlace permanente con la dirección de la red; áreas ISAD(G) (Acceso y uso), línea de soporte y volumen, índices como enlaces, lengua y escritura; ficha sensible sin nombres para el público; miniatura, visor de imagen y de PDF (marco de la misma página permitido); EAD de la ficha y del fondo bien formados (`unitid`, `unitdate normal`, `physloc`, componentes anidados); EAD y CSV públicos sin nombres; lo restringido no se exporta al público | 7 |
| Instrumentos y listas (5.1, 5.6, 5.7, 3.2; RF-05) | CCD con encabezado, estructura provisional y firmas; FUID por subsección; TCA por serie con la hoja de unidades en versión pública; BANTER en borrador, sin repetir, que no se valida sin definición y queda en la bitácora; tipo documental desde el título; exportes desde la página; soporte ampliable (P21), desactivar sin borrar y el valor guardado se conserva; tipo de escritura | 8 |
| Rótulos (RF-20) | QR idéntico al que genera segno para el enlace de la caja con la dirección fijada; código de caja, signatura, número y series; dos rótulos por hoja; aviso si la dirección no está fijada; fechas, legajos y unidades de la caja; el público no imprime rótulos; rango «1-3, 7» y legajos compactados | 4 |
| Prueba de restauración (RNF-04, 7.1) | Restaura en una carpeta aparte con las siete comprobaciones en OK; la base viva queda igual y la conexión temporal desaparece; informe HTML y JSON en la carpeta de evidencias; evento con la ronda; un respaldo alterado falla; desde *Respaldos* exige sesión de administrador y deja el usuario en la bitácora | 3 |
| Paquete de instalación (RNF-03) | No lleva `instancia/`, `.git`, `CLAUDE.md`, `propuestas/`, registros ni `__pycache__`; sí el sistema, `vendor/` y el Python portable con el `._pth` ajustado; `verificar_paquete.py` aprueba el paquete y detecta un archivo faltante y uno alterado; el árbol real del proyecto no incluye la instancia | 3 |
| Licencias | `TERCEROS.md` lista todos los paquetes de `vendor/` con versión y licencia, y las fuentes; el borrador de cesión nombra al autor y al Instituto; el texto de la AGPL-3.0 está completo | 2 |
| Evidencias PRO-SEG-01 (RNF-06) | Nombres según `datos/evidencias.json` (actividad, tipo, iniciales y versión); generación completa con los once tipos; ronda 1 incluida y ronda 2 ausente si no se ha hecho; índice con la huella correcta de cada archivo; ningún HTML carga recursos de la red; acta con quien entrega, quien recibe y «falta la ronda 2»; modelo con el diagrama SVG; evento en la bitácora | 2 |
| Restablecer la contraseña del desarrollador o de un administrador | Enlace discreto en el ingreso; desde otro equipo la página responde 403 y no emite ni acepta códigos; el código va al archivo del servidor y no a la página, y en la base solo queda su huella; admite minúsculas y espacios; restablece, anula el código, levanta el bloqueo del ingreso y deja el evento sin la contraseña; una clave débil o que no coincide no gasta el código; cinco intentos fallidos lo anulan; vence a los 15 minutos; solo cuentas de administrador | 8 |
| Revisión del Bloque C | La migración 0006 da a las descripciones previas su fecha AAAA-MM-DD, el texto de la consulta pública y los índices; editar una descripción previa no pierde la fecha; buscar solo por subsección o por legajo funciona; «volver» solo lleva a rutas del sistema; la bitácora de datos sensibles guarda la marca anterior al editar; el CSV de AtoM no lleva la nota del archivero de una unidad sensible; sin subsección no se repite el consecutivo; una caja sin lugar en el plano no choca con la que toma su sitio | 8 |
| Tema claro y oscuro | Selector Auto, Claro y Oscuro con el tema de Configuración como punto de partida; el mismo bloque de tema en todas las páginas, sin comentarios de plantilla visibles; colores derivados más claros para el texto y más oscuros para la barra lateral; el bloque oscuro del CSS define los colores de texto y ningún texto usa el color institucional directo; la impresión sale en claro; catálogo HTML con tema oscuro y fecha AAAA-MM-DD | 5 |
| Autoría y nombres | El producto se llama Cántaro; ficha DNDA y acta con James Mosquera Rentería como autor y el Instituto como titular por cesión; ningún archivo que se entrega menciona marcas ajenas | 3 |
| Recorrido digital (4.3) | Plano inicial ES1 con el «Estante 2» como alias; intercambiar y confirmar cajas (verificadas, con quién y cuándo, y evento en la bitácora); una caja no puede estar en dos lugares; la no encontrada queda sin ubicar, el plano no la devuelve y se ubica después; número, nombre y lado del cuerpo 1 del estante desde el sistema (el dibujo se invierte, la signatura y la tira LED no); el plano inicial no se vuelve a leer; la página exige sesión, guarda lo encontrado y no menciona archivos de datos; mover una caja a mano la deja verificada; la migración 0007 conserva estantes y cajas | 8 |
| Matriz del equipo (2026-11-23) | La fila de instrucciones no se importa; cada fila va a su subsección (Juzgado → Judicial) con sus propias cajas y códigos; UBICACIÓN del equipo y texto viejo caen en el mismo estante; la caja sin UBICACIÓN queda junto a otra de su subsección, con alerta; CARPETA no pisa el legajo; personas y temas separados por «/» fuera de paréntesis, con el rol suelto unido a la persona y el original guardado; reimportar no mueve una caja verificada | 7 |
| Corte del equipo: BANTER y TCA (2026-11-30) | El lector de .docx toma las 60 filas del INS.03 y del INS.05 por sus encabezados (código y versión del encabezado de página) y rechaza un documento sin tabla; el árbol del BANTER queda con 82 términos validados (60 hojas), su fuente y su instructivo, sin chocar nombres repetidos en otra serie; el cuadro usa serie y subserie del equipo, sin repetir «SUMARIOS › SUMARIOS», en el orden del «No»; conteo por término y exporte con las columnas del instructivo; «Proponer desde los datos» no duplica el árbol; **cobertura de la clasificación del 90 % o más** con los 2.031 títulos reales; las querellas quedan en versión pública con el fundamento (Ley 1712, art. 18) y la consulta libre no ve el contenido; la excepción del archivista exige motivo y la TCA la respeta; la marca del archivista no la toca la TCA; una versión 2 de la TCA cargada como instrumento quita la versión pública de las querellas; exporte de la TCA con la tabla del equipo y el conteo de unidades; una categoría nueva del BANTER reclasifica lo que seguía sin serie (lo validado no se mueve, queda en la bitácora); código con tilde y con «bis» | 15 |
| Roles (2026-12-13) | Matriz de permisos por página para consulta libre, descriptor, administrador y desarrollador; el administrador no ve la parte técnica en el menú y su pie dice «Administrador»; el administrador registra cajas pero no edita cuerpos; el grupo «Administrador» existe tras la migración 0008; el administrador crea cuentas con rol pero no desarrolladores, no ve ni toca la cuenta del desarrollador, no se desactiva ni se cambia el rol a sí mismo; el rol cambia sin borrar la cuenta; la recuperación de la contraseña sirve para el desarrollador y los administradores | 11 |
| Instrumentos archivísticos | Alta con su documento en un solo paso, guardado en `instrumentos/INS.06/INS.06_v1.pdf` con su huella y la ruta en la ficha; el documento es obligatorio, el código se sugiere (INS.06 después del INS.05) y no admite espacios; un .docx del equipo completa código, nombre y versión desde su encabezado y avisa si no coincide; el código no cambia al editar; versión nueva numerada sola, la anterior sale de vigente; anular exige motivo, no borra el archivo y devuelve la vigencia a la anterior; una anulada no vuelve a vigente ni se descarga sin sesión; la consulta libre ve solo lo público y vigente; filtros de la lista; archivar no borra; el descriptor consulta pero no edita; relación con el cuadro; un módulo por instrumento vigente; el catálogo se siembra una vez en carpetas por instrumento y «Actualizar el sistema» pide el BANTER antes que la TCA; una versión 2 de la TCA actualiza el sistema al cargarla; paquete de instalación solo en modo desarrollador (incluir al crear o después, no toca los demás instrumentos, quitar borra sus documentos de `datos/instrumentos`); la migración 0009 pasa los documentos a su carpeta | 15 |
| Manuales por rol | Estructura ejecutiva en los cuatro manuales (ficha, objetivo, alcance, situaciones, términos, control de cambios), sin signos de admiración ni marcas ajenas; cada página del menú tiene su sección en un manual; cada rol abre su manual y los de los roles de abajo, no los de arriba; el botón *Manual* lleva a la sección de la página actual | 5 |
| Fotografías | La carpeta se llena con la semilla una sola vez (nombres sin tildes; crédito desde `creditos.json`); crédito por nombre de archivo sin el número final (no corta años); nombres que intentan salir de la carpeta se rechazan; el ingreso muestra la fotografía y el inicio no (lleva la vista de sala debajo del buscador); la vista la sirve; subir exige una imagen válida y retirar mueve a «retiradas»; bitácora | 4 |
| Instalación desde la USB | `preparar_instalacion` en una base vacía carga el corte (2.031 unidades, 2 instrumentos, 82 términos, todas las querellas en versión pública, corte del 2026-11-30 en el lote), siembra las fotografías y escribe el diagnóstico; el asistente ya no ofrece cargar el corte y crea la cuenta del desarrollador; una segunda ejecución no vuelve a importar; diagnóstico con sus secciones y observaciones (navegador y KB2999226); el paquete lleva `INSTALAR.bat` y el instalador del navegador fuera de las huellas; los .bat en ASCII con CRLF | 4 |
| Bienvenida (2.0.3) | `/` lleva a la bienvenida; la bienvenida muestra lo que contiene (cifras, subsecciones con sus unidades, fondo y sección), lo que se puede hacer, el estado del acervo, la fotografía, el ingreso (que envía al ingreso del sistema con `next=/`) y *Entrar como invitado*, con el mismo tema; entrar como invitado solo por POST, lleva al buscador y *Terminar la visita* vuelve a la bienvenida; el ingreso desde la bienvenida abre el inicio con la sesión y la bienvenida ya no pide la contraseña; el equipo va directo al buscador; la caja, la ficha, la búsqueda y los instrumentos abren sin pasar por la bienvenida; con la consulta libre desactivada solo ofrece el ingreso | 6 |
| Del Excel al sistema (2.0.4) | **Versión pública:** la TCA marca una unidad con nombres y la consulta libre ya no la encuentra por el nombre (con sesión sí), y el catálogo HTML no lo lleva; la migración 0010 repara el texto viejo; una unidad nueva en QUERELLAS queda en versión pública y pasarla a DECRETOS la saca sin cambiar su código. **Registrar:** bajo una subserie se propone la unidad simple y el botón dice *Agregar documento a esta subserie*; la unidad superior dice su subsección; *Registrar otro como este* y *Agregar documento a esta caja* traen serie, caja y legajo pero no el título ni las fechas, y una caja vacía solo trae la caja; *Guardar y registrar otro* abre el siguiente; una caja de otra subsección se rechaza; la bitácora muestra los valores anteriores de una edición. **Mover:** dos documentos pasan a la caja 5 en su orden, con código nuevo, código anterior, «última edición» y sus eventos; cambiar de legajo en la misma caja; no a una caja de otra subsección; la consulta libre no mueve ni ve el formulario. **Cajas:** renumerar actualiza los códigos conservando legajo y consecutivo, y `verificar_sistema` queda en OK; no se cambia la subsección de una caja con documentos. **Importar:** con una unidad editada, reemplazar se detiene sin borrar nada y explica qué se perdería; forzado reemplaza y la bitácora guarda el resumen; lo agregado con la plantilla cuenta como trabajo; el mismo archivo no se agrega dos veces; la pantalla de importar lo explica | 20 |
| Vistas y permisos | Páginas públicas; en el inicio la vista de sala va justo debajo del buscador, sin fotografía; respuesta «ES1-CU1-EN1, caja 1»; un módulo por cuerpo en la vista de sala; páginas de gestión, verificación, usuarios y plantilla exigen sesión; contenido reservado oculto; consulta pública desactivable; bloqueo tras intentos fallidos; luces solo con permiso; «Ver en la estantería» sin tocar el estado compartido; edición auditada que conserva el código | 9 |

## Entrega 2.0.0: instalación desde la memoria USB

En un equipo de desarrollo con Windows 11, el 2026-12-13, sin red:

| Prueba | Resultado |
|---|---|
| `empaquetar --python python-3.12.10-embed-amd64.zip --navegador "Firefox Setup 115.47.0esr.exe"` (2.0.0; el de la 2.0.1 se arma igual) | 2.142 archivos, 71,9 MB, en unos 6 s. Firefox ESR 115.47.0 (es-ES, 64 bits) verificado contra el SHA256SUMS de Mozilla; Python 3.12.10 *embeddable* verificado contra el MD5 publicado en python.org |
| Nombres de archivo del paquete | Todos en ASCII (la fotografía se renombró; su crédito está en `creditos.json`), para que el .zip se descomprima igual con el explorador de cualquier Windows |
| `INSTALAR.bat "<carpeta nueva>" /prueba` desde el paquete descomprimido | «Paquete íntegro: 2142 archivos verificados con SHA-256»; corte cargado (2 instrumentos, BANTER, TCA, 2.031 unidades, 1 fotografía); diagnóstico escrito; el sistema responde en el puerto 8010. **18 s** en total |
| `INSTALAR.bat` otra vez sobre la misma carpeta | Detecta la instalación, detiene su servidor, copia y verifica, conserva `instancia` y no vuelve a importar la matriz. **6 s** |
| Instancia de revisión (migración 0008 y `preparar_instalacion --forzar`) | Respaldo previo de la base; 2.031 unidades, 34 cajas (la 3 del Juzgado sin ubicar), 536 unidades en versión pública por la TCA; `verificar_sistema` en OK |

## Cierre y entrega (Bloque C) sobre una instancia con la matriz cargada

Instancia de prueba con la matriz del Fondo Alcaldía (1.692 descripciones, 26 cajas), en un equipo de desarrollo con Windows 11, el 2026-11-25:

| Prueba | Resultado |
|---|---|
| `prueba_restauracion --ronda 1` | Siete comprobaciones en OK, 1,2 s; los conteos de la base viva no cambiaron (solo crecen los eventos del respaldo y de la prueba) |
| `prueba_restauracion --ronda 2` | Siete comprobaciones en OK: 1.692 descripciones, 26 cajas, cadena de 18 eventos y muestra de 20 unidades iguales a la base viva |
| `empaquetar --python python-3.12.10-embed-amd64.zip` | 2.100 archivos, 14,6 MB, en unos 5 s |
| Paquete descomprimido en una carpeta nueva, sin red | `python\python.exe scripts\verificar_paquete.py`: «Paquete íntegro: 2100 archivos verificados con SHA-256»; sin `instancia/` ni archivos de git |
| Arranque desde el paquete con el Python portable (RNF-03) | Arranque y migraciones en 6,2 s; asistente completo con la carga de la matriz en 12,7 s, muy por debajo de los 10 minutos |
| `generar_evidencias --con-pruebas` | 21 archivos en 79 s (incluye las 126 pruebas): modelo, diccionario, versión, registro y salida de pruebas, manuales, ficha DNDA, CCD, FUID, BANTER, TCA, catálogo, EAD, respaldo, las dos rondas de restauración, anexo del PGD, acta e índice |
| HTML de las evidencias | Ninguna referencia a recursos externos; abren sin red e imprimen a PDF |

## Matriz del equipo del 2026-11-23 y recorrido digital

Carga del 2026-11-26, primero en una instancia nueva y después en la instancia de trabajo. Antes de migrar se hizo una copia de la base y, después, un respaldo verificado.

| Prueba | Resultado |
|---|---|
| Importar la matriz nueva en una instancia vacía | 1.936 unidades en 7,9 s: 1.819 en Misceláneo y 117 en Judicial |
| Códigos de referencia | 1.936 códigos distintos; el código de la matriz queda como código anterior |
| Ubicación | Misceláneo, cajas 1 a 20 en ES1-CU1 y 21 a 29 en ES1-CU2 (la 29 en ES1-CU2-EN3); Judicial, cajas 1, 2 y 4 en ES1-CU3-EN2 |
| Migración 0007 en la instancia de trabajo | Sin pérdida de datos. El estante pasó de ES2 a ES1 desde el servicio de la verificación, con el evento en la bitácora |
| `verificar_sistema` | Todo OK: 1.936 códigos únicos y la cadena de auditoría íntegra |
| Página de verificación en tema claro y oscuro | La cuadrícula de cada cuerpo, los selectores y los cuerpos se leen bien |

## Recorrido del Bloque B sobre una instalación limpia

Instancia nueva con la matriz del Fondo Alcaldía y `servidor.py` en el puerto 8766. Peticiones HTTP a la aplicación en marcha, sin sesión y con sesión de administrador:

| Prueba | Resultado |
|---|---|
| Búsqueda avanzada de tres filas (Todo: sumario O Temas: abigeato NO Título: decreto) desde 1940, con facetas | «1 a 50 de 373», 360 ms |
| Faceta de década: agregar y quitar la etiqueta | El total vuelve al anterior |
| Búsqueda rápida «sumario» en todo el fondo | 382 ms |
| Código de referencia exacto | Abre la ficha |
| Índice de personas (letra G) y árbol de lugares | 159 ms y 47 ms |
| Ficha: acciones y EAD | Las seis acciones; el EAD se lee como XML con el código correcto |
| Mi lista: agregar, ver y CSV | Correcto |
| Unidad marcada como sensible, vista sin sesión | No aparece el nombre y buscarlo no la encuentra |
| BANTER, listas, rótulos, instrumentos y configuración | Responden; «Proponer desde los datos» crea términos en borrador |
| TCA, BANTER, CCD y FUID de Misceláneo | Se descargan (el FUID tarda 3,7 s) |
| EAD del fondo completo | 2,9 MB con más de 1.600 componentes, 2,8 s |
| Rótulos de las cajas 1 a 4 | Dos hojas con cuatro QR; aviso de dirección sin fijar |

La importación de la matriz tardó unos 13 s el día de esta prueba, también con el código del Bloque A en el mismo equipo (5,5 s en la prueba anterior): la diferencia es de carga del equipo, no del programa. Aun así, se aceleró la normalización de texto (tabla de vocales del español), que era la función más llamada.

## Recorrido del Bloque A sobre una instalación limpia

Instancia nueva (`SGD_DATOS` en una carpeta temporal), migraciones, importación de la matriz del Fondo Alcaldía y `servidor.py` en el puerto 8765. Peticiones HTTP a la aplicación en marcha:

| Prueba | Resultado |
|---|---|
| Importar la matriz completa (1.667 unidades) | 5,5 s |
| Búsqueda pública «querellas de 1910» | «ES2-CU1-EN1, caja 1 (Misceláneo) (16 documentos)», 73 ms |
| Búsqueda «sumario» en todo el fondo (RNF-02) | 216 ms |
| Estantería | 5 módulos (cuerpos); caja 29 en ES2-CU2-EN3 |
| Cuadro de clasificación | Fondo › Despacho del Alcalde › Misceláneo, Judicial y Tesorería, con la marca «provisional» |
| Hoja de recorrido digital | Cuerpos 1 y 2 con la caja esperada en cada lugar y las cajas sin registro |
| Panel de luces | 1.350 LED en total (5 cuerpos de 270) |
| Calidad, importación, usuarios, diccionario de datos | Responden con sesión de administrador |
| FUID, CCD, CSV AtoM, catálogo HTML y plantilla de carga | Se descargan |

## Verificación de integridad del sistema

`python manage.py verificar_sistema` sobre la instalación con el fondo cargado:

```
OK  Integridad SQLite: ok
OK  Integridad referencial: 0 problemas
OK  Cadena de auditoría: 1 evento(s) verificados
OK  Cajas con LED asignado: todas
OK  LED sin superposición: ok
OK  Cajas dentro de su cuerpo: todas
OK  Brillo de la tira (máx. 20 %): 51 de 255
OK  Códigos de referencia únicos: 1667 códigos
OK  Descripciones sin padre: 0
```

## Resultado de la importación de la matriz Alcaldía (v2)

| Hallazgo | Cantidad |
|---|---|
| Personas pasadas a una por línea (P26) | 1.300 filas |
| Líneas con varias personas, para separar | 294 filas |
| Lugares leídos como ruta, para confirmar (P27) | 42 filas |
| Folios con «B» pasados a vuelto (P20) | 32 |
| Fechas imposibles o mal digitadas, sin corregir (P18) | 11 |
| Posibles datos sensibles, para que el archivista decida (4.6) | 50 unidades sugeridas; ninguna se marca sola |
| Datos repetidos registrados una vez (P23) | forma de ingreso y organización, 1.667 filas cada una |

## Credenciales

El paquete no contiene contraseñas ni claves: la clave secreta se genera en el equipo al primer arranque, el administrador crea su contraseña en el asistente y crea las cuentas de los descriptores desde *Usuarios*. El firmware del ESP32 trae datos de red de ejemplo que deben cambiarse en el propio equipo. La carpeta `instancia/` está fuera del repositorio.

## Pendiente de verificar en sitio

| Prueba | Por qué no se pudo hacer aquí |
|---|---|
| Verificación en el depósito: cajas de los cuerpos 1 a 3, la caja 2 de Misceláneo (vacía en la matriz nueva), las cajas 2 y 4 del Juzgado y si el cuerpo 1 es el de la izquierda | Requiere ir a la sala; se registra en *Estantería → Recorrido digital* |
| Instalación desde el paquete y arranque con Python portable en Windows Server 2012 R2, con el tiempo medido (RNF-03) | Requiere el servidor del Centro de Historia |
| Respaldo en el disco externo definitivo y prueba de restauración de la ronda 2 al cierre (7.1) | Requiere el disco y la fecha de cierre; `python manage.py prueba_restauracion --ronda 2` |
| Evidencias definitivas con la fecha de entrega | `python manage.py generar_evidencias --con-pruebas` en el servidor, después de la ronda 2 |
| Latencia real de búsqueda en el Xeon E5-2603 v3 | Ídem |
| Cableado y recorrido de LED con hardware real (1.350 LED) | Requiere el controlador y la tira instalados |
| llama.cpp en Windows Server 2012 R2, o Ollama en una Raspberry Pi 5 | Requiere los equipos y un modelo descargado |
| Importación de las matrices de Juzgado y Tesorería | Aún no se han entregado (pregunta 8.8); se probó con una carga sintética en la plantilla única |
| Impresión de rótulos en papel media carta y lectura del QR con un celular en la red del Centro | Requiere la impresora y la dirección fija del servidor |
| Revisión visual del buscador, la ficha y los rótulos en el navegador de la sala | La hace Daniel con `servidor.py --abrir` |
