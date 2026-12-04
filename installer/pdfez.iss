; Inno Setup script - builds release\PDFez-Setup.exe (a normal Windows installer).
; Installs for the current user (no admin needed), adds Start-menu + Desktop shortcuts and an uninstaller.
#define AppVersion "1.1.0"
#ifndef SourceDir
  #define SourceDir "..\dist\PDFez"
#endif
[Setup]
AppId={{74A3B2FC-1D5D-4D8F-9EE1-862866FBC650}
AppName=PDFez
AppVersion={#AppVersion}
AppPublisher=PDFez
DefaultDirName={autopf}\PDFez
DefaultGroupName=PDFez
DisableProgramGroupPage=yes
OutputDir=..\release
OutputBaseFilename=PDFez-Setup
SetupIconFile=..\assets\pdfez.ico
UninstallDisplayIcon={app}\PDFez.exe
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: "desktopicon"; Description: "Create a &Desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\PDFez"; Filename: "{app}\PDFez.exe"
Name: "{autodesktop}\PDFez"; Filename: "{app}\PDFez.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\PDFez.exe"; Description: "Launch PDFez"; Flags: nowait postinstall skipifsilent
