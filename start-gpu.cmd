@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Please create .venv and install requirements-gpu-cu129.txt first.
    pause
    exit /b 1
)
set PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True
set PYTHONUTF8=1
set "PADDLE_PDX_CACHE_HOME=%~dp0.cache\paddlex"
".venv\Scripts\python.exe" gui.py
if errorlevel 1 pause
