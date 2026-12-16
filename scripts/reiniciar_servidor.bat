@echo off
rem Cantaro - reiniciar el servidor (acceso directo "Reiniciar Cantaro").
rem   reiniciar_servidor.bat              detiene y vuelve a iniciar el sistema
rem   reiniciar_servidor.bat /detener     solo lo detiene
rem   reiniciar_servidor.bat /sin-pausa   reinicia sin esperar una tecla al final
rem Pide permisos de administrador si no los tiene.
setlocal EnableExtensions
net session >nul 2>&1
if errorlevel 1 (
  if "%~1"=="" (powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs") else (powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList '%~1' -Verb RunAs")
  exit /b 0
)
cd /d "%~dp0.."
call "%~dp0nombre_producto.bat"
set "DESTINO=%cd%"
schtasks /end /tn "%TAREAS% - servidor" >nul 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -Command "$d = $env:DESTINO.TrimEnd('\') + '\'; Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'python.exe' -and $_.ExecutablePath -and $_.ExecutablePath.StartsWith($d, [StringComparison]::OrdinalIgnoreCase) } | ForEach-Object { Invoke-CimMethod -InputObject $_ -MethodName Terminate | Out-Null }" >nul 2>&1
if /i "%~1"=="/detener" (
  echo  %PRODUCTO% detenido.
  goto fin
)
schtasks /run /tn "%TAREAS% - servidor" >nul 2>&1
if errorlevel 1 (
  echo  No existe la tarea "%TAREAS% - servidor". Ejecute INSTALAR.bat como administrador.
  goto fin
)
echo  %PRODUCTO% reiniciado. En unos segundos responde en http://127.0.0.1:8000/
:fin
if /i not "%~1"=="/sin-pausa" pause
exit /b 0
