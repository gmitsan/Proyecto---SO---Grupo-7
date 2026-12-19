@echo off
title Simulador de Planificacion de CPU - Grupo 7
echo ============================================
echo   Iniciando Simulador de Planificacion CPU
echo ============================================
echo.

REM Verifica si el entorno virtual .venv existe; si no, lo crea e instala dependencias
if not exist ".venv\Scripts\python.exe" (
    echo [1/2] Creando entorno virtual .venv...
    py -3.12 -m venv .venv
    if errorlevel 1 (
        python -m venv .venv
    )
    echo [2/2] Instalando librerias desde requirements.txt...
    .venv\Scripts\pip.exe install -r requirements.txt
)

REM Ejecuta la aplicacion usando el Python del entorno virtual
echo Abriendo el simulador...
.venv\Scripts\python.exe main.py

echo.
pause
