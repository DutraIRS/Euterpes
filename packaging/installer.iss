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

var
  DataForm: TSetupForm;
  DeleteDataCheck: TNewCheckbox;

procedure CreateDataForm();
var
  Label1: TLabel;
  Label2: TLabel;
  Top: Integer;
begin
  DataForm := CreateCustomForm();
  DataForm.Caption := 'Euterpes data';
  DataForm.ClientWidth := ScaleX(420);
  DataForm.ClientHeight := ScaleY(190);
  DataForm.Position := poScreenCenter;
  Label1 := TLabel.Create(DataForm);
  Label1.Parent := DataForm;
  Label1.Left := ScaleX(16);
  Label1.Top := ScaleY(14);
  Label1.Caption := 'Your Euterpes library and all of Euterpes'' data can be deleted too.';
  Label1.Autosize := True;
  Top := Label1.Top + Label1.Height + ScaleY(12);
  if LibraryFolder() <> '' then
  begin
    Label2 := TLabel.Create(DataForm);
    Label2.Parent := DataForm;
    Label2.Left := Label1.Left;
    Label2.Top := Top;
    Label2.Caption := 'The library, with every piece in it: ' + LibraryFolder();
    Label2.Autosize := True;
    Top := Label2.Top + Label2.Height + ScaleY(10);
  end;
  DeleteDataCheck := TNewCheckbox.Create(DataForm);
  DeleteDataCheck.Parent := DataForm;
  DeleteDataCheck.Left := Label1.Left;
  DeleteDataCheck.Top := Top;
  DeleteDataCheck.Width := DataForm.ClientWidth - ScaleX(32);
  DeleteDataCheck.Caption := 'Delete the library, the settings, the logs and the caches';
  DeleteDataCheck.Checked := False;  { the default keeps everything }
  Label2 := TLabel.Create(DataForm);
  Label2.Parent := DataForm;
  Label2.Left := Label1.Left;
  Label2.Top := DeleteDataCheck.Top + ScaleY(28);
  Label2.Width := DataForm.ClientWidth - ScaleX(32);
  Label2.Wordwrap := True;
  Label2.Caption := 'Scores you saved anywhere else are kept. Leave the box unticked to keep ' +
    'everything, for example to install Euterpes again.';
  Label2.Autosize := True;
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
  else
  begin
    CreateDataForm();
    DataForm.ActiveControl := DeleteDataCheck;
    DataForm.ShowModal();
    if DeleteDataCheck.Checked then
      DeleteData(LibraryPath);
    DataForm.Free();
  end;
end;
