@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not defined VSE_PYTHON_EXE if exist "runtime\python.exe" set "VSE_PYTHON_EXE=%~dp0runtime\python.exe"
if not defined VSE_PYTHON_EXE if exist ".venv\Scripts\python.exe" set "VSE_PYTHON_EXE=%~dp0.venv\Scripts\python.exe"
if not defined VSE_PYTHON_EXE if exist "%LOCALAPPDATA%\VideoSubtitleExtractor-Raymond\config\runtime-path.txt" set /p VSE_PYTHON_EXE=<"%LOCALAPPDATA%\VideoSubtitleExtractor-Raymond\config\runtime-path.txt"
if not defined VSE_PYTHON_EXE (
    echo Please select an existing recognition environment in the Core application first.
    pause
    exit /b 1
)
set PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True
set PYTHONUTF8=1
set "PADDLE_PDX_CACHE_HOME=%~dp0.cache\paddlex"
"%VSE_PYTHON_EXE%" gui.py
if errorlevel 1 pause
