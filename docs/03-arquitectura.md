# Arquitectura

## Principios

1. **Cero nube.** Nada sale de la red local: sin CDN, sin fuentes externas, sin telemetría. La IA y las luces se comunican solo con `localhost` o con equipos de la misma red.
2. **Una carpeta portable.** Código, dependencias y datos viven en una carpeta que se copia de un equipo a otro. No se instala nada con `pip` en el equipo de destino.
3. **Bajo consumo.** Base embebida (SQLite), servidor WSGI en Python puro, interfaz renderizada en el servidor con muy poco JavaScript. Corre igual en el servidor HP del Centro de Historia y en una Raspberry Pi.
4. **Normativa en el modelo de datos.** La estructura de datos es ISAD(G) multinivel, con ubicación física, nivel de acceso (TCA) y disposición final como campos de primera clase.
5. **La IA interpreta, la base de datos responde.** El modelo de lenguaje solo traduce la pregunta a palabras clave; las ubicaciones salen siempre de los datos.
6. **Preparado para CiviData.** La aplicación `acervo` es un módulo Django reutilizable que puede integrarse a la plataforma CiviData (Django y PostgreSQL) sin reescribirse.

## Componentes

```
 Navegador (sala, oficina, celular en la red local)
        │  HTTP en la red local (puerto 8000)
        ▼
 ┌────────────────────────── servidor.py ──────────────────────────┐
 │ waitress (WSGI, Python puro, 4 hilos)                            │
 │ Django 5.2 LTS                                                    │
 │  ├─ acervo/views.py        consulta pública + gestión (admin)     │
 │  ├─ services/busqueda.py   búsqueda normalizada y ranking         │
 │  ├─ services/intencion.py  intérprete de preguntas por reglas     │
 │  ├─ services/ia.py         cliente del modelo local (opcional) ───┼──► llama.cpp / Ollama (localhost o red local)
 │  ├─ services/led.py        navegación lumínica ───────────────────┼──► controlador LED por USB serie o HTTP local
 │  ├─ services/importador.py limpieza de matrices Excel             │
 │  ├─ services/exportador.py FUID, CCD, AtoM, JSON, catálogo HTML   │
 │  ├─ services/respaldo.py   respaldo, verificación, restauración ──┼──► disco duro externo
 │  └─ services/auditoria.py  bitácora encadenada SHA-256            │
 └──────────────┬───────────────────────────────────────────────────┘
                ▼
     instancia/acervo.sqlite3  (modo WAL)    instancia/media/  (logo, fondo, digitalizaciones)
```

## Pila tecnológica y por qué

| Pieza | Elección | Razón |
|---|---|---|
| Lenguaje | Python 3.11–3.13 | Corre en Windows Server 2012 R2 (el servidor actual) y es el Python de Raspberry Pi OS. Es el lenguaje de CiviData. |
| Marco web | Django 5.2 LTS (soporte hasta abril de 2028) | ORM portable SQLite → PostgreSQL, autenticación, protección CSRF, migraciones y panel técnico listos. |
| Base de datos | SQLite en modo WAL | Un solo archivo, sin servicio que administrar, lecturas concurrentes, tolerante a cortes de energía. Para miles de registros responde en milisegundos. |
| Servidor | waitress | Python puro, funciona en Windows y Linux sin compilar nada. |
| Estáticos | WhiteNoise | Sirve CSS, JS y fuentes con caché, sin Nginx ni IIS. |
| Excel | openpyxl | Lee las matrices y genera FUID y CCD. |
| LED | pyserial + protocolo de texto | El mismo controlador sirve con Windows o Linux. |
| Interfaz | Plantillas Django + CSS propio + 4 KB de JavaScript | Sin compilación, sin dependencias de red, rápida en equipos modestos. |
| Tipografía | Bitter (títulos) y Atkinson Hyperlegible (texto), incluidas en el paquete | Atkinson fue diseñada para máxima legibilidad (distingue 0 de O, útil en códigos como CO170). Licencia OFL. |

Todas las dependencias son Python puro y están en `vendor/` (unos 16 MB). Ninguna requiere compilar.

## Modelo de datos

- **UnidadDescripcion.** Una descripción ISAD(G) en cualquier nivel (fondo, sección, subsección, serie, subserie, expediente, unidad documental) con los 26 elementos de la norma, puntos de acceso, nivel de acceso, estado, conservación, disposición final, ubicación (caja y legajo), alertas de calidad y origen de importación. La jerarquía es un árbol (`padre`), con el fondo raíz calculado para filtrar rápido.
- **Deposito → Estante → Caja.** La ubicación física, separada de la descripción intelectual (igual que en ICA-AtoM). El estante conoce su geometría (entrepaños, cajas por entrepaño) y su tramo de LED; la caja calcula sus índices de LED.
- **Consulta.** Salidas a sala y préstamos.
- **ObjetoDigital.** Digitalizaciones con su huella SHA-256.
- **Termino.** Banco terminológico (series, tipologías, productores, temas, lugares).
- **LoteImportacion.** Cada importación, con la huella del archivo y su informe.
- **EventoAuditoria.** Bitácora encadenada, no editable ni borrable desde la aplicación.
- **Configuracion.** Identidad visual, acceso, luces, IA y respaldo.

El diccionario de datos completo se genera solo en *Documentación → Diccionario de datos*.

## Búsqueda

Cada descripción guarda un campo `texto_busqueda` normalizado (minúsculas, sin tildes, sin signos). Una consulta se divide en términos, se quitan las palabras vacías, se reducen los plurales y se exige que todos los términos aparezcan. El orden de relevancia premia coincidencias en el título, en los temas y en nombres y lugares, y la frase completa. Con el Fondo Alcaldía completo, una búsqueda tarda entre 8 y 30 ms en un computador de escritorio; en el servidor del Centro de Historia o en una Raspberry Pi se espera bastante menos de un segundo. El método funciona igual en PostgreSQL.

## Navegación lumínica

```
pregunta ─► intérprete ─► búsqueda ─► cajas agrupadas por relevancia
                                         │
                       color por estado ◄┘  (aquí está / otras / en consulta / restringido / intervención)
                                         │
             índices de LED por caja ◄───┘  (estante.led_inicio + entrepaño × LED por entrepaño + posición × LED por caja)
                                         │
       órdenes «BRI, CLR, SET/BLK, SHOW» ─► controlador (USB o red local) ─► tira WS2812B en el estante
                                         │
            vista de sala animada en pantalla (siempre refleja el mismo estado)
```

Sin hardware, el controlador «Animación en pantalla» es el predeterminado y la vista de sala es la guía: la estantería se dibuja a partir de la fotografía del depósito y una linterna recorre la sala hasta la caja. Una búsqueda del público sin permiso para encender la estantería se anima solo en su pantalla (`led.vista_previa`), sin tocar el estado compartido ni el hardware.

Las luces se apagan solas tras el tiempo configurado. Si el controlador no responde, la consulta sigue funcionando y la pantalla muestra el aviso.

## Seguridad

- Un único perfil administrador; la consulta pública es anónima, de solo lectura, y solo ve descripciones de acceso público.
- Contraseña de al menos 10 caracteres, bloqueo de 10 minutos tras 5 intentos fallidos, sesión que expira en 8 horas o al cerrar el navegador.
- La clave secreta de Django se genera en el propio equipo (`instancia/secret.key`); el código no contiene credenciales.
- Las digitalizaciones de registros restringidos no son accesibles por URL directa.
- Bitácora encadenada con SHA-256 y respaldos con manifiesto de huellas: evidencia de autenticidad e integridad (Ley 594 de 2000, art. 19).

## Camino hacia CiviData

1. Copiar la aplicación `acervo/` al proyecto CiviData (`INSTALLED_APPS`).
2. Ejecutar las migraciones sobre PostgreSQL. El modelo no usa nada propio de SQLite.
3. Cargar el JSON completo exportado (*Instrumentos y exportes → JSON*), cuyo formato está versionado (`cividata-acervo/1`).
4. Para varias entidades, agregar el campo de inquilino (municipio) al modelo `Configuracion` y a las raíces de fondo; el resto de la jerarquía cuelga de ellas.

## Estructura de carpetas

```
sgd-acervo/
  servidor.py            arranque (waitress)
  iniciar.bat / .sh      doble clic en Windows / Linux
  manage.py              administración (pruebas, respaldos, importación por consola)
  nucleo/                configuración de Django
  acervo/                la aplicación (modelos, vistas, servicios, plantillas, estilos)
  datos/                 matriz del Fondo Alcaldía y reglas de clasificación
  docs/                  esta documentación (también visible dentro del sistema)
  firmware/              controlador LED (Arduino/ESP32 y MicroPython/Pico)
  scripts/               inicio automático en Windows, servicio para Raspberry Pi, cron de respaldo
  vendor/                dependencias Python puras
  instancia/             datos vivos (se crea al primer arranque; se puede mover con SGD_DATOS)
```
