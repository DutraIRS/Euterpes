; Inno Setup script for Euterpes. Built by packaging/build.ps1.
#define AppName "Euterpes"
#define AppVersion GetEnv("EUTERPES_VERSION")
#if AppVersion == ""
  #error Build with packaging/build.ps1, which sets EUTERPES_VERSION.
#endif
#define AppPublisher "Euterpes contributors"
#define AppURL "https://dutrairs.github.io/Euterpes/"
#define AppExeName "Euterpes.exe"

[Setup]
AppId={{8D40A28E-6C73-4E5C-A74E-9F4A6D885C10}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}issues/
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=Euterpes-Setup
SetupIconFile=..\euterpes\resources\icon.ico
UninstallDisplayIcon={app}\{#AppExeName}
Compression=lzma
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "associate"; Description: "Associate .ly score files with {#AppName}"; GroupDescription: "File associations:"

[Files]
Source: "..\dist\Euterpes\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Classes\.ly"; ValueType: string; ValueName: ""; ValueData: "Euterpes.Score"; Flags: uninsdeletevalue; Tasks: associate
Root: HKCU; Subkey: "Software\Classes\Euterpes.Score"; ValueType: string; ValueName: ""; ValueData: "Euterpes score"; Flags: uninsdeletekey; Tasks: associate
Root: HKCU; Subkey: "Software\Classes\Euterpes.Score\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#AppExeName},0"; Tasks: associate
Root: HKCU; Subkey: "Software\Classes\Euterpes.Score\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#AppExeName}"" ""%1"""; Tasks: associate

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[Code]
const
  SettingsKey = 'Software\Euterpes';
  LibraryKey = 'Software\Euterpes\Euterpes\library';

{ The library folder chosen in Euterpes, or an empty string. }
function LibraryFolder(): String;
begin
  if not RegQueryStringValue(HKCU, LibraryKey, 'path', Result) then
    Result := '';
end;

{ Whether a silent uninstall was asked to delete the data too: /DELETEDATA. }
function DeleteDataAsked(): Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 1 to ParamCount do
    if CompareText(ParamStr(I), '/DELETEDATA') = 0 then
      Result := True;
end;

{ The library, the settings, the logs and the caches. Scores saved elsewhere are kept. }
procedure DeleteData(LibraryPath: String);
begin
  if (LibraryPath <> '') and DirExists(LibraryPath) then
    DelTree(LibraryPath, True, True, True);
  DelTree(ExpandConstant('{localappdata}\{#AppName}'), True, True, True);
  RegDeleteKeyIncludingSubkeys(HKCU, SettingsKey);
end;

function AskToDeleteData(LibraryPath: String): Boolean;
var
  Question: String;
begin
  Question := 'Also delete your Euterpes library and all of Euterpes'' data?' + #13#10#13#10;
  if LibraryPath <> '' then
    Question := Question + 'The library, with every piece in it:' + #13#10 + LibraryPath
      + #13#10#13#10;
  Question := Question + 'The settings, logs and caches go too. Scores you saved anywhere else '
    + 'are kept. Choose No to keep everything, for example to install Euterpes again.';
  Result := MsgBox(Question, mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  LibraryPath: String;
begin
  if CurUninstallStep <> usPostUninstall then
    Exit;
  LibraryPath := LibraryFolder();
  if UninstallSilent() then
  begin
    if DeleteDataAsked() then
      DeleteData(LibraryPath);
  end
  else if AskToDeleteData(LibraryPath) then
    DeleteData(LibraryPath);
end;
