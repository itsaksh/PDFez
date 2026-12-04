@echo off
REM Quick start without building an .exe: sets up on first run, then opens PDFez.
setlocal
cd /d "%~dp0"
where python >nul 2>nul || ( echo Install Python 3.12 from https://www.python.org/downloads/ first. & pause & exit /b 1 )
if not exist .venv\Scripts\python.exe (
  python -m venv .venv
  .venv\Scripts\python -m pip install --quiet --upgrade pip
  .venv\Scripts\python -m pip install --quiet -r requirements.txt
)
start "" .venv\Scripts\pythonw.exe pdfez_desktop.py
