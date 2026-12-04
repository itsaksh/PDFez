# Builds the PDFez-Setup.exe installer (needs the app built first: build_exe.ps1, and Inno Setup 6).
$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
          "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Inno Setup 6 not found. Install it (free): winget install JRSoftware.InnoSetup" }
if (-not (Test-Path "dist\PDFez\PDFez.exe")) { throw "Run build_exe.ps1 first." }
$out = if ($env:PDFEZ_OUT) { $env:PDFEZ_OUT } else { Join-Path (Get-Location).Path "release" }   # set PDFEZ_OUT to a short path if your folder path is very long
$src = if ($env:PDFEZ_SRC) { $env:PDFEZ_SRC } else { (Resolve-Path "dist\PDFez").Path }   # short copy if paths are very long
& $iscc "/O$out" "/DSourceDir=$src" installer\pdfez.iss
if ($LASTEXITCODE -ne 0) { throw "Installer build failed" }
Write-Host "Built: $out\PDFez-Setup.exe"
