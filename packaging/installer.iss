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
  SoundChoice: Integer;
  SoundRadios: array of TNewRadioButton;
  SoundfontNames, SoundfontSizes, SoundfontURLs: array of String;

{ The soundfonts the installer can fetch. A choice must have a verified URL; the
  downloader refuses anything else, so a dead link can never ship as an option.
  Adding a tier later is one line here: name, size, URL. }
procedure FillSoundfontChoices();
begin
  SetArrayLength(SoundfontNames, 1);
  SetArrayLength(SoundfontSizes, 1);
  SetArrayLength(SoundfontURLs, 1);
  SoundfontNames[0] := 'GeneralUser GS';
  SoundfontSizes[0] := 'about 30 MB';
  SoundfontURLs[0] :=
    'https://raw.githubusercontent.com/ad-si/GeneralUser/master/GeneralUser.sf2';
end;

procedure CreateDataForm();
var
  Label1: TLabel;
  Label2: TLabel;
  OkButton: TNewButton;
  CancelButton: TNewButton;
  Top: Integer;
begin
  DataForm := CreateCustomForm(ScaleX(420), ScaleY(240), True, True);
  DataForm.Caption := 'Euterpes data';
  DataForm.ClientWidth := ScaleX(420);
  DataForm.ClientHeight := ScaleY(240);
  DataForm.Position := poScreenCenter;
  Label1 := TLabel.Create(DataForm);
  Label1.Parent := DataForm;
  Label1.Left := ScaleX(16);
  Label1.Top := ScaleY(14);
  Label1.Width := DataForm.ClientWidth - ScaleX(32);
  Label1.Autosize := False;
  Label1.Wordwrap := True;
  Label1.Caption := 'Your Euterpes library and all of Euterpes'' data can be deleted too.';
  Top := Label1.Top + ScaleY(34);
  if LibraryFolder() <> '' then
  begin
    Label2 := TLabel.Create(DataForm);
    Label2.Parent := DataForm;
    Label2.Left := Label1.Left;
    Label2.Top := Top;
    Label2.Width := DataForm.ClientWidth - ScaleX(32);
    Label2.Autosize := False;
    Label2.Wordwrap := True;
    Label2.Height := ScaleY(48);
    Label2.Caption := 'The library, with every piece in it: ' + LibraryFolder();
    Top := Top + ScaleY(56);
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
  Label2.Height := ScaleY(56);
  Label2.Autosize := False;
  Label2.Wordwrap := True;
  Label2.Caption := 'Scores you saved anywhere else are kept. Leave the box unticked to keep ' +
    'everything, for example to install Euterpes again.';
  OkButton := TNewButton.Create(DataForm);
  OkButton.Parent := DataForm;
  OkButton.Left := DataForm.ClientWidth - ScaleX(176);
  OkButton.Top := DataForm.ClientHeight - ScaleY(36);
  OkButton.Width := ScaleX(75);
  OkButton.Height := ScaleY(24);
  OkButton.Caption := 'OK';
  OkButton.ModalResult := mrOk;
  CancelButton := TNewButton.Create(DataForm);
  CancelButton.Parent := DataForm;
  CancelButton.Left := DataForm.ClientWidth - ScaleX(92);
  CancelButton.Top := OkButton.Top;
  CancelButton.Width := OkButton.Width;
  CancelButton.Height := OkButton.Height;
  CancelButton.Caption := 'Cancel';
  CancelButton.ModalResult := mrCancel;
  CancelButton.Cancel := True;
end;

{ Whether the soundfont download was asked: /DOWNLOADSOUNDFONT, or the sound page. }
function DownloadSoundfontAsked(): Boolean;
var
  I: Integer;
begin
  Result := (SoundChoice >= 0) and (SoundChoice < GetArrayLength(SoundfontNames));
  for I := 1 to ParamCount do
    if CompareText(ParamStr(I), '/DOWNLOADSOUNDFONT') = 0 then
      Result := True;
end;

{ The chosen soundfont's URL, or an empty string for none or unknown. }
function ChosenSoundfontURL(): String;
begin
  Result := '';
  if (SoundChoice >= 0) and (SoundChoice < GetArrayLength(SoundfontURLs)) then
    Result := SoundfontURLs[SoundChoice];
end;

{ Download the chosen soundfont into the program's own copies folder, and point the
  preferences at it: sound/soundfont, sound/playbackPreset and sound/tunerPreset. }
procedure DownloadSoundfont();
var
  Url, FileName, TargetFolder, TargetPath, BankProgram: String;
begin
  Url := ChosenSoundfontURL();
  if Url = '' then
    Exit;
  FileName := 'GeneralUser.sf2';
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

{ The page that asks which sound, if any, to download. Radios come from the
  SoundfontNames array; one more radio at the end is the built-in pure tones. }
procedure CreateSoundPage();
var
  Page: TWizardPage;
  Intro: TNewStaticText;
  I, Count: Integer;
begin
  SoundChoice := 0;  { the recommended soundfont, unless the user picks otherwise }
  Page := CreateCustomPage(wpSelectTasks, 'Sound', 'Choose how the music and the tuner sound.');
  Intro := TNewStaticText.Create(Page);
  Intro.Parent := Page.Surface;
  Intro.Left := ScaleX(8);
  Intro.Top := ScaleY(8);
  Intro.Width := Page.SurfaceWidth - ScaleX(16);
  Intro.Height := ScaleY(56);
  Intro.Wordwrap := True;
  Intro.Caption :=
    'Euterpes plays pure tones by itself. A soundfont gives it real instruments, and gives ' +
    'the tuner its tone. You can add or change soundfonts later under Options ▸ Sound.';
  Count := GetArrayLength(SoundfontNames) + 1;
  SetArrayLength(SoundRadios, Count);
  for I := 0 to Count - 1 do
  begin
    SoundRadios[I] := TNewRadioButton.Create(Page);
    SoundRadios[I].Parent := Page.Surface;
    SoundRadios[I].Left := ScaleX(16);
    SoundRadios[I].Top := ScaleY(72 + I * 44);
    SoundRadios[I].Width := Page.SurfaceWidth - ScaleX(32);
    if I < GetArrayLength(SoundfontNames) then
      SoundRadios[I].Caption := SoundfontNames[I] +
        '  (' + SoundfontSizes[I] + '), recommended'
    else
      SoundRadios[I].Caption := 'No soundfont: the built-in pure tones, nothing to download';
  end;
  SoundRadios[SoundChoice].Checked := True;
end;

procedure CurPageChanged(CurPageID: Integer);
var
  I: Integer;
begin
  if CurPageID = wpReady then
    for I := 0 to GetArrayLength(SoundRadios) - 1 do
      if SoundRadios[I].Checked then
        SoundChoice := I;
end;

procedure InitializeWizard();
begin
  FillSoundfontChoices();
  CreateSoundPage();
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
    if DataForm.ShowModal() = mrOk then
    begin
      if DeleteDataCheck.Checked then
        DeleteData(LibraryPath);
    end;
    DataForm.Free();
  end;
end;
