; Inno Setup script for Euterpes. Built by packaging/build.ps1.
#define AppName "Euterpes"
#define AppVersion GetEnv("EUTERPES_VERSION")
#if AppVersion == ""
  #error Build with packaging/build.ps1, which sets EUTERPES_VERSION.
#endif
#define AppPublisher "Euterpes contributors"
#define AppURL "https://dutrairs.github.io/Euterpes/"
#define AppExeName "Euterpes.exe"
#define SoundfontURL "https://raw.githubusercontent.com/ad-si/GeneralUser/master/GeneralUser.sf2"
#define SoundfontName "GeneralUser.sf2"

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
ShowLanguageDialog=yes
LanguageDetectionMethod=uilanguage

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "japanese"; MessagesFile: "compiler:Languages\Japanese.isl"
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "associate"; Description: "Associate .ly score files with {#AppName}"; GroupDescription: "File associations:"
Name: "soundfont"; Description: "Download a high-quality soundfont (about 30 MB) so the music and the tuner sound like real instruments"; GroupDescription: "Sound:"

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
  DataForm := CreateCustomForm(ScaleX(420), ScaleY(190), True, True);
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

{ Whether the soundfont download was asked: the task checkbox, or /DOWNLOADSOUNDFONT. }
function DownloadSoundfontAsked(): Boolean;
var
  I: Integer;
begin
  Result := WizardIsTaskSelected('soundfont');
  for I := 1 to ParamCount do
    if CompareText(ParamStr(I), '/DOWNLOADSOUNDFONT') = 0 then
      Result := True;
end;

{ Download the chosen soundfont into the program's own copies folder, and point the
  preferences at it: sound/soundfont, sound/playbackPreset and sound/tunerPreset. }
procedure DownloadSoundfont();
var
  Url, FileName, TargetFolder, TargetPath, BankProgram: String;
begin
  Url := '{#SoundfontURL}';
  FileName := '{#SoundfontName}';
  TargetFolder := ExpandConstant('{localappdata}\{#AppName}\Soundfonts');
  TargetPath := TargetFolder + '\' + FileName;
  if not ForceDirectories(TargetFolder) then
  begin
    Log('Could not create the Soundfonts folder: ' + TargetFolder);
    Exit;
  end;
  try
    DownloadTemporaryFile(Url, FileName, '', nil);
  except
    Log('The soundfont could not be downloaded from ' + Url);
    Exit;
  end;
  if not CopyFile(ExpandConstant('{tmp}\' + FileName), TargetPath, False) then
  begin
    Log('The soundfont could not be saved to ' + TargetPath);
    Exit;
  end;
  { Bank 0, program 0 is the Acoustic Grand Piano in every General MIDI soundfont. }
  BankProgram := '0:0';
  RegWriteStringValue(HKCU, SettingsKey + '\Euterpes', 'sound\soundfont', TargetPath);
  RegWriteStringValue(HKCU, SettingsKey + '\Euterpes', 'sound\playbackPreset', BankProgram);
  RegWriteStringValue(HKCU, SettingsKey + '\Euterpes', 'sound\tunerPreset', BankProgram);
  Log('The soundfont was saved to ' + TargetPath + ' and chosen in the preferences.');
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    if DownloadSoundfontAsked() then
      DownloadSoundfont();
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
