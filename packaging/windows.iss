#define AppName "OD PDF & E-Imza Studio"
#define AppVersion "5.1.0"
[Setup]
AppId={{5D53A78F-10AD-4DE0-AF34-6708CB930095}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Ömer DOĞU Bilişim Müh. Yazılım AI Danışmanlık Hizmetleri
AppPublisherURL=https://github.com/dogu-omer/PDF-Edit-Renable-Signture-and-Add-Delete-
DefaultDirName={localappdata}\Programs\OD-PDF-Studio
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\native-dist
OutputBaseFilename=OD-PDF-Studio-5.1.0-windows-x64-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
LicenseFile=..\LICENSE
UninstallDisplayIcon={app}\OD-PDF-Studio.exe
[Files]
Source: "..\native-build\OD-PDF-Studio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\OD PDF & E-Imza Studio"; Filename: "{app}\OD-PDF-Studio.exe"
[Run]
Filename: "{app}\OD-PDF-Studio.exe"; Description: "OD PDF & E-Imza Studio"; Flags: nowait postinstall skipifsilent
