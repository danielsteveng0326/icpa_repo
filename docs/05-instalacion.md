# Instalación y operación

## El servidor del Centro de Historia (según el registro fotográfico)

| Elemento | Valor observado |
|---|---|
| Equipo | HP ProLiant ML110 Gen9 (torre), nombre de red HISTORYCENTER, grupo WORKGROUP |
| Procesador | Intel Xeon E5-2603 v3, 1,60 GHz, 6 núcleos (sin Turbo ni Hyper-Threading; soporta AVX2) |
| Memoria | 8 GB (7,87 GB utilizables) |
| Sistema operativo | Windows Server 2012 R2 Foundation 6.3.9600, activado (OEM), arranque UEFI, arranque seguro desactivado |
| Almacenamiento | Windows ve un solo disco de 1,86 TB, dividido en C: (931 GB, 904 libres) y D: «DATA» (931 GB, 730 libres) |
| Otros | Unidad de DVD-RW con soporte M-DISC; configuración regional España; zona horaria UTC-5 |
| Entorno | Junto al servidor hay un equipo que parece una UPS o regulador; estante con polvo y cableado expuesto |

### Lo que esto significa

- **El sistema cabe con holgura.** La aplicación usa unos 150 MB de memoria y menos de 50 MB de disco más los datos. La búsqueda responde en milisegundos.
- **Windows Server 2012 R2 ya no recibe actualizaciones de seguridad** (su soporte extendido terminó en octubre de 2023). Al operar sin internet el riesgo baja, pero no conecte este servidor a internet ni le instale software de origen dudoso.
- **C: y D: comparten disco.** Si la controladora no tiene un arreglo RAID configurado (verifíquelo en el utilitario de HPE al arrancar), una falla del disco perdería ambas unidades. **El respaldo en disco duro externo no es opcional.**
- **La unidad de DVD admite M-DISC**, un medio óptico de larga duración. Grabar un respaldo anual en M-DISC es una buena copia fuera de línea complementaria.
- **Ollama no funciona en este Windows** (exige Windows 10 22H2 o posterior). La IA local se puede probar con llama.cpp en este servidor o ejecutar en una Raspberry Pi 5 de la red local (ver *IA local*).
- Conviene cambiar la configuración regional a **Colombia** para que fechas y separadores se muestren como se usan aquí.

## Topologías posibles

**A. Sin compras (recomendada para empezar).** El sistema corre en el ProLiant. Las luces se conectan por USB con un microcontrolador. La IA usa el intérprete por reglas (instantáneo) o llama.cpp si el rendimiento resulta aceptable.

**B. Bajo consumo.** Una Raspberry Pi 5 de 8 GB con disco SSD corre el sistema, la IA y las luces. El ProLiant queda como destino de respaldos y estación de digitalización. Como referencia de orden de magnitud, una Raspberry Pi 5 consume menos de 10 W, mientras que un servidor torre como el ProLiant consume varias decenas de vatios encendido todo el día; mida el consumo real antes de decidir.

El mismo paquete funciona en ambas, sin cambios.

## Cómo funciona en Windows

El sistema no es un `.exe` compilado. El programa que corre es `python.exe`, el Python portable oficial (Windows embeddable package 3.12.10) que viene dentro de la carpeta, con el servidor web incluido (waitress). No se instala Python en Windows, no hay servicios aparte y no hace falta internet.

| Pieza | Qué hace |
|---|---|
| `D:\Cantaro` | Programa, dependencias de `vendor\`, corte del equipo en `datos\` y documentación |
| `D:\Cantaro\python\python.exe` | Ejecuta el sistema |
| `D:\Cantaro\instancia` | Datos vivos: base SQLite, archivos, respaldos, fotografías y registros. Una actualización nunca la reemplaza |
| Tarea «Cántaro - servidor» | Arranca el sistema al encender el servidor, con la cuenta SYSTEM, aunque nadie inicie sesión |
| Tarea «Cántaro - respaldo diario» | Respaldo a las 6:00 p. m. |
| Regla de firewall «Cántaro» | Puerto 8000 abierto para la red local (perfiles privado y de dominio) |
| Acceso directo «Cántaro» | Escritorio y menú Inicio de todos los usuarios; abre el sistema en Firefox, Chrome o Edge |
| Acceso directo «Reiniciar Cántaro» | En la carpeta del sistema; detiene y vuelve a iniciar el servidor |

**Navegador.** Internet Explorer 11, el de Windows Server 2012 R2, no sirve para el sistema. Las últimas versiones que soportan Windows Server 2012 R2 son Chrome 109 y Firefox 115 ESR. La memoria USB trae el instalador sin conexión de **Firefox ESR 115.47.0 en español (64 bits)**, que `INSTALAR.bat` instala solo si el servidor no tiene un navegador actual.

## Instalación desde la memoria USB (Windows Server 2012 R2)

En una actualización, el instalador reconoce las carpetas predeterminadas anteriores y conserva la ruta y los identificadores de las tareas existentes. Si se instaló en otra ubicación, indique esa misma carpeta al ejecutar `INSTALAR.bat`.

El paquete `Cántaro_<versión>_<fecha>.zip` trae el sistema, el Python portable, el corte del equipo (matriz, BANTER INS.03, TCA INS.05, instrumentos y fotografía), el instalador de Firefox ESR e `INSTALAR.bat`.

1. Descomprima el paquete en la memoria USB.
2. En el servidor, abra la carpeta del paquete, haga clic derecho en `INSTALAR.bat` y elija *Ejecutar como administrador*.
3. El instalador hace, en este orden:
    1. copia el sistema a `D:\Cantaro` (o `C:\Cantaro` si no hay D:); si ya hay una instalación, la detiene y la actualiza conservando `instancia`;
    2. comprueba la huella SHA-256 de cada archivo contra `SHA256SUMS.txt`;
    3. ejecuta `preparar_instalacion`: aplica las migraciones, carga el corte del equipo y escribe el diagnóstico del equipo en `instancia\registros\diagnostico_AAAA-MM-DD.txt`;
    4. busca Chrome, Edge o Firefox y, si no hay ninguno, instala Firefox ESR sin preguntas;
    5. registra las tareas de arranque y de respaldo diario y la regla del firewall;
    6. crea los accesos directos;
    7. inicia el sistema y abre el navegador.
4. En el asistente, cree la cuenta del **desarrollador** (usuario por defecto `desarrollador`). Después, en *Usuarios*, cree la cuenta del archivista con el rol **Administrador** y las de los descriptores.

Opciones de `INSTALAR.bat`:

| Uso | Resultado |
|---|---|
| `INSTALAR.bat` | Instala o actualiza en `D:\Cantaro` |
| `INSTALAR.bat "E:\Cantaro"` | Instala en otra carpeta |
| `INSTALAR.bat "C:\Prueba-Cantaro" /prueba` | Instalación de prueba: otra carpeta, otra base, puerto 8010, sin tareas, firewall ni accesos directos |

Si el instalador avisa que falta el *Universal C Runtime*, instale la actualización KB2999226 de Windows Server 2012 R2 (Windows Update o el paquete .msu del catálogo de Microsoft Update) y vuelva a ejecutarlo. Un servidor actualizado desde 2016 ya la tiene.

### Diagnóstico del equipo

`python\python.exe manage.py preparar_instalacion` (lo ejecuta el instalador) revisa y deja por escrito, sin instalar nada:

- versión de Windows, procesador, núcleos y memoria;
- espacio libre en el disco de los datos;
- versiones de Python y SQLite;
- presencia del Universal C Runtime (`ucrtbase.dll`);
- navegadores encontrados con su versión, y si sirven;
- estado del puerto 8000;
- observaciones con lo que hay que corregir.

El resumen del último diagnóstico aparece en *Apariencia técnica* (modo desarrollador).

### Instalación manual (sin INSTALAR.bat)

1. Descomprima el paquete en `D:\Cantaro`.
2. `python\python.exe scripts\verificar_paquete.py` debe decir «Paquete íntegro».
3. `python\python.exe manage.py preparar_instalacion`.
4. Como administrador: `scripts\inicio_automatico_windows.bat` y la regla del firewall:

   ```
   netsh advfirewall firewall add rule name="Cántaro" dir=in action=allow protocol=TCP localport=8000 profile=private,domain
   ```

5. `iniciar.bat` y `http://127.0.0.1:8000` en Firefox, Chrome o Edge.

## Instalación en Raspberry Pi (Raspberry Pi OS de 64 bits)

```
sudo mkdir -p /opt/sgd-acervo && sudo chown pi:pi /opt/sgd-acervo
cp -r sgd-acervo/* /opt/sgd-acervo/
cd /opt/sgd-acervo && python3 servidor.py         # prueba manual
sudo usermod -aG dialout pi                         # acceso al controlador LED por USB
sudo cp scripts/sgd-acervo.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now sgd-acervo
crontab -e    # pegar la línea de scripts/respaldo-diario.cron
```

Use un SSD (por USB 3 o con la placa NVMe) en lugar de la tarjeta microSD para la carpeta `instancia`. Para una pantalla de consulta en la sala, inicie Chromium en modo quiosco: `chromium --kiosk http://localhost:8000`.

## Operación diaria

| Tarea | Cómo |
|---|---|
| Arrancar | Automático (tarea programada o servicio). Manual: `iniciar.bat` o `./iniciar.sh` |
| Reiniciar | Acceso directo *Reiniciar Cántaro* (`scripts\reiniciar_servidor.bat`; con `/detener` solo detiene) |
| Preparar o revisar la instalación | `python manage.py preparar_instalacion` (migraciones, corte del equipo si la base está vacía, diagnóstico). `--forzar` vuelve a cargar el BANTER, la TCA y la matriz del corte |
| Respaldo | Automático a las 6:00 p. m. Manual: *Respaldos → Crear respaldo ahora* o `python manage.py respaldar` |
| Probar la restauración | Cada seis meses y al cierre del proyecto: *Respaldos → Probar la restauración* o `python manage.py prueba_restauracion --ronda 2` |
| Armar el paquete de instalación | `python manage.py empaquetar --python ruta\python-3.12.10-embed-amd64.zip --navegador "ruta\Firefox Setup 115.47.0esr.exe"` |
| Generar las evidencias y el acta | `python manage.py generar_evidencias --con-pruebas` |
| Verificar el sistema | `python manage.py verificar_sistema` (integridad de la base, cadena de auditoría, mapa de LED por cuerpo, brillo máximo, códigos de referencia únicos y al día con el número de su caja, y versión pública fuera de la búsqueda libre) |
| Verificar la estantería | *Estantería → Recorrido digital*, desde el navegador. `python manage.py aplicar_plano` recalcula las ubicaciones con la estantería del sistema. Agregar filas por Excel conserva las cajas existentes |
| Generar la plantilla de carga | `python manage.py generar_plantilla` |
| `python manage.py importar_matriz archivo.xlsx --subseccion juzgado` | Revisa sin guardar. Añada `--filas 11 13` para confirmar esas filas o `--conservar` para agregar todas las nuevas. Solo para cortes completos use `--reemplazar REEMPLAZAR`. Añadir `--forzar-reemplazo` autoriza perder las ediciones de esas subsecciones. La carga genera un respaldo verificado |
| Cambiar contraseña | Desarrollador o administrador: en el navegador del propio servidor, *Ingresar → ¿Olvidó la contraseña?* (código de un solo uso en `instancia\RECUPERAR_CLAVE.txt`), o `python manage.py changepassword <usuario>`. Descriptores: *Usuarios* |
| Correr las pruebas | `python manage.py test acervo` |
| Actualizar el sistema | Ejecutar como administrador el `INSTALAR.bat` del paquete nuevo: detiene, copia, conserva `instancia/`, migra y arranca. Sin el instalador: detener, reemplazar todo **excepto** `instancia/` y arrancar |

En Windows con Python portable, anteponga la ruta: `python\python.exe manage.py respaldar`.

## Paquete de instalación (RNF-03)

`python manage.py empaquetar` arma `instancia/exportes/paquetes/Cántaro_<versión>_<AAAA-MM-DD>.zip` con:

- el sistema y sus dependencias de `vendor/`, sin `instancia/`, sin `.git` y sin archivos de trabajo;
- con `--python ruta\python-3.12.10-embed-amd64.zip`, el Python portable ya ajustado en `python\` (hace lo mismo que `preparar_python_portable.bat`);
- con `--navegador "ruta\Firefox Setup 115.47.0esr.exe"`, el instalador del navegador en `instaladores\` (no se copia al servidor: lo usa `INSTALAR.bat` desde la memoria);
- `INSTALAR.bat` en la raíz;
- `SHA256SUMS.txt`, con la huella SHA-256 de cada archivo;
- `MANIFIESTO.json`, con la versión, la fecha y el commit de git;
- `LEEME_INSTALACION.txt`, con los pasos.

`scripts/verificar_paquete.py` solo usa la biblioteca estándar de Python, así que corre antes de instalar nada. Recalcula las huellas y avisa qué archivo falta o cambió. Para comprobar el `.zip` completo contra la huella que muestra el comando: `certutil -hashfile Cántaro_....zip SHA256` en Windows, o `sha256sum` en Linux.

**Tiempo medido** el 2026-12-13 en un equipo de desarrollo con Windows 11, sin red, con el paquete 2.0.0 (2.142 archivos, 71,9 MB con el Python portable 3.12.10 y Firefox ESR 115.47.0) descomprimido en una carpeta que hacía de memoria USB y `INSTALAR.bat "<carpeta nueva>" /prueba`:

- instalación nueva completa (copia, verificación de las 2.142 huellas, migraciones, corte del equipo con 2.031 unidades, BANTER y TCA, diagnóstico y arranque hasta que el sistema responde): **18 s**;
- actualización sobre la misma carpeta (detiene, copia, verifica, conserva `instancia`, no vuelve a importar y arranca): **6 s**.

En el ProLiant hay que repetir la medición y anotarla en el registro de pruebas. Las tareas programadas, la regla del firewall, los accesos directos y la instalación de Firefox no se ejercitan en el modo de prueba: se comprueban en la instalación real, con permisos de administrador.

## Prueba de restauración (RNF-04, RF-11, actividad 7.1)

La prueba **no toca los datos en uso**. Se hace desde *Respaldos → Probar la restauración* o con `python manage.py prueba_restauracion [--respaldo ruta.zip] [--ronda 1|2]`, y sigue estos pasos:

1. Crea un respaldo nuevo en el destino configurado (el disco externo) o toma el que se indique.
2. Verifica las huellas del manifiesto.
3. Lo restaura en una carpeta temporal aparte y comprueba la copia restaurada:
    - `integrity_check` y `foreign_key_check`;
    - los conteos de cada tabla contra el manifiesto;
    - los archivos digitales con su huella;
    - la cadena de auditoría de la copia;
    - una muestra de 20 unidades comparadas campo por campo con la base viva.
4. Deja un informe en HTML y JSON en `instancia/exportes/evidencias/pruebas_restauracion/` y un evento en la bitácora.

El proyecto pide dos rondas: la **1, durante la ejecución**, y la **2, al cierre**. Después se recomienda una prueba cada seis meses. Si alguna comprobación falla, el comando termina con error y el informe dice cuál.

## Evidencias PRO-SEG-01 y acta de entrega (RNF-06, 16.1)

`python manage.py generar_evidencias [--fecha AAAA-MM-DD] [--version-documento V02] [--con-pruebas]` deja en `instancia/exportes/evidencias/<fecha>/` los archivos que pide el protocolo, con nombres como `2026-12-13_ACT-058_MOD_MODELO-DE-DATOS_JM_V01.html`:

| Tipo | Evidencia |
|---|---|
| MOD | Modelo de datos con el diagrama de entidades y relaciones |
| DIC | Diccionario de datos (Excel) |
| VER | Notas de versión, commit, huella del código y del último paquete |
| REG | Registro de pruebas y salida de `verificar_sistema`; con `--con-pruebas`, también la salida completa de las pruebas automáticas |
| MAN | Manuales por rol (MAN-01 consulta libre, MAN-02 descriptor, MAN-03 administrador, MAN-04 desarrollador) y manual técnico |
| FIC | Ficha para el registro del software en la DNDA |
| INS | CCD, FUID, BANTER, TCA, catálogo público y EAD |
| RES | Respaldo verificado e informes de las pruebas de restauración de cada ronda |
| ANX | Componente tecnológico del PGD, con las cifras del momento |
| ACTA | Acta de entrega: cada entregable con su estado, evidencias y huellas, lo pendiente en sitio y las firmas |
| IND | Índice de evidencias (HTML y CSV) con la huella SHA-256 de cada archivo |

Los números de actividad, los códigos de tipo, las iniciales del responsable (JM, James Mosquera) y los firmantes del acta están en `datos/evidencias.json`. Si el protocolo usa otros, se corrigen ahí y se vuelve a generar.

Los HTML son autocontenidos: abren sin red y se imprimen a PDF desde el navegador. Cada generación queda en la bitácora. El comando también actualiza `licencias/TERCEROS.md`.

## Configuración local

`instancia/config.json` se crea en el primer arranque:

```json
{ "host": "0.0.0.0", "puerto": 8000, "hosts_permitidos": ["*"], "hilos": 4, "debug": false }
```

- `host` en `127.0.0.1` limita el acceso al propio servidor.
- La variable de entorno `SGD_DATOS` permite guardar los datos en otra carpeta o disco.

## Riesgos y medidas

| Riesgo | Medida |
|---|---|
| Falla del disco del servidor | Respaldo diario en disco externo, copia anual en M-DISC, verificar RAID |
| Sistema operativo sin soporte | Mantener el servidor sin internet; migrar a la Raspberry Pi o a un Windows con soporte cuando sea posible |
| Corte de energía | UPS; SQLite en modo WAL; inicio automático |
| Polvo y temperatura | Limpiar rejillas del servidor; no obstruir el frente |
| Datos personales en sumarios | Todo es público salvo los casos con datos sensibles (P29): el archivista marca cada caso (el sistema sugiere por palabras clave) y la consulta pública lo describe sin nombres |
| Pérdida de la contraseña | *¿Olvidó la contraseña?* en el navegador del propio servidor (solo desde 127.0.0.1 y con el código que el sistema escribe en su disco) o `changepassword` desde la consola |
| Navegador antiguo en el servidor | Firefox ESR 115 en la memoria; el acceso directo abre el navegador actual, no Internet Explorer |

## Paso de la versión 1.1 a la 2

La versión 2 cambia la estructura del cuadro (un fondo con la sección Despacho del Alcalde y las subsecciones Misceláneo, Judicial y Tesorería), el código de referencia y la ubicación (estante, cuerpo y entrepaño). La migración conserva los datos existentes: cada estante de la 1.1 pasa a ser el cuerpo 1 de ese estante, sin mover cajas ni LED, y el código de cada unidad queda como «código anterior».

Como la 1.1 no tiene datos cargados a mano, la forma recomendada es:

1. Crear un respaldo de la 1.1 (*Respaldos → Crear respaldo ahora*) y guardarlo en el disco externo.
2. Reemplazar el programa (todo excepto `instancia/`) y arrancar: las migraciones se aplican solas.
3. Volver a importar la matriz del Fondo Alcaldía con «Reemplazar» marcado. El importador retira las secciones por productor de la 1.1, crea la estructura nueva, asigna los códigos y ubica las cajas en el ES1 (la pared de la sala; los códigos viejos de la matriz la llaman «Estante 2»). Las cajas de la 1.1 se reutilizan, y los estantes vacíos que no están en el plano se retiran. Todo queda en la bitácora.
4. Ejecutar `python manage.py verificar_sistema`.

Una instalación nueva (borrar `instancia/acervo.sqlite3` y pasar por el asistente) da el mismo resultado.

## Versión de Python

El sistema necesita Python 3.11, 3.12 o 3.13. Con Python 3.10 o anterior la documentación integrada no abre, porque el Markdown incluido en `vendor/` exige 3.11.
