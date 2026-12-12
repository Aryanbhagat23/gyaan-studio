@echo off
cd /d "%~dp0"
if not exist venv (
  py -3.13 -m venv venv 2>nul || python -m venv venv || (echo Install Python 3.13 from python.org first. & pause & exit /b 1)
  venv\Scripts\python setup.py || (pause & exit /b 1)
)
venv\Scripts\python app.py
pause
