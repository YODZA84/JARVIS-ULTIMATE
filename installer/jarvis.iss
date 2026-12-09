; Script Inno Setup : produit install.exe (et l'uninstaller unins000.exe est genere automatiquement).
; Compilation : iscc /DMyAppVersion=0.1.0 installer\jarvis.iss
#ifndef MyAppVersion
  #define MyAppVersion "0.1.0"
#endif

[Setup]
AppName=JARVIS ULTIMATE
AppVersion={#MyAppVersion}
AppPublisher=JARVIS-ULTIMATE
DefaultDirName={autopf}\JARVIS-ULTIMATE
DefaultGroupName=JARVIS ULTIMATE
OutputDir=..\Output
OutputBaseFilename=install
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=JARVIS ULTIMATE
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Files]
Source: "..\dist\JARVIS\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\JARVIS ULTIMATE"; Filename: "{app}\JARVIS.exe"
Name: "{group}\Desinstaller JARVIS ULTIMATE"; Filename: "{uninstallexe}"
Name: "{autodesktop}\JARVIS ULTIMATE"; Filename: "{app}\JARVIS.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Creer un raccourci sur le Bureau"; Flags: unchecked

[Run]
Filename: "{app}\JARVIS.exe"; Description: "Lancer JARVIS ULTIMATE"; Flags: nowait postinstall skipifsilent
