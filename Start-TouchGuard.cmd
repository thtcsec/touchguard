@echo off
setlocal
cd /d "%~dp0"
if not exist ".studio-env\Scripts\python.exe" (
    python -m venv .studio-env
    if errorlevel 1 goto fail
)
".studio-env\Scripts\python.exe" -c "import numpy,PIL" >nul 2>&1
if errorlevel 1 (
    ".studio-env\Scripts\python.exe" -m pip install -r requirements-studio.txt
    if errorlevel 1 goto fail
)
".studio-env\Scripts\python.exe" studio.py --open
if errorlevel 1 goto fail
exit /b 0
:fail
echo Install Python 3.11 or later and check the messages above.
pause
exit /b 1
