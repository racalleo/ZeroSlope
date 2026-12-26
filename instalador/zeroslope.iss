; ZeroSlope - instalador (Inno Setup 6). Lo compila instalador\construir.py (o ISCC.exe instalador\zeroslope.iss).
; Requiere: instalador\dist\ZeroSlope (PyInstaller, con la carpeta ayuda).
#define Version "1.0.0"

[Setup]
AppId={{6B3E1C52-7A4D-4F0B-9E27-5D81C3A0F946}
AppName=ZeroSlope
AppVersion={#Version}
AppVerName=ZeroSlope {#Version}
AppPublisher=COTA CERO INGENIERÍA
AppPublisherURL=https://github.com/racalleo/ZeroSlope
AppSupportURL=https://github.com/racalleo/ZeroSlope/issues
AppUpdatesURL=https://github.com/racalleo/ZeroSlope/releases
AppCopyright=© 2026 COTA CERO INGENIERÍA. Licencia MIT.
DefaultDirName={autopf}\ZeroSlope
DefaultGroupName=ZeroSlope
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=salida
OutputBaseFilename=Setup_ZeroSlope_{#Version}
SetupIconFile=..\taludes\gui\recursos\zeroslope.ico
UninstallDisplayIcon={app}\ZeroSlope.exe
UninstallDisplayName=ZeroSlope {#Version}
WizardStyle=modern
WizardImageFile=imagenes\asistente.bmp,imagenes\asistente_2x.bmp
WizardSmallImageFile=imagenes\asistente_chico.bmp,imagenes\asistente_chico_2x.bmp
LicenseFile=licencia.txt
InfoAfterFile=LEEME_INSTALACION.txt
Compression=lzma2/ultra64
SolidCompression=yes
VersionInfoVersion={#Version}
VersionInfoCompany=COTA CERO INGENIERÍA
VersionInfoProductName=ZeroSlope
VersionInfoDescription=Instalador de ZeroSlope - Estabilidad de taludes

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "escritorio"; Description: "Crear un acceso directo en el Escritorio"; GroupDescription: "Accesos directos:"

[Files]
Source: "dist\ZeroSlope\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\ZeroSlope"; Filename: "{app}\ZeroSlope.exe"
Name: "{group}\Desinstalar ZeroSlope"; Filename: "{uninstallexe}"
Name: "{autodesktop}\ZeroSlope"; Filename: "{app}\ZeroSlope.exe"; Tasks: escritorio

[Run]
Filename: "{app}\ZeroSlope.exe"; Description: "Abrir ZeroSlope"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{localappdata}\ZeroSlope"
