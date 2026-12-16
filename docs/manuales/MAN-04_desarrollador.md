# MAN-04 · Manual del desarrollador

| Código | Versión | Fecha | Rol | Sistema |
|---|---|---|---|---|
| MAN-04 | 1.2 | 2026-12-15 | Desarrollador (modo desarrollador) | SGD Acervo 2.1.0 |

Elaboró: James Mosquera Rentería. Aplica a la instalación del sistema en el Archivo Histórico del Instituto de Cultura de El Carmen de Viboral.

## 1. Objetivo {#objetivo}

Establecer cómo se instala, se pone en marcha, se configura en su parte técnica, se actualiza y se mantiene el SGD Acervo en el servidor del Instituto.

## 2. Alcance {#alcance}

Cubre la instalación desde la memoria USB, el funcionamiento en Windows, el diagnóstico del equipo, la primera puesta en marcha, la apariencia técnica, las luces de la estantería, la IA local, la geometría de estantes y cuerpos, los comandos de consola, la actualización y la recuperación. El desarrollador tiene además todas las funciones del administrador (MAN-03) y del descriptor (MAN-02).

## 3. Responsabilidades del desarrollador {#responsabilidades}

- Instalar y actualizar el sistema con el paquete oficial y comprobar su integridad.
- Crear la cuenta del administrador (archivista) después de la instalación.
- Mantener la configuración técnica y no exponer el sistema fuera de la red local.
- Revisar el diagnóstico del equipo y los registros cuando haya fallas.
- No guardar contraseñas en archivos del sistema ni en el repositorio.

## 4. Cómo funciona en el servidor {#funcionamiento}

| Pieza | Dónde está | Qué hace |
|---|---|---|
| Carpeta del sistema | `D:\SGD-Acervo` (o `C:\SGD-Acervo`) | Programa, dependencias, datos del corte y documentación |
| Python portable | `D:\SGD-Acervo\python\python.exe` | Ejecuta el sistema. Es el Python oficial para Windows, sin instalación |
| Datos | `D:\SGD-Acervo\instancia` | Base de datos SQLite, archivos digitales, respaldos, fotografías y registros. Nunca se reemplaza al actualizar |
| Tarea «SGD Acervo - servidor» | Programador de tareas de Windows | Arranca el servidor al encender el equipo, con la cuenta SYSTEM, aunque nadie inicie sesión |
| Tarea «SGD Acervo - respaldo diario» | Programador de tareas de Windows | Respaldo diario a las 6:00 p. m. |
| Regla de firewall «SGD Acervo» | Firewall de Windows | Abre el puerto 8000 para la red local (perfiles privado y de dominio) |
| Acceso directo «SGD Acervo» | Escritorio y menú Inicio de todos los usuarios | Abre el sistema en el navegador |
| Acceso directo «Reiniciar SGD Acervo» | Carpeta del sistema | Detiene y vuelve a iniciar el servidor |

El sistema no es un `.exe` compilado: el programa que corre es `python.exe` con el servidor web incluido (waitress). No usa internet, no instala servicios aparte y no depende de bases de datos externas. Consume menos de 300 MB de memoria; el servidor HP ProLiant ML110 Gen9 con 8 GB lo soporta con holgura.

**Navegador.** Internet Explorer 11, el navegador de Windows Server 2012 R2, no sirve. El sistema funciona con Chrome o Edge 109 en adelante y con Firefox 115 ESR en adelante (las últimas versiones que soporta Windows Server 2012 R2). La memoria trae el instalador sin conexión de Firefox ESR 115.

**Acceso desde otros equipos.** Desde la red local, en `http://IP-DEL-SERVIDOR:8000/`. La IP aparece en la ventana del servidor y en el diagnóstico.

## 5. Instalación desde la memoria USB {#instalacion}

Requisitos: Windows Server 2012 R2 o posterior, cuenta con permisos de administrador de Windows, 2 GB libres y la actualización KB2999226 (Universal C Runtime), presente en cualquier servidor actualizado desde 2016.

1. Conecte la memoria y abra la carpeta `SGD-Acervo_2.0.0_…`.
2. Haga clic derecho en `INSTALAR.bat` y elija *Ejecutar como administrador*.
3. Espere el final. El instalador muestra siete pasos:

| Paso | Acción |
|---|---|
| 1 | Copia el sistema a `D:\SGD-Acervo`. Si ya existe, detiene el servidor y actualiza; conserva `instancia` |
| 2 | Comprueba la huella SHA-256 de cada archivo contra `SHA256SUMS.txt` |
| 3 | Aplica las migraciones, carga el corte del equipo (matriz, BANTER INS.03, TCA INS.05, instrumentos y fotografía) y escribe el diagnóstico del equipo |
| 4 | Busca Chrome, Edge o Firefox; si no hay ninguno, instala Firefox ESR desde la memoria |
| 5 | Registra las tareas de arranque y de respaldo diario, y la regla del firewall |
| 6 | Crea los accesos directos |
| 7 | Inicia el servidor y abre el navegador |

4. En el navegador aparece el asistente. Escriba el nombre de la institución, el usuario del desarrollador (por defecto `desarrollador`) y su contraseña (mínimo 10 caracteres). Pulse *Crear la cuenta e iniciar*.
5. En *Usuarios*, cree la cuenta del archivista con el rol **Administrador** y entréguele el manual MAN-03.

Resultado: el sistema responde en `http://127.0.0.1:8000/` con el corte del equipo cargado y arranca solo en cada encendido.

Control: la instalación completa tarda menos de 10 minutos (RNF-03). Para cambiar la carpeta, ejecute `INSTALAR.bat "E:\SGD-Acervo"` desde una consola con permisos de administrador.

**Instalación de prueba.** `INSTALAR.bat "C:\Prueba-SGD" /prueba` instala en otra carpeta, con su propia base de datos, en el puerto 8010 y sin tareas, firewall ni accesos directos. Sirve para ensayar una versión nueva sin tocar la instalación real. Para detenerla, cierre la ventana minimizada «SGD Acervo (prueba)».

## 6. Diagnóstico del equipo {#diagnostico}

El instalador deja `instancia\registros\diagnostico_AAAA-MM-DD.txt` con:

- versión de Windows, procesador, núcleos y memoria;
- espacio libre en el disco de los datos;
- versiones de Python y SQLite;
- presencia del Universal C Runtime;
- navegadores encontrados y si son aptos;
- estado del puerto;
- observaciones con lo que hay que corregir.

El resumen del último diagnóstico aparece en *Apariencia técnica*. Para renovarlo: `python\python.exe manage.py preparar_instalacion`.

## 7. Mapa del menú del desarrollador {#mapa}

| Opción | Para qué sirve | Sección |
|---|---|---|
| *Manual* | Este manual y los de los demás roles | — |
| Consulta, Gestión y Administración | Funciones de los demás roles | MAN-01 a MAN-03 |
| *Apariencia técnica* | Código del repositorio, dirección en la red, colores, tema, imagen de fondo | [8.1](#apariencia) |
| *Luces de la estantería* | Controlador LED, brillo, colores y geometría de los cuerpos | [8.2](#luces) |
| *IA local* | Motor de interpretación de preguntas | [8.3](#ia) |

## 8. Configuración técnica

### 8.1 Apariencia técnica {#apariencia}

| Ajuste | Efecto |
|---|---|
| Código del repositorio | Prefijo de los códigos de referencia nuevos (`CO170-AN-AHCV`). No cambiarlo después de imprimir rótulos |
| Dirección del sistema en la red local | La usan el QR de los rótulos y el enlace permanente de las fichas, por ejemplo `http://192.168.1.20:8000`. Si cambia, hay que reimprimir los rótulos |
| Colores y tema por defecto | Identidad visual; cada navegador puede elegir Auto, Claro u Oscuro |
| Imagen de fondo e intensidad | Imagen tenue detrás del contenido |
| Consulta pública enciende las luces | Permite que una búsqueda sin cuenta encienda la tira de LED |
| Dibujar lugares sin caja registrada | Muestra como caja sin número los lugares sin caja en el sistema |

Asigne al servidor una IP fija en la red local antes de fijar la dirección y de imprimir rótulos.

### 8.2 Luces de la estantería {#luces}

La vista de la sala funciona sin hardware. La tira de LED es opcional y comparte el mismo estado.

1. En *Luces de la estantería*, elija el controlador: *Animación en pantalla*, *Controlador USB (serial)* con su puerto (por ejemplo `COM3`), o *Controlador en red local (HTTP)* con su dirección.
2. Ajuste el brillo (máximo 51 de 255, por conservación de los documentos), el apagado automático y el máximo de cajas encendidas.
3. Pulse *Guardar*, luego *Probar conexión* y *Recorrido de prueba*.

**Estantes y cuerpos.** En *Estantería*, tabla *Cuerpos registrados*, *Editar* abre cada cuerpo: entrepaños, cajas por entrepaño, LED por caja, LED inicial y excepciones por caja. El sistema recalcula el LED de cada caja. El número del estante, cómo lo nombra la matriz y el lado del cuerpo 1 se ajustan en *Recorrido digital* (lo hace el equipo).

### 8.3 IA local {#ia}

El intérprete por reglas funciona sin modelo. Para usar un modelo local, elija el motor (servidor compatible OpenAI, como llama.cpp, u Ollama), escriba la dirección y el nombre del modelo, pulse *Guardar* y pruebe con *Interpretar*. La IA solo propone palabras clave, años y fondo; la búsqueda la hace la base de datos.

### 8.4 Instrumentos en el paquete de instalación {#paquete-instrumentos}

Los instrumentos que se crean en el sistema quedan en `instancia\media\instrumentos\<código>\`, que es parte de los datos de esa instalación. Para que una instalación nueva desde la USB traiga un instrumento cargado, como el INS.03 y el INS.05, hay que llevarlo al paquete:

- al crearlo: marque *Incluir en el paquete de instalación* (sección 4 del formulario, solo en modo desarrollador);
- después: en la ficha del instrumento, panel *Paquete de instalación*, pulse *Incluir en el paquete* o *Actualizar en el paquete* (por ejemplo, tras cargar una versión nueva).

Resultado: sus documentos se copian a `datos\instrumentos\` con nombres sin tildes (`INS.06_v1.pdf`) y el instrumento queda en `datos\instrumentos\catalogo.json`. *Quitar del paquete* hace lo contrario y no toca el sistema.

Control: los cambios en `datos\` son del programa, no de los datos. Para que lleguen a la USB hay que guardarlos en el repositorio y armar el paquete otra vez con `empaquetar`.

## 9. Comandos de consola {#comandos}

Se ejecutan en una consola abierta como administrador, en la carpeta del sistema, con `python\python.exe manage.py …`.

| Comando | Uso |
|---|---|
| `preparar_instalacion [--forzar]` | Migraciones, corte del equipo y diagnóstico. Con `--forzar` vuelve a cargar el BANTER, la TCA y la matriz del corte (reemplaza la descripción de esas subsecciones; haga un respaldo antes). Una subsección con trabajo hecho en el sistema no se reemplaza: el informe lo explica |
| `verificar_sistema` | Integridad de la base, cadena de la bitácora, mapa de LED, códigos únicos y al día con su caja, y versión pública fuera de la búsqueda libre |
| `respaldar` | Crea un respaldo |
| `prueba_restauracion --ronda 1` o `--ronda 2` | Prueba de restauración aparte, con informe |
| `aplicar_plano` | Recalcula la ubicación de las cajas con la estantería de la base |
| `python manage.py importar_matriz archivo.xlsx --subseccion juzgado` | Revisa sin guardar. Añada `--filas 11 13` para confirmar esas filas o `--conservar` para agregar todas las nuevas. Solo para cortes completos use `--reemplazar REEMPLAZAR`. Añadir `--forzar-reemplazo` autoriza perder las ediciones de esas subsecciones. La carga genera un respaldo verificado |
| `generar_plantilla` | Regenera la plantilla única de carga |
| `generar_evidencias --con-pruebas` | Evidencias del protocolo PRO-SEG-01, acta e índice |
| `empaquetar --python <embeddable.zip> --navegador <Firefox.exe>` | Arma el paquete para la memoria USB |
| `changepassword <usuario>` | Cambia la contraseña de una cuenta |
| `test acervo` | Pruebas automáticas |

## 10. Actualizar el sistema {#actualizacion}

1. Haga un respaldo desde *Respaldos* y cópielo a un medio externo.
2. Ejecute como administrador el `INSTALAR.bat` del paquete nuevo.

Resultado: el instalador detiene el servidor, copia la versión nueva, conserva `instancia`, aplica las migraciones y vuelve a iniciar. No vuelve a importar la matriz.

Control: después de actualizar, ejecute `verificar_sistema` y revise la versión al pie de la barra lateral.

**Cargar un corte nuevo del equipo.** Desde el sistema, el administrador importa la matriz y actualiza el BANTER y la TCA desde *Instrumentos archivísticos*. Desde la consola, reemplace los archivos de `datos\` y `datos\corte.json` y ejecute `preparar_instalacion --forzar`.

## 11. Detener, reiniciar y registros {#reinicio}

- *Reiniciar SGD Acervo* (carpeta del sistema) detiene y vuelve a iniciar el servidor. `scripts\reiniciar_servidor.bat /detener` solo lo detiene.
- Sin las tareas programadas, `iniciar.bat` arranca el servidor en una ventana.
- Los registros están en `instancia\registros`.

## 12. Recuperar el acceso {#recuperar-clave}

La contraseña del desarrollador o de un administrador se restablece en el propio servidor: `http://127.0.0.1:8000/ingresar/` › *¿Olvidó la contraseña?* › *Generar el código*; el código queda en `instancia\RECUPERAR_CLAVE.txt`. También con `python\python.exe manage.py changepassword desarrollador`.

### Banco terminológico y consulta de cajas {#banco}

En *BANTER*, busque por término o definición. Despliegue la serie y la subserie para leer sus definiciones y consultar documentos relacionados. El *Cuadro de clasificación* muestra la posición de cada categoría en el fondo. En *Estantería*, elija una caja y pulse *Ver descripción* para consultar fechas, productor, alcance, lugares y temas. El título abre la ficha completa según los permisos de consulta.

La ficha identifica el nivel del que provienen los datos comunes. «Sin dato registrado» indica que falta información. «Consulta completa en sala» identifica información protegida.

### Conservación y diagnóstico {#conservacion}

Consulte el diagnóstico inicial y el Sistema Integrado de Conservación publicados por el archivo. En la bienvenida, *Conoce el archivo* reúne la presentación, la valoración documental y la historia institucional cuando están disponibles.

En *Seguimiento ambiental*, pulse *Registrar medición*. Complete fecha, hora, ubicación, temperatura en grados Celsius, humedad relativa de 0 a 100 %, responsable, hallazgos, observaciones y acciones. Para rectificar una lectura use *Corregir* y explique el motivo. El historial conserva el original, el responsable y la cuenta que guardó cada cambio.

Filtre por fechas o ubicación. *Exportar a Excel* incluye todos los resultados de los filtros actuales. Marque *Incluir registros corregidos* para incorporar las versiones anteriores. Solo el equipo puede consultar las mediciones o descargarlas.

### Equivalencias de índices {#equivalencias}

En *Índices → Equivalencias*, revise cada sugerencia, seleccione el tipo y confirme la variante y la forma autorizada. Para «Junta caminos» puede aprobar «Junta de Caminos». En entidades, limítese a instituciones del índice de personas. El índice reúne los documentos de ambas formas y cuenta una sola vez cada unidad. *Retirar* separa la variante. El texto original permanece en la ficha.

### Publicación y originales

Edite la presentación en *Institución y acceso*. En *Instrumentos archivísticos*, abra *Documentos pendientes de incorporar* y elija el módulo correspondiente. Registre el documento principal y la fecha de copia si la conoce. Para varios formatos de la misma versión, abra *Agregar original o fechar la copia*. Para completar solo la fecha del principal, deje vacío el archivo. La fecha del documento, la de copia y la de carga son independientes.

La publicación habilita la descarga de todos los originales de la versión vigente. Revise su contenido antes de marcar la visibilidad pública. Para mostrar la historia, valoración, diagnóstico o SIC, seleccione el módulo correspondiente y marque el estado vigente. El informe de *Revisión del BANTER y la TCA* se lee de `datos/revision_banter_local.json` en el paquete de entrega. Es material interno para el archivista y queda fuera del repositorio público. Distribuya el ZIP del equipo por un canal privado. Valide las rutas y permisos antes de cambiar las versiones activas. Los documentos nuevos del BANTER y la TCA se ofrecen inicialmente para el historial.

## 13. Situaciones frecuentes {#situaciones}

| Situación | Qué hacer |
|---|---|
| El instalador pide permisos de administrador | Clic derecho en `INSTALAR.bat` › *Ejecutar como administrador* |
| Falta el Universal C Runtime (KB2999226) | Instalar la actualización con Windows Update y volver a ejecutar el instalador |
| «El paquete está incompleto o alterado» | Copiar de nuevo el .zip original y descomprimirlo otra vez |
| El navegador muestra una página en blanco o sin estilos | Es Internet Explorer: usar el acceso directo «SGD Acervo» (abre Firefox, Chrome o Edge) |
| Otros equipos no abren el sistema | Revisar la regla «SGD Acervo» del firewall, la IP del servidor y que los equipos estén en la misma red |
| El puerto 8000 está ocupado | Cambiar el puerto en `instancia\config.json` (`"puerto": 8001`), la regla del firewall y la dirección en la red |
| El sistema no arranca después de un corte de luz | Revisar la tarea «SGD Acervo - servidor» en el Programador de tareas; usar *Reiniciar SGD Acervo* |
| `verificar_sistema` reporta la cadena de la bitácora rota | No editar la base; restaurar el último respaldo íntegro en una instalación de prueba y comparar |

## 14. Términos {#terminos}

| Término | Definición |
|---|---|
| Python portable (embeddable) | Distribución oficial de Python que funciona desde una carpeta, sin instalarse |
| Tarea programada | Programa que Windows ejecuta en un momento definido (al iniciar, cada día) |
| Instancia | Carpeta de datos vivos del sistema (`instancia`) |
| Corte | Entrega del equipo con la matriz y los instrumentos a una fecha (`datos\corte.json`) |
| Migración | Cambio de la estructura de la base de datos que se aplica conservando los datos |
| SHA-256 | Huella que identifica el contenido exacto de un archivo |

## 15. Control de cambios {#cambios}

| Versión | Fecha | Cambio |
|---|---|---|
| 1.0 | 2026-12-13 | Primera versión, para SGD Acervo 2.0.0 |
| 1.1 | 2026-12-13 | Comandos `verificar_sistema` e `importar_matriz` de la 2.0.4 |
| 1.2 | 2026-12-15 | Consulta, conservación y acceso a los documentos en SGD Acervo 2.1.0 |
