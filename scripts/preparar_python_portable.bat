@echo off
rem Ajusta el Python portable (embeddable) para que encuentre el sistema y vendor\.
rem Ejecutar una sola vez, despues de descomprimir Python en la carpeta "python".
cd /d "%~dp0.."
if not exist "python\python.exe" (
  echo No se encontro python\python.exe. Descomprima alli el paquete "embeddable" de Python.
  pause
  exit /b 1
)
for %%f in (python\python3*._pth) do (
  findstr /x /c:".." "%%f" >nul || (echo ..>>"%%f")
  findstr /x /c:"..\vendor" "%%f" >nul || (echo ..\vendor>>"%%f")
  echo Ajustado: %%f
)
python\python.exe -c "import sqlite3, sys; print('Python', sys.version.split()[0], '- SQLite', sqlite3.sqlite_version)"
python\python.exe -c "import django, waitress, openpyxl, serial; print('Dependencias: OK')"
pause
