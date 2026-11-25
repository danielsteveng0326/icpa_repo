@echo off
rem Registra el SGD Acervo para que arranque solo al encender el servidor
rem y crea un respaldo diario a las 6:00 p. m. Ejecutar como Administrador.
cd /d "%~dp0.."
set RAIZ=%cd%
set PY=%RAIZ%\python\python.exe
if not exist "%PY%" set PY=python

schtasks /create /f /tn "SGD Acervo - servidor" /sc onstart /ru SYSTEM /rl HIGHEST ^
  /tr "\"%RAIZ%\iniciar.bat\""
schtasks /create /f /tn "SGD Acervo - respaldo diario" /sc daily /st 18:00 /ru SYSTEM ^
  /tr "\"%PY%\" \"%RAIZ%\manage.py\" respaldar"

echo.
echo  Listo. El sistema arrancara con Windows y se respaldara cada dia a las 6:00 p. m.
echo  Recuerde abrir el puerto 8000 en el firewall si se consultara desde otros equipos:
echo    netsh advfirewall firewall add rule name="SGD Acervo" dir=in action=allow protocol=TCP localport=8000 profile=private,domain
echo.
pause
