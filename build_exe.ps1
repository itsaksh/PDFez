# Builds the Windows app:  dist\PDFez\PDFez.exe   (the user then needs no Python)
param([string]$Python = ".\.venv\Scripts\python.exe")
$ErrorActionPreference = "Continue"   # PyInstaller prints progress on stderr; that is not an error
& $Python -m PyInstaller --noconfirm --clean --windowed --name PDFez --icon assets\pdfez.ico `
  --collect-all streamlit --collect-all pymupdf --collect-all pdf2docx --collect-all mammoth `
  --collect-all docx --exclude-module webview --exclude-module pythonnet --exclude-module clr_loader `
  --copy-metadata streamlit --copy-metadata pymupdf --copy-metadata pdf2docx `
  --add-data "app.py;." --add-data "pdfez;pdfez" --add-data ".streamlit;.streamlit" `
  pdfez_desktop.py
if ($LASTEXITCODE -ne 0 -or -not (Test-Path "dist\PDFez\PDFez.exe")) { throw "Build failed" }
Write-Host "Built: dist\PDFez\PDFez.exe"
