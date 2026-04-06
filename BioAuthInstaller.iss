; Inno Setup script for BioAuth Desktop

#define MyAppName "BioAuth Desktop"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Mohammed Al-akhras"
#define MyAppURL "https://github.com/alakhrs543-maker/BioAuth"
#define MyAppExeName "BioAuth.exe"

[Setup]
AppId={{0FDEB57A-7D51-4F55-9AF8-5A8A53D8E622}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\BioAuth Desktop
DefaultGroupName=BioAuth Desktop
AllowNoIcons=yes
LicenseFile=EULA.txt
InfoBeforeFile=
InfoAfterFile=
OutputDir=installer
OutputBaseFilename=BioAuthDesktopSetup_{#MyAppVersion}
SetupIconFile=bioauth.ico
Compression=lzma
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\{#MyAppExeName}
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "dist\BioAuth\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "EULA.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "PRIVACY_POLICY.md"; DestDir: "{app}"; Flags: ignoreversion

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "BioAuthDesktop"; Flags: uninsdeletevalue

[Icons]
Name: "{group}\BioAuth Desktop"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall BioAuth Desktop"; Filename: "{uninstallexe}"
Name: "{autodesktop}\BioAuth Desktop"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,BioAuth Desktop}"; Flags: nowait postinstall skipifsilent
