@echo off
REM Installe JARVIS ULTIMATE en mode développement (Python 3.10+ requis).
cd /d "%~dp0.."
python -m venv .venv || goto :err
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt || goto :err
if not exist .env copy .env.example .env >nul
echo.
echo Installation terminee. Lancez scripts\run.bat
pause
exit /b 0
:err
echo Une erreur est survenue. Verifiez que Python 3.10 ou plus est installe.
pause
exit /b 1
