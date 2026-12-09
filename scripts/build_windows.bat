@echo off
REM Compile JARVIS.exe en local (PyInstaller). Resultat : dist\JARVIS\JARVIS.exe
cd /d "%~dp0.."
call .venv\Scripts\activate.bat
pip install -r requirements-dev.txt || exit /b 1
pyinstaller --noconfirm --windowed --name JARVIS --add-data "ui;ui" main.py || exit /b 1
echo.
echo Termine : dist\JARVIS\JARVIS.exe
pause
