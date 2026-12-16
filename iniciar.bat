@echo off
rem Cantaro - arranque en Windows (Windows Server 2012 R2 en adelante)
chcp 65001 >nul
cd /d "%~dp0"
setlocal EnableExtensions
call "%~dp0scripts\nombre_producto.bat" solo-nombre
title %PRODUCTO%

rem 1) Python portable dentro de la carpeta (recomendado: python\python.exe)
if exist "%~dp0python\python.exe" (
  "%~dp0python\python.exe" servidor.py %*
  goto fin
)
rem 2) Python instalado en el sistema
where py >nul 2>nul && ( py -3 servidor.py %* & goto fin )
where python >nul 2>nul && ( python servidor.py %* & goto fin )

echo.
echo  No se encontro Python. Copie la carpeta "python" (Python 3.11 a 3.13, version
echo  "embeddable" de 64 bits) dentro de esta carpeta. Ver docs\05-instalacion.md
echo.
pause
:fin
