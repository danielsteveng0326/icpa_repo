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

## Instalación en Windows Server 2012 R2

1. **Copie la carpeta** `sgd-acervo` a `D:\SGD-Acervo` (los datos quedarán en `D:\SGD-Acervo\instancia`).
2. **Python portable.** En cualquier computador con internet, descargue de python.org el paquete *Windows embeddable package (64-bit)* de Python 3.12 o 3.13 (versiones que python.org lista como compatibles con Windows Server 2012 R2). Descomprímalo en `D:\SGD-Acervo\python\`.
3. Ejecute `scripts\preparar_python_portable.bat` (deja que el Python portable encuentre el sistema y sus dependencias).
4. Haga doble clic en `iniciar.bat`. La ventana mostrará las direcciones de acceso.
5. Abra `http://127.0.0.1:8000` en el navegador del servidor. El asistente pide crear la cuenta de administrador y ofrece cargar la matriz del Fondo Alcaldía incluida.
6. **Inicio automático y respaldo diario.** Ejecute como Administrador `scripts\inicio_automatico_windows.bat`. Registra dos tareas programadas: arrancar el sistema con Windows y respaldar todos los días a las 6:00 p. m.
7. **Acceso desde otros equipos de la sala.** Abra el puerto en el firewall (como Administrador):

   ```
   netsh advfirewall firewall add rule name="SGD Acervo" dir=in action=allow protocol=TCP localport=8000 profile=private,domain
   ```

Si Python no arranca con un error sobre `api-ms-win-crt-runtime`, falta el *Universal C Runtime*: instale la actualización KB2999226 para Windows Server 2012 R2 (paquete .msu descargable desde el catálogo de Microsoft Update).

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
| Respaldo | Automático a las 6:00 p. m. Manual: *Respaldos → Crear respaldo ahora* o `python manage.py respaldar` |
| Verificar el sistema | `python manage.py verificar_sistema` (integridad de la base, cadena de auditoría, mapa de LED por cuerpo, brillo máximo y códigos de referencia únicos) |
| Ajustar la estantería al plano | `python manage.py aplicar_plano` (después de corregir `datos/plano_deposito.json` por la verificación en sitio) |
| Generar la plantilla de carga | `python manage.py generar_plantilla` |
| Importar por consola | `python manage.py importar_matriz ruta\archivo.xlsx --subseccion juzgado` (o `alcaldia`, `tesoreria`) |
| Cambiar contraseña | Administrador: `python manage.py changepassword administrador`. Descriptores: *Usuarios* |
| Correr las pruebas | `python manage.py test acervo` |
| Actualizar el sistema | Detener, reemplazar todo **excepto** `instancia/`, arrancar. Las migraciones se aplican solas y conservan los datos. |

En Windows con Python portable, anteponga la ruta: `python\python.exe manage.py respaldar`.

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
| Pérdida de la contraseña | Procedimiento `changepassword` desde la consola del servidor |

## Paso de la versión 1.1 a la 2

La versión 2 cambia la estructura del cuadro (un fondo con la sección Despacho del Alcalde y las subsecciones Misceláneo, Judicial y Tesorería), el código de referencia y la ubicación (estante, cuerpo y entrepaño). La migración conserva los datos existentes: cada estante de la 1.1 pasa a ser el cuerpo 1 de ese estante, sin mover cajas ni LED, y el código de cada unidad queda como «código anterior».

Como la 1.1 no tiene datos cargados a mano, la forma recomendada es:

1. Crear un respaldo de la 1.1 (*Respaldos → Crear respaldo ahora*) y guardarlo en el disco externo.
2. Reemplazar el programa (todo excepto `instancia/`) y arrancar: las migraciones se aplican solas.
3. Volver a importar la matriz del Fondo Alcaldía con «Reemplazar» marcado. El importador retira las secciones por productor de la 1.1, crea la estructura nueva, asigna los códigos y ubica las cajas en el Estante 2. Las cajas de la 1.1 se reutilizan, y los estantes vacíos que no están en el plano se retiran. Todo queda en la bitácora.
4. Ejecutar `python manage.py verificar_sistema`.

Una instalación nueva (borrar `instancia/acervo.sqlite3` y pasar por el asistente) da el mismo resultado.

## Versión de Python

El sistema necesita Python 3.11, 3.12 o 3.13. Con Python 3.10 o anterior la documentación integrada no abre, porque el Markdown incluido en `vendor/` exige 3.11.
