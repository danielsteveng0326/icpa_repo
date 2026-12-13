# Arquitectura

## Principios

1. **Cero nube.** Nada sale de la red local: sin CDN, sin fuentes externas, sin telemetría. La IA y las luces se comunican solo con `localhost` o con equipos de la misma red.
2. **Una carpeta portable.** Código, dependencias y datos viven en una carpeta que se copia de un equipo a otro. No se instala nada con `pip` en el equipo de destino.
3. **Bajo consumo.** Base embebida (SQLite), servidor WSGI en Python puro, interfaz renderizada en el servidor con muy poco JavaScript. Corre igual en el servidor HP del Centro de Historia y en una Raspberry Pi.
4. **Normativa en el modelo de datos.** La estructura de datos es ISAD(G) multinivel, con ubicación física, nivel de acceso (TCA) y disposición final como campos de primera clase.
5. **La IA interpreta, la base de datos responde.** El modelo de lenguaje solo traduce la pregunta a palabras clave; las ubicaciones salen siempre de los datos.
6. **Portable.** La aplicación `acervo` es un módulo Django reutilizable: migra a PostgreSQL o se integra a otro proyecto Django sin reescribirse.

## Componentes

```
 Navegador (sala, oficina, celular en la red local)
        │  HTTP en la red local (puerto 8000)
        ▼
 ┌────────────────────────── servidor.py ──────────────────────────┐
 │ waitress (WSGI, Python puro, 4 hilos)                            │
 │ Django 5.2 LTS                                                    │
 │  ├─ acervo/views.py        consulta pública + gestión             │
 │  ├─ acervo/permisos.py     desarrollador, administrador,          │
 │  │                         descriptor y consulta libre            │
 │  ├─ acervo/vistas_instrumentos.py BANTER, instrumentos, listas    │
 │  ├─ services/busqueda.py   búsqueda normalizada y ranking         │
 │  ├─ services/intencion.py  intérprete de preguntas por reglas     │
 │  ├─ services/ia.py         cliente del modelo local (opcional) ───┼──► llama.cpp / Ollama (localhost o red local)
 │  ├─ services/led.py        navegación lumínica ───────────────────┼──► controlador LED por USB serie o HTTP local
 │  ├─ services/importador.py matrices Excel y plantilla única       │
 │  ├─ services/reglas_datos.py fechas, folios, personas, lugares    │
 │  ├─ services/codigos.py    código de referencia y consecutivo     │
 │  ├─ services/plano.py      estante › cuerpo › entrepaño (ES-CU-EN) │
 │  ├─ services/sensibles.py  sugerencia y marca de datos sensibles  │
 │  ├─ services/exportador.py FUID, CCD, TCA, AtoM, JSON, catálogo   │
 │  ├─ services/ead.py        EAD 2002 de la ficha y del fondo       │
 │  ├─ services/banter.py     BANTER del equipo (INS.03) en árbol    │
 │  ├─ services/instructivos.py lector de los .docx del equipo       │
 │  ├─ services/ccd.py        serie y subserie del BANTER por título │
 │  ├─ services/tca.py        TCA del equipo (INS.05), versión pública│
 │  ├─ services/instrumentos.py instrumentos con versiones           │
 │  ├─ services/corte.py      corte del equipo en una instalación    │
 │  ├─ services/fotografias.py fotografía de la pantalla de ingreso  │
 │  ├─ services/diagnostico.py diagnóstico del equipo                │
 │  ├─ services/rotulos.py    rótulos de caja con QR (segno)         │
 │  ├─ services/respaldo.py   respaldo, verificación, restauración ──┼──► disco duro externo
 │  │                         y prueba de restauración aparte        │
 │  ├─ services/paquete.py    paquete de instalación con SHA256SUMS  │
 │  ├─ services/evidencias.py evidencias PRO-SEG-01, acta, anexo PGD │
 │  └─ services/auditoria.py  bitácora encadenada SHA-256            │
 └──────────────┬───────────────────────────────────────────────────┘
                ▼
     instancia/acervo.sqlite3  (modo WAL)    instancia/media/  (logo, fondo, digitalizaciones)
```

## Pila tecnológica y por qué

| Pieza | Elección | Razón |
|---|---|---|
| Lenguaje | Python 3.11–3.13 | Corre en Windows Server 2012 R2 (el servidor actual) y es el Python de Raspberry Pi OS. |
| Marco web | Django 5.2 LTS (soporte hasta abril de 2028) | ORM portable SQLite → PostgreSQL, autenticación, protección CSRF, migraciones y panel técnico listos. |
| Base de datos | SQLite en modo WAL | Un solo archivo, sin servicio que administrar, lecturas concurrentes, tolerante a cortes de energía. Para miles de registros responde en milisegundos. |
| Servidor | waitress | Python puro, funciona en Windows y Linux sin compilar nada. |
| Estáticos | WhiteNoise | Sirve CSS, JS y fuentes con caché, sin Nginx ni IIS. |
| Excel | openpyxl | Lee las matrices y genera FUID y CCD. |
| LED | pyserial + protocolo de texto | El mismo controlador sirve con Windows o Linux. |
| Interfaz | Plantillas Django + CSS propio + 4 KB de JavaScript | Sin compilación, sin dependencias de red, rápida en equipos modestos. Tema claro y oscuro con variables CSS: `_tema.html` pone los colores institucionales y sus derivados (calculados en Python, porque el navegador del servidor puede no tener `color-mix()`) y aplica antes de pintar el tema elegido en el navegador. |
| Tipografía | Bitter (títulos) y Atkinson Hyperlegible (texto), incluidas en el paquete | Atkinson fue diseñada para máxima legibilidad (distingue 0 de O, útil en códigos como CO170). Licencia OFL. |

Todas las dependencias son Python puro y están en `vendor/` (unos 16 MB). Ninguna requiere compilar. Para el QR de los rótulos se incluye **segno 1.6.6** (BSD-3), que genera SVG sin conexión.

## Modelo de datos

- **UnidadDescripcion.** Una descripción ISAD(G) en cualquier nivel (fondo, sección, subsección, serie, subserie, unidad documental compuesta y simple) con los 26 elementos de la norma, puntos de acceso, nivel de acceso, marca de datos sensibles, estado, conservación, disposición final, ubicación (caja y legajo), alertas de calidad y origen de importación. La jerarquía es un árbol (`padre`), con el fondo raíz calculado para filtrar rápido. En la versión 2 guarda además:
  - `sigla` (ALCALDIA para el fondo; MIS, JUD y TES para las subsecciones) y `provisional` (sección y subsecciones, P02 y P06);
  - `codigo_anterior` y `consecutivo`, para el código de referencia de la decisión 8.1;
  - fechas en AAAA-MM-DD completas o parciales (`fecha_inicial_iso`, `fecha_final_iso`), `fecha_deducida` y `fecha_final_copiada` (P16 a P19);
  - folio inicial y final con su cara, R o V (P20);
  - `valores_originales`: el valor de cada dato antes de normalizarlo;
  - `descrito_por`, `descrito_en` y `actualizado_por` (8.5);
  - `texto_publico`, el texto de búsqueda sin nombres de las unidades con datos sensibles;
  - `tipo_documental`, la unidad documental del BANTER del equipo (p. ej. *BOLETAS DE CAPTURA*);
  - `origen_sensible`, quién puso la versión pública: el archivista, la TCA o una excepción del archivista a la TCA.
- **PuntoAcceso.** Una entrada de los índices de personas (nombre y rol tal como se escribió), lugares (ruta completa «general/ particular») y temas. Se reconstruye cada vez que cambia la unidad.
- **Deposito → Estante → Cuerpo → Caja.** La ubicación física, separada de la descripción intelectual (igual que en ICA-AtoM). El estante es el tramo; el cuerpo es cada módulo vertical y guarda la geometría (entrepaños de arriba abajo, cajas por entrepaño) y el mapa de LED (LED inicial, LED por caja, separación entre entrepaños). La caja guarda su subsección (la numeración se repite entre subsecciones), su ubicación original de la matriz y, si no sigue el patrón del cuerpo, su LED inicial manual. La signatura es ES-CU-EN, por ejemplo ES1-CU1-EN1 (P11, P30; decisión 8.2). Cada estante guarda además cómo lo nombran los códigos viejos de la matriz (`numero_matriz`, «ESTANTE 2») y dónde está su cuerpo 1; cada caja guarda si su ubicación está verificada en sitio.
- **Consulta.** Salidas a sala y préstamos.
- **ObjetoDigital.** Digitalizaciones con su huella SHA-256.
- **Termino.** Banco terminológico (series, tipologías, productores, temas, lugares). Desde la 2.0.0 forma un árbol (`padre`: serie › subserie › unidad documental) con el BANTER del equipo, guarda el acceso que le da la TCA (`acceso`) y el instrumento del que viene (`instrumento`). La clave normalizada es la ruta completa, así un mismo nombre puede estar en dos series.
- **Instrumento y VersionInstrumento.** Instrumentos archivísticos del equipo (instructivos, CCD, TCA, BANTER, FUID, planes, políticas, guías, formatos, actas) con su código, normas, responsable, estado, próxima revisión, módulo relacionado y nodos del cuadro a los que se aplican. Cada versión guarda el archivo en la carpeta de su instrumento (`instancia/media/instrumentos/<código>/<código>_v<n>.<ext>`), su huella SHA-256, la fecha, los cambios y quién la cargó. Nada se borra: los instrumentos se derogan o se archivan y una versión cargada por error se anula con su motivo. `datos/instrumentos/catalogo.json` es la semilla del paquete de instalación; en modo desarrollador se le agregan instrumentos del sistema.
- **LoteImportacion.** Cada importación, con la huella del archivo y su informe.
- **EventoAuditoria.** Bitácora encadenada, no editable ni borrable desde la aplicación.
- **Configuracion.** Identidad visual, acceso, luces, IA y respaldo.

El diccionario de datos completo se genera solo en *Documentación → Diccionario de datos*.

## Estructura, códigos y ubicación (versión 2)

- **Cuadro de clasificación (4.1):** `datos/estructura.json` define el fondo Alcaldía, la sección Despacho del Alcalde y las subsecciones Misceláneo, Judicial y Tesorería. Cada matriz va a su subsección (decisión 8.7). Las series se proponen por nombre a partir de la tipología del título (`datos/reglas_clasificacion.json`), sin código (P06 a P08), y quedan como «propuesta» hasta que el archivista las valida.
- **Código de referencia (4.2, decisión 8.1):** `CO170-AN-AHCV-ALCALDIA-MIS-C0001-0001-001`. El consecutivo se asigna una vez por caja y legajo (folio inicial y luego fila de la matriz) y no se recalcula. Si la unidad cambia de caja o de legajo, toma el siguiente consecutivo libre del destino y el código anterior queda guardado y en la bitácora (P12). Si la caja cambia de número, sus unidades conservan legajo y consecutivo y solo cambia la parte `C0000`, con el mismo rastro (`codigos.recodificar_caja`). Una unidad solo va a una caja de la subsección de su serie, porque el código lleva la subsección: la valida el formulario y el traslado de varias unidades (`caja_mover`). El identificador interno no cambia nunca.
- **Ubicación (4.3, decisión 8.2):**
  - **La base es la fuente.** La estantería vive en la base de datos y se ajusta desde el sistema (`services/verificacion.py`). `datos/plano_deposito.json` es solo el plano inicial: crea el ES1 con cinco cuerpos de 5 × 4 en una instalación vacía y no se vuelve a leer.
  - **Orden de lectura** (`services/plano.py`). Una caja verificada en sitio no se mueve. Las demás se ubican con la columna UBICACIÓN del equipo («ES1-CU1-EN1») o con el texto viejo de la matriz. El texto viejo cuenta los entrepaños seguidos: del 6 en adelante pasan al cuerpo siguiente.
  - **Bitácora.** Cada cambio queda con el antes y el después.
- **Datos (4.4 y 4.5):** `services/reglas_datos.py` reúne las reglas de fechas, folios, personas, lugares y temas. El importador guarda el valor original de todo lo que transforma.
- **Datos sensibles (4.6):** `datos/reglas_sensibles.json` sugiere casos por palabras clave. El archivista pone la marca; con ella, la consulta pública y el catálogo HTML describen la unidad sin nombres de personas ni contenido detallado, y la búsqueda pública no la encuentra por esos datos.

## Búsqueda

Cada descripción guarda su texto normalizado (minúsculas, sin tildes, sin signos) en `texto_busqueda`, una versión para el público sin nombres de las unidades con datos sensibles (`texto_publico`; se recalcula también cuando la TCA marca o desmarca en bloque, y `verificar_sistema` comprueba que esté al día) y una columna normalizada por campo para la búsqueda avanzada (`n_titulo`, `n_alcance`, `n_personas`, `n_lugares`, `n_temas`, `n_productor`, `n_notas`, `n_codigo`). Una consulta se divide en términos, se quitan las palabras vacías, se reducen los plurales y se exige que todos los términos aparezcan, con `__contains` sobre esas columnas: funciona igual en SQLite y en PostgreSQL.

`services/busqueda.py` lee toda la consulta de la URL (`Consulta.desde_get`), de modo que el botón Atrás y los enlaces compartidos funcionan:

- **Filas avanzadas** (B-02): campo, valor y operador Y/O/NO, combinadas de izquierda a derecha con objetos `Q`. Para el público, las filas de personas, alcance y notas excluyen las unidades con datos sensibles.
- **Por número** (B-03): código (completo o parcial), signatura `ES-CU-EN`, o caja y legajo.
- **Facetas** (B-05): subsección, década, tema, lugar por tramo, persona, nivel y soporte. Las de índices se aplican con subconsultas sobre `PuntoAcceso` (sin listas de miles de identificadores), y se cuentan sobre todo el resultado, no solo sobre la página.
- **Orden**: pertinencia en Python (título, temas, personas y lugares, frase completa), título o fecha. Solo se cargan completos los objetos de la página.

Con el Fondo Alcaldía completo, una búsqueda avanzada de tres filas con facetas tarda unos 360 ms en el equipo de desarrollo (medido en un recorrido HTTP); en el servidor del Centro de Historia se espera por debajo de un segundo (RNF-02).

## Ficha, EAD e instrumentos

- **Ficha** (F-01 a F-08): siete áreas ISAD(G), línea de soporte y volumen, índices como enlaces a la búsqueda, lengua y escritura, objetos digitales con miniatura y visor, impresión limpia por `@media print`. El enlace permanente usa el identificador interno (`/unidad/<pk>/`), que no cambia aunque cambie el código.
- **EAD 2002** (`services/ead.py`): `archdesc` con el nivel (fonds, series, file, item; sección y subsección como `otherlevel`), `did` completo (`unitid`, `unitdate normal`, `physdesc`, `physloc` con la signatura, `origination`, `langmaterial`), las áreas ISAD(G) y `controlaccess`; los descendientes van como componentes `c` anidados. La versión pública omite nombres, alcance y notas de las unidades sensibles. El documento está bien formado; no se valida contra el esquema porque el sistema no se conecta a internet.
- **Instrumentos**: FUID por subsección, CCD por nombres con firmas, TCA por serie, BANTER con términos en borrador y validados, rótulos con QR.
- **Listas controladas**: soporte y tipo de escritura viven en `Termino` (tipos `soporte` y `escritura`) y se amplían desde el sistema; los valores se desactivan, no se borran.

## Navegación lumínica

```
pregunta ─► intérprete ─► búsqueda ─► cajas agrupadas por relevancia
                                         │
                       color por estado ◄┘  (aquí está / otras / en consulta / restringido / intervención)
                                         │
             índices de LED por caja ◄───┘  (cuerpo.led_inicio + entrepaño × LED por entrepaño + posición × LED por caja)
                                         │
       órdenes «BRI, CLR, SET/BLK, SHOW» ─► controlador (USB o red local) ─► tira WS2812B en el estante
                                         │
            vista de sala animada en pantalla (siempre refleja el mismo estado)
```

Sin hardware, el controlador «Animación en pantalla» es el predeterminado y la vista de sala es la guía: la estantería se dibuja a partir de la fotografía del depósito y una linterna recorre la sala hasta la caja. Una búsqueda del público sin permiso para encender la estantería se anima solo en su pantalla (`led.vista_previa`), sin tocar el estado compartido ni el hardware.

Las luces se apagan solas tras el tiempo configurado y el brillo nunca pasa del 20 % (51 de 255), aunque se configure más: el servidor y el firmware lo limitan. Si el controlador no responde, la consulta sigue funcionando y la pantalla muestra el aviso.

## Seguridad

- Perfiles (pregunta 8.6): un administrador; una cuenta de descriptor por cada persona del equipo, que describe y edita pero no importa, exporta, restaura ni configura; y la consulta pública anónima, de solo lectura, que solo ve descripciones de acceso público y, en las unidades con datos sensibles, no ve nombres. Las cuentas no se borran: se desactivan.
- Contraseña de al menos 10 caracteres, bloqueo de 10 minutos tras 5 intentos fallidos, sesión que expira en 8 horas o al cerrar el navegador.
- La clave secreta de Django se genera en el propio equipo (`instancia/secret.key`); el código no contiene credenciales.
- Las digitalizaciones de registros restringidos no son accesibles por URL directa.
- Bitácora encadenada con SHA-256 y respaldos con manifiesto de huellas: evidencia de autenticidad e integridad (Ley 594 de 2000, art. 19).

## Migración a PostgreSQL o a otro proyecto Django

1. Copiar la aplicación `acervo/` al proyecto (`INSTALLED_APPS`).
2. Ejecutar las migraciones sobre PostgreSQL. El modelo no usa nada propio de SQLite.
3. Cargar el JSON completo exportado (*Exportes → JSON*), cuyo formato está versionado (`sgd-acervo/1`).
4. Para varias entidades, agregar el campo de inquilino (municipio) al modelo `Configuracion` y a las raíces de fondo; el resto de la jerarquía cuelga de ellas.

## Estructura de carpetas

```
sgd-acervo/
  servidor.py            arranque (waitress)
  iniciar.bat / .sh      doble clic en Windows / Linux
  manage.py              administración (pruebas, respaldos, importación por consola)
  nucleo/                configuración de Django
  acervo/                la aplicación (modelos, vistas, servicios, plantillas, estilos)
  datos/                 matriz del Fondo Alcaldía, plantilla de carga, estructura del CCD, plano del depósito,
                         reglas de clasificación y de datos sensibles
  docs/                  esta documentación (también visible dentro del sistema)
  firmware/              controlador LED (Arduino/ESP32 y MicroPython/Pico)
  scripts/               inicio automático en Windows, servicio para Raspberry Pi, cron de respaldo
  vendor/                dependencias Python puras
  instancia/             datos vivos (se crea al primer arranque; se puede mover con SGD_DATOS)
```

## Roles (2.0.0)

| Rol | Cuenta | Alcance |
|---|---|---|
| Desarrollador | Superusuario («modo desarrollador») | Todo, incluida la parte técnica: apariencia técnica, luces, IA, estantes y cuerpos, cuentas de desarrollador |
| Administrador | Grupo «Administrador» | El archivista: usuarios, institución y acceso, fotografías, instrumentos, importación, exportes, respaldos, bitácora |
| Descriptor | Grupo «Descriptor» | Descripción, calidad, datos sensibles, validación, verificación en sitio, BANTER, listas y rótulos |
| Consulta libre | Sin cuenta | Solo lectura de lo público, si está activa |

`acervo/permisos.py` define `requiere_desarrollador`, `requiere_admin` y `requiere_descriptor`. Cada rol incluye lo de los roles de abajo. El manual de cada rol (`docs/manuales/MAN-01` a `MAN-04`) se abre con el botón *Manual* de la barra lateral, en la sección de la página actual.

## Corte del equipo e instalación

`datos/corte.json` describe el corte de avance que viene cargado: la matriz, el catálogo de instrumentos (`datos/instrumentos/catalogo.json`, con los .docx del BANTER y la TCA) y las fotografías. `python manage.py preparar_instalacion` lo carga en este orden: instrumentos, BANTER, TCA, matriz (que se clasifica con el BANTER y a la que se aplica la TCA) y fotografías. Si ya hay descripciones, no vuelve a importar. `INSTALAR.bat` lo ejecuta en el servidor.

**Reemplazar sin perder trabajo.** Importar con «Reemplazar» borra y vuelve a crear la descripción de una subsección. Antes de borrar, `importador.trabajo_en_sistema` cuenta lo que no está en ninguna matriz: unidades editadas (`actualizado_por`), registradas después de la última carga completa según la bitácora, con la rama validada, con un estado distinto de «disponible», con marcas o excepciones de datos sensibles hechas en el sistema, con archivos digitales o con consultas. Si hay algo, la importación se detiene sin cambiar nada (`ReemplazoBloqueado`) salvo que el administrador marque *Reemplazar aunque se pierda ese trabajo*; entonces la bitácora guarda el resumen. Agregar sin reemplazar el mismo archivo (misma huella SHA-256) se rechaza.
