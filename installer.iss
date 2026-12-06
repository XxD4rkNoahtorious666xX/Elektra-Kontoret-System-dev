#define MyAppName "Kontoret Server"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Elektra"
#define MyAppExeName "Kontoret Server.exe"

[Setup]
AppId=Elektra.KontoretServer
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}

DefaultDirName={autopf}\Elektra\{#MyAppName}
DefaultGroupName={#MyAppName}

OutputDir=installer
OutputBaseFilename=Kontoret_Server_Setup

SetupIconFile=ElektraLogo-01.ico
UninstallDisplayIcon={app}\{#MyAppExeName}

VersionInfoVersion=1.0.0.0
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription=Kontoret Server Installer
VersionInfoProductName={#MyAppName}

Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin

[Languages]
Name: "norwegian"; MessagesFile: "compiler:Languages\Norwegian.isl"

[Tasks]
Name: "desktopicon"; Description: "Opprett snarvei på skrivebordet"

[Files]
Source: "dist\Kontoret Server.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Start {#MyAppName}"; Flags: nowait postinstall skipifsilent