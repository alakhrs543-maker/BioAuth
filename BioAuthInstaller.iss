; Inno Setup script for BioAuth Desktop

#define MyAppName "BioAuth Desktop"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "BioAuth"
#define MyAppURL "https://example.com"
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
LicenseFile=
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

[Icons]
Name: "{group}\BioAuth Desktop"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall BioAuth Desktop"; Filename: "{uninstallexe}"
Name: "{autodesktop}\BioAuth Desktop"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,BioAuth Desktop}"; Flags: nowait postinstall skipifsilent
