[Setup]
AppName=OpenShorts Studio
AppVersion=1.0.0
DefaultDirName={autopf}\OpenShorts Studio
DefaultGroupName=OpenShorts Studio
OutputDir=E:\Tuhin sir PHP project\Project Done\ai-clip-generator\Release
OutputBaseFilename=OpenShorts_Studio_Setup_v1.0
Compression=lzma2/ultra64
SolidCompression=yes
PrivilegesRequired=lowest
DisableProgramGroupPage=yes

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "E:\Tuhin sir PHP project\Project Done\ai-clip-generator\dist\OpenShorts Studio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\OpenShorts Studio"; Filename: "{app}\OpenShorts Studio.exe"
Name: "{autodesktop}\OpenShorts Studio"; Filename: "{app}\OpenShorts Studio.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\OpenShorts Studio.exe"; Description: "{cm:LaunchProgram,OpenShorts Studio}"; Flags: nowait postinstall skipifsilent
