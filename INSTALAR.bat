@echo off
rem ==========================================================================
rem  Cantaro - instalador desde la memoria USB
rem  Windows Server 2012 R2 en adelante (tambien Windows 10 y 11).
rem
rem  Uso (clic derecho > "Ejecutar como administrador"):
rem    INSTALAR.bat                       instala o actualiza en D:\Cantaro
rem                                       (C:\Cantaro si el equipo no tiene D:)
rem    INSTALAR.bat "E:\Cantaro"       instala en otra carpeta
rem    INSTALAR.bat "C:\Prueba" /prueba   instalacion de prueba: no registra tareas,
rem                                       firewall ni accesos directos; puerto 8010
rem
rem  Una instalacion existente se actualiza: la carpeta "instancia" (base de datos,
rem  archivos, respaldos) se conserva siempre.
rem ==========================================================================
setlocal EnableExtensions
cd /d "%~dp0"
set "ORIGEN=%~dp0"
if "%ORIGEN:~-1%"=="\" set "ORIGEN=%ORIGEN:~0,-1%"
call "%ORIGEN%\scripts\nombre_producto.bat"
set "PRUEBA="
set "DESTINO=%~1"
if /i "%~1"=="/prueba" (set "PRUEBA=1" & set "DESTINO=")
if /i "%~2"=="/prueba" set "PRUEBA=1"
set "PUERTO=8000"
if defined PRUEBA set "PUERTO=8010"
set "PF86=%ProgramFiles(x86)%"
set "INICIO=%TIME%"

echo.
echo  %PRODUCTO% - instalacion
echo  ------------------------------------------------------------
if defined PRUEBA echo  MODO PRUEBA: sin tareas programadas, firewall ni accesos directos.

rem --- 1. Permisos -----------------------------------------------------------
if defined PRUEBA goto destino
net session >nul 2>&1
if errorlevel 1 (
  echo.
  echo  Este instalador necesita permisos de administrador.
  echo  Cierre esta ventana, haga clic derecho en INSTALAR.bat y elija
  echo  "Ejecutar como administrador".
  echo.
  pause
  exit /b 1
)

:destino
rem --- 2. Carpeta de destino --------------------------------------------------
rem Actualizar en la carpeta actual para conservar la base, los medios y los respaldos.
if not defined DESTINO if not defined PRUEBA (
  for %%R in (D:\Cantaro C:\Cantaro D:\SGD-Acervo C:\SGD-Acervo) do (
    if not defined DESTINO if exist "%%R\instancia\acervo.sqlite3" set "DESTINO=%%R"
  )
)
if not defined DESTINO if defined PRUEBA set "DESTINO=C:\Prueba-Cantaro"
if not defined DESTINO if exist "D:\" set "DESTINO=D:\Cantaro"
if not defined DESTINO set "DESTINO=C:\Cantaro"
echo  Origen:  %ORIGEN%
echo  Destino: %DESTINO%
if exist "%DESTINO%\instancia\acervo.sqlite3" echo  Ya hay una instalacion: se actualiza y se conservan sus datos.

rem --- 3. Componente de Windows que necesita Python (KB2999226) ---------------
if not exist "%SystemRoot%\System32\ucrtbase.dll" (
  echo.
  echo  Falta el componente "Universal C Runtime" de Windows ^(actualizacion KB2999226^).
  echo  Instalelo con Windows Update o con el instalador de la carpeta "instaladores"
  echo  si viene en la memoria, reinicie si lo pide y vuelva a ejecutar INSTALAR.bat.
  echo.
  pause
  exit /b 1
)

rem --- 4. Copia de los archivos ----------------------------------------------
if /i "%ORIGEN%"=="%DESTINO%" goto copiado
echo.
if exist "%DESTINO%\python\python.exe" (
  echo  Deteniendo el sistema en marcha para actualizarlo...
  schtasks /end /tn "%TAREAS% - servidor" >nul 2>&1
  call :detener
)
echo  [1/7] Copiando el sistema...
robocopy "%ORIGEN%" "%DESTINO%" /E /XD "%ORIGEN%\instancia" "%ORIGEN%\instaladores" /XF "*.pyc" /R:1 /W:1 /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 (
  echo  No se pudo copiar a %DESTINO%. Revise el espacio libre y los permisos.
  pause
  exit /b 1
)
:copiado
set "PY=%DESTINO%\python\python.exe"
if not exist "%PY%" (
  echo  No se encontro el Python portable en %DESTINO%\python.
  echo  El paquete debe traer la carpeta "python". Ver docs\05-instalacion.md.
  pause
  exit /b 1
)

rem --- 5. Integridad del paquete ----------------------------------------------
echo  [2/7] Comprobando que el paquete llego completo...
"%PY%" "%DESTINO%\scripts\verificar_paquete.py" "%DESTINO%"
if errorlevel 1 (
  echo  El paquete esta incompleto o alterado. Vuelva a copiarlo desde la memoria original.
  pause
  exit /b 1
)

rem --- 6. Base de datos, corte del equipo y diagnostico ------------------------
echo  [3/7] Preparando la base de datos, el corte del equipo y el diagnostico...
"%PY%" "%DESTINO%\manage.py" preparar_instalacion --puerto %PUERTO%
if errorlevel 1 (
  echo  La preparacion fallo. Revise el mensaje anterior y docs\05-instalacion.md.
  pause
  exit /b 1
)

rem --- 7. Navegador ------------------------------------------------------------
echo  [4/7] Buscando un navegador actual...
call :buscar_navegador
if defined NAVEGADOR goto navegador_listo
if defined PRUEBA goto navegador_listo
set "INSTALADOR_FX="
for %%F in ("%ORIGEN%\instaladores\Firefox*.exe") do set "INSTALADOR_FX=%%~fF"
if not defined INSTALADOR_FX (
  echo  No hay Chrome, Edge ni Firefox y la memoria no trae el instalador de Firefox.
  echo  Internet Explorer no sirve para este sistema: instale Firefox ESR 115 o Chrome 109.
  goto navegador_listo
)
echo  Instalando Firefox ESR desde la memoria ^(sin preguntas^)...
"%INSTALADOR_FX%" /S
call :buscar_navegador
:navegador_listo
if not defined NAVEGADOR goto sin_navegador
echo  Navegador: %NAVEGADOR%
goto navegador_fin
:sin_navegador
echo  Sin navegador actual: el acceso directo abrira el navegador predeterminado.
:navegador_fin

if defined PRUEBA goto arrancar_prueba

rem --- 8. Arranque automatico, respaldo diario y firewall -----------------------
echo  [5/7] Registrando el arranque con Windows y el respaldo diario ^(6:00 p. m.^)...
schtasks /create /f /tn "%TAREAS% - servidor" /sc onstart /ru SYSTEM /rl HIGHEST /tr "\"%DESTINO%\iniciar.bat\"" >nul
schtasks /create /f /tn "%TAREAS% - respaldo diario" /sc daily /st 18:00 /ru SYSTEM /tr "\"%PY%\" \"%DESTINO%\manage.py\" respaldar" >nul
netsh advfirewall firewall delete rule name="%PRODUCTO%" >nul 2>&1
if not "%TAREAS%"=="%PRODUCTO%" netsh advfirewall firewall delete rule name="%TAREAS%" >nul 2>&1
netsh advfirewall firewall add rule name="%PRODUCTO%" dir=in action=allow protocol=TCP localport=%PUERTO% profile=private,domain >nul

rem --- 9. Accesos directos -----------------------------------------------------
echo  [6/7] Creando los accesos directos...
set "OBJETIVO=%NAVEGADOR%"
if not defined OBJETIVO set "OBJETIVO=%SystemRoot%\explorer.exe"
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$s = New-Object -ComObject WScript.Shell;" ^
  "foreach ($c in @([Environment]::GetFolderPath('CommonDesktopDirectory'), [Environment]::GetFolderPath('CommonPrograms'))) {" ^
  "  $ruta = Join-Path $c ($env:PRODUCTO + '.lnk'); $previo = Join-Path $c 'SGD Acervo.lnk';" ^
  "  if ((Test-Path -LiteralPath $previo) -and !(Test-Path -LiteralPath $ruta) -and $s.CreateShortcut($previo).Arguments -eq 'http://127.0.0.1:%PUERTO%/') { Rename-Item -LiteralPath $previo -NewName ($env:PRODUCTO + '.lnk') };" ^
  "  $l = $s.CreateShortcut($ruta); $l.TargetPath = $env:OBJETIVO;" ^
  "  $l.Arguments = 'http://127.0.0.1:%PUERTO%/'; $l.Description = $env:PRODUCTO; $l.Save() };" ^
  "$ruta = Join-Path $env:DESTINO ('Reiniciar ' + $env:PRODUCTO + '.lnk'); $previo = Join-Path $env:DESTINO 'Reiniciar SGD Acervo.lnk';" ^
  "if ((Test-Path -LiteralPath $previo) -and !(Test-Path -LiteralPath $ruta)) { Rename-Item -LiteralPath $previo -NewName ('Reiniciar ' + $env:PRODUCTO + '.lnk') };" ^
  "$r = $s.CreateShortcut($ruta);" ^
  "$r.TargetPath = (Join-Path $env:DESTINO 'scripts\reiniciar_servidor.bat'); $r.WorkingDirectory = $env:DESTINO; $r.Save()" >nul

rem --- 10. Arranque --------------------------------------------------------------
echo  [7/7] Iniciando el sistema...
schtasks /end /tn "%TAREAS% - servidor" >nul 2>&1
call :detener
schtasks /run /tn "%TAREAS% - servidor" >nul
"%PY%" "%DESTINO%\scripts\esperar_servidor.py" %PUERTO% /ingresar/ 90
echo.
echo  ------------------------------------------------------------
echo  Instalacion terminada ^(inicio %INICIO%, fin %TIME%^).
echo  En este equipo:     http://127.0.0.1:%PUERTO%/
echo  En la red local:    http://NOMBRE-O-IP-DEL-SERVIDOR:%PUERTO%/
echo  Diagnostico:        %DESTINO%\instancia\registros\
echo  Si es la primera vez, el navegador abre el asistente: cree alli la cuenta del
echo  desarrollador y despues, en Usuarios, la del administrador (archivista).
echo  ------------------------------------------------------------
if defined NAVEGADOR start "" "%NAVEGADOR%" "http://127.0.0.1:%PUERTO%/"
if not defined NAVEGADOR start "" "http://127.0.0.1:%PUERTO%/"
echo.
pause
exit /b 0

:arrancar_prueba
echo  [5/7] Modo prueba: se omiten tareas programadas, firewall y accesos directos.
echo  [6/7] Iniciando el servidor de prueba en el puerto %PUERTO%...
start "%PRODUCTO% (prueba)" /min "%PY%" "%DESTINO%\servidor.py" --host 127.0.0.1 --puerto %PUERTO%
echo  [7/7] Comprobando que el sistema responde...
"%PY%" "%DESTINO%\scripts\esperar_servidor.py" %PUERTO% /instalacion/ 90
if errorlevel 1 (
  echo  El servidor de prueba no respondio.
  exit /b 1
)
echo  Instalacion de prueba terminada ^(inicio %INICIO%, fin %TIME%^).
exit /b 0

rem --- Subrutinas ---------------------------------------------------------------
:buscar_navegador
set "NAVEGADOR="
if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" set "NAVEGADOR=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not defined NAVEGADOR if exist "%PF86%\Google\Chrome\Application\chrome.exe" set "NAVEGADOR=%PF86%\Google\Chrome\Application\chrome.exe"
if not defined NAVEGADOR if exist "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" set "NAVEGADOR=%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
if not defined NAVEGADOR if exist "%PF86%\Microsoft\Edge\Application\msedge.exe" set "NAVEGADOR=%PF86%\Microsoft\Edge\Application\msedge.exe"
if not defined NAVEGADOR if exist "%ProgramFiles%\Mozilla Firefox\firefox.exe" set "NAVEGADOR=%ProgramFiles%\Mozilla Firefox\firefox.exe"
if not defined NAVEGADOR if exist "%PF86%\Mozilla Firefox\firefox.exe" set "NAVEGADOR=%PF86%\Mozilla Firefox\firefox.exe"
exit /b 0

:detener
rem Detiene los procesos de Python que corren desde la carpeta de destino.
powershell -NoProfile -ExecutionPolicy Bypass -Command "$d = $env:DESTINO.TrimEnd('\') + '\'; Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' -and $_.ExecutablePath -and $_.ExecutablePath.StartsWith($d, [StringComparison]::OrdinalIgnoreCase) } | ForEach-Object { Invoke-CimMethod -InputObject $_ -MethodName Terminate | Out-Null }" >nul 2>&1
exit /b 0
