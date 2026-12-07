@echo off
chcp 65001 > nul
title Zelda — Asistente de Escritorio IA

echo =======================================================
echo          🧝 ZELDA — ASISTENTE DE ESCRITORIO
echo =======================================================
echo.

cd /d "%~dp0"

:: 1. Verificar / Iniciar Ollama
echo [1/3] Verificando motor de IA local (Ollama)...
curl -s http://localhost:11434/api/tags > nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [*] Iniciando servidor local de Ollama...
    start /b "" ollama serve > nul 2>&1
    timeout /t 2 > nul
) else (
    echo [OK] Ollama activo en http://localhost:11434
)

:: 2. Iniciar Backend FastAPI
echo.
echo [2/3] Iniciando backend FastAPI (Whisper, SAPI5, Memoria)...
cd backend
start /b "" .\venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
cd ..
timeout /t 2 > nul

:: 3. Iniciar Frontend y Shell Desktop de Electron
echo.
echo [3/3] Lanzando Zelda Desktop Overlay (Avatar transparente)...
cd frontend
start /b "" npm.cmd run dev
timeout /t 3 > nul
npm.cmd run desktop
cd ..

echo.
echo =======================================================
echo  Zelda Desktop finalizado.
echo =======================================================
