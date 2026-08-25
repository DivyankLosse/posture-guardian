[Setup]
AppId={{C349D087-AB91-4475-8D63-6FCA2A979E31}}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
OutputDir=..\build\dist_installer
OutputBaseFilename=Align-Setup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
SetupIconFile=align.ico
UninstallDisplayIcon={app}\Align.exe

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "dist\Align\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\Align.exe"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\Align.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Align.exe"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
// Offer complete removal on uninstall. Each app deletes ONLY its own data
// folder: Poise and Align keep separate state precisely so that removing
// one cannot take the other's history with it. The shared legacy
// PostureGuardian folder is never touched by either uninstaller.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: String;
begin
  if CurUninstallStep = usUninstall then
  begin
    DataDir := ExpandConstant('{localappdata}\Align');
    if DirExists(DataDir) then
    begin
      if MsgBox('Remove Align completely?' + #13#10 + #13#10 +
                'This also deletes your practice history, streak, goal and programme progress stored in:' + #13#10 +
                DataDir + #13#10 + #13#10 +
                'Choose No to keep your data for a future reinstall.',
                mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      begin
        DelTree(DataDir, True, True, True);
      end;
    end;
  end;
end;
