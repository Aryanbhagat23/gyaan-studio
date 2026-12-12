@echo off
cd /d "%~dp0"
if not exist venv (
  python -m venv venv || (echo Install Python 3.10+ from python.org first. & pause & exit /b 1)
  venv\Scripts\python setup.py || (pause & exit /b 1)
)
venv\Scripts\python app.py
pause
