@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Preparando el entorno por primera vez...
  python -m venv .venv || goto error
  .venv\Scripts\python -m pip install --upgrade pip
  .venv\Scripts\python -m pip install -r requirements.txt || goto error
)
.venv\Scripts\python -m streamlit run app/inicio.py
goto fin
:error
echo.
echo No se pudo preparar el entorno. Revisa que Python 3.11 a 3.13 este instalado y en el PATH.
:fin
pause
