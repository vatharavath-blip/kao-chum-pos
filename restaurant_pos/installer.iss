[Setup]
AppName=Restaurant POS
AppVersion=1.0.1
DefaultDirName={pf}\Restaurant POS
DefaultGroupName=Restaurant POS
OutputDir=.
OutputBaseFilename=setup
Compression=lzma
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=admin
SetupIconFile=..\icon.ico

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "dist\RestaurantPOS\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Dirs]
Name: "{app}\database"; Permissions: users-modify
Name: "{app}\receipts"; Permissions: users-modify
Name: "{app}\reports"; Permissions: users-modify

[Icons]
Name: "{group}\Restaurant POS"; Filename: "{app}\RestaurantPOS.exe"
Name: "{commondesktop}\Restaurant POS"; Filename: "{app}\RestaurantPOS.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\RestaurantPOS.exe"; Description: "{cm:LaunchProgram,Restaurant POS}"; Flags: nowait postinstall skipifsilent
