@echo off
REM One-click setup for PDFez on Windows: installs what it needs, builds PDFez.exe,
REM and puts a PDFez shortcut on your Desktop.  Needs Python 3.10-3.13 (3.12 recommended).
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python is not installed. Get Python 3.12 from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" in the installer, then run this file again.
  pause
  exit /b 1
)
echo [1/4] Creating private Python environment...
if not exist .venv\Scripts\python.exe python -m venv .venv
echo [2/4] Installing PDFez requirements (a few minutes the first time)...
.venv\Scripts\python -m pip install --quiet --upgrade pip
.venv\Scripts\python -m pip install --quiet -r requirements.txt pyinstaller
if errorlevel 1 ( echo Install failed. & pause & exit /b 1 )
echo [3/4] Building PDFez.exe (about 5 minutes)...
powershell -NoProfile -ExecutionPolicy Bypass -File build_exe.ps1
if errorlevel 1 ( echo Build failed. & pause & exit /b 1 )
echo [4/4] Creating Desktop shortcut...
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\PDFez.lnk'); $s.TargetPath='%~dp0dist\PDFez\PDFez.exe'; $s.WorkingDirectory='%~dp0dist\PDFez'; $s.IconLocation='%~dp0dist\PDFez\PDFez.exe'; $s.Save()"
echo.
echo Done! Double-click "PDFez" on your Desktop to start.
start "" "%~dp0dist\PDFez\PDFez.exe"
pause
