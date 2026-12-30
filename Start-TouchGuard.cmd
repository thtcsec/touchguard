@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH="
set "TG_SPARSH="
set "TG_DEVICE=cpu"
set "TG_MODELS="
set "REQ=requirements-studio.txt"
if exist "models\pack.json" (
    set "REQ=requirements-release.txt"
    set "TG_MODELS=%CD%\models"
    if not exist "models\sparsh.onnx" goto fail
) else (
    echo Source checkout: CPU baseline only. Download the Studio ZIP for all models.
)
if not exist ".studio-env\Scripts\python.exe" (
    python -m venv .studio-env
    if errorlevel 1 goto fail
)
".studio-env\Scripts\python.exe" -c "import numpy,PIL" >nul 2>&1
if errorlevel 1 goto install
if defined TG_MODELS (
    ".studio-env\Scripts\python.exe" -c "import onnxruntime,scipy,pandas,sklearn,yaml" >nul 2>&1
    if errorlevel 1 goto install
)
goto launch
:install
".studio-env\Scripts\python.exe" -m pip install -r "%REQ%"
if errorlevel 1 goto fail
:launch
".studio-env\Scripts\python.exe" studio.py --open
if errorlevel 1 goto fail
exit /b 0
:fail
echo Check Python 3.11, the extracted files and the messages above.
pause
exit /b 1
