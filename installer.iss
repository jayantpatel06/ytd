; installer.iss — Inno Setup Script for YouTube Downloader
; Generates: ytd-setup.exe (traditional Windows Setup Wizard)

#define MyAppName "YouTube Downloader"
#define MyAppVersion "1.0.13"
#define MyAppPublisher "YTD"
#define MyAppURL "https://github.com/jayantpatel06/ytd"
#define MyAppExeName "ytd.exe"

[Setup]
AppId={{C8E32D56-8A34-4A82-9B56-F170E3A25A99}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={localappdata}\Programs\YTD
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=ytd-setup
SetupIconFile=assets\ytd_icon.ico
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ChangesEnvironment=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "addtopath"; Description: "Add 'ytd' to PATH (so you can use it in terminal)"; GroupDescription: "System Integration"

[Files]
Source: "build\installed\ytd\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "build\installed\ytd\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "assets\ytd_icon.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\ytd_icon.ico"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\ytd_icon.ico"; Tasks: desktopicon

[Code]
var
  LegacyPath: Boolean;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  { Identify the old script's per-user layout before Setup creates any files. }
  LegacyPath :=
    (CompareText(ExpandConstant('{app}'), ExpandConstant('{localappdata}\Programs\YTD')) = 0) and
    FileExists(ExpandConstant('{app}\{#MyAppExeName}')) and
    not FileExists(ExpandConstant('{app}\unins000.exe')) and
    (FileExists(ExpandConstant('{userprograms}\{#MyAppName}.lnk')) or
     FileExists(ExpandConstant('{userdesktop}\{#MyAppName}.lnk')));
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  UserPath, AppDir: string;
begin
  if CurStep <> ssPostInstall then exit;
  AppDir := ExpandConstant('{app}');
  UserPath := '';
  if RegValueExists(HKCU, 'Environment', 'Path') and
     not RegQueryStringValue(HKCU, 'Environment', 'Path', UserPath) then exit;
  if Pos(';' + Uppercase(AppDir) + ';', ';' + Uppercase(UserPath) + ';') = 0 then begin
    if not WizardIsTaskSelected('addtopath') then exit;
    if (UserPath <> '') and (Copy(UserPath, Length(UserPath), 1) <> ';') then
      UserPath := UserPath + ';';
    if RegWriteExpandStringValue(HKCU, 'Environment', 'Path', UserPath + AppDir) then
      RegWriteStringValue(HKCU, 'Software\YTD', 'AddedPath', AppDir);
  end else if LegacyPath then
    RegWriteStringValue(HKCU, 'Software\YTD', 'AddedPath', AppDir);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  UserPath, AppDir: string;
  Entry: Integer;
begin
  if CurUninstallStep <> usPostUninstall then exit;
  if not RegQueryStringValue(HKCU, 'Software\YTD', 'AddedPath', AppDir) then exit;
  if CompareText(AppDir, ExpandConstant('{app}')) <> 0 then exit;
  if RegQueryStringValue(HKCU, 'Environment', 'Path', UserPath) then begin
    UserPath := ';' + UserPath + ';';
    Entry := Pos(';' + Uppercase(AppDir) + ';', Uppercase(UserPath));
    if Entry > 0 then begin
      Delete(UserPath, Entry, Length(AppDir) + 1);
      if Length(UserPath) <= 2 then
        RegDeleteValue(HKCU, 'Environment', 'Path')
      else
        RegWriteExpandStringValue(HKCU, 'Environment', 'Path', Copy(UserPath, 2, Length(UserPath) - 2));
    end;
  end;
  RegDeleteValue(HKCU, 'Software\YTD', 'AddedPath');
  RegDeleteKeyIfEmpty(HKCU, 'Software\YTD');
end;

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
