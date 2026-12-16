@echo off
rem El archivo debe ser ASCII incluso en Windows Server 2012 R2.
set "PRODUCTO=Cantaro"
for /f "delims=" %%N in ('powershell -NoProfile -Command "[Console]::WriteLine('C'+[char]225+'ntaro')"') do set "PRODUCTO=%%N"
set "TAREAS=%PRODUCTO%"
rem En las actualizaciones, reutilizar las tareas registradas para no duplicarlas.
if /i "%~1"=="solo-nombre" exit /b 0
schtasks /query /tn "SGD Acervo - servidor" >nul 2>&1
if not errorlevel 1 set "TAREAS=SGD Acervo"
exit /b 0
