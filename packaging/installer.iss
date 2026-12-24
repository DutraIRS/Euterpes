; Inno Setup script for Euterpes. Built by packaging/build.ps1.
;
; packaging/test_installer.ps1 builds a probe copy with other names (/DAppName=, /DAppGuid=,
; /DSettingsKey=, /DSourceDir=), so a test install never touches the real one or its settings.
#ifndef AppName
  #define AppName "Euterpes"
#endif
#ifndef AppGuid
  #define AppGuid "8D40A28E-6C73-4E5C-A74E-9F4A6D885C10"
#endif
#ifndef SettingsKey
  ; QSettings keeps the preferences under Software\<organisation>\<application>.
  #define SettingsKey "Software\Euterpes"
#endif
#ifndef SourceDir
  #define SourceDir "..\dist\Euterpes"
#endif
#define PreferencesKey SettingsKey + "\Euterpes"
#define AppVersion GetEnv("EUTERPES_VERSION")
#if AppVersion == ""
  #error Build with packaging/build.ps1, which sets EUTERPES_VERSION.
#endif
#define AppPublisher "Euterpes contributors"
#define AppURL "https://dutrairs.github.io/Euterpes/"
#define AppExeName "Euterpes.exe"

[Setup]
AppId={{{#AppGuid}}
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
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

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
  SettingsKey = '{#SettingsKey}';
  LibraryKey = '{#PreferencesKey}\library';
  { QSettings reads the key sound/soundfont as the value 'soundfont' of the subkey 'sound'. }
  SoundKey = '{#PreferencesKey}\sound';
  { Bank 0, program 0 is the Acoustic Grand Piano in every General MIDI soundfont. }
  GrandPiano = '0:0';
  StandardSoundfont = 1;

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

{ Whether a folder is one of the library's pieces: it holds a metadata.json of Euterpes. }
function HoldsPiece(Folder: String): Boolean;
var
  Metadata: AnsiString;
begin
  Result := LoadStringFromFile(AddBackslash(Folder) + 'metadata.json', Metadata) and
    (Pos('"slug"', Metadata) > 0);
end;

{ Delete the pieces inside a folder, and the folder itself if nothing else is left in it.
  The library may be a folder with other things in it, such as Documents: those are kept.
  Links to other places are not followed. Returns whether a piece was deleted. }
function DeletePieces(Folder: String): Boolean;
var
  Found: TFindRec;
begin
  Result := HoldsPiece(Folder);
  if Result then
  begin
    DelTree(Folder, True, True, True);
    Exit;
  end;
  if FindFirst(AddBackslash(Folder) + '*', Found) then
  try
    repeat
      if ((Found.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0) and
        ((Found.Attributes and FILE_ATTRIBUTE_REPARSE_POINT) = 0) and
        (Found.Name <> '.') and (Found.Name <> '..') then
        if DeletePieces(AddBackslash(Folder) + Found.Name) then
          Result := True;
    until not FindNext(Found);
  finally
    FindClose(Found);
  end;
  if Result then
    RemoveDir(Folder);  { does nothing to a folder that is not empty }
end;

{ The library's pieces, the settings, the logs and the caches. Scores saved elsewhere are kept. }
procedure DeleteData(LibraryPath: String);
begin
  if (LibraryPath <> '') and DirExists(LibraryPath) then
    DeletePieces(LibraryPath);
  DelTree(ExpandConstant('{localappdata}\{#AppName}'), True, True, True);
  RegDeleteKeyIncludingSubkeys(HKCU, SettingsKey);
end;

var
  DataForm: TSetupForm;
  DeleteDataCheck: TNewCheckbox;
  SoundChoice: Integer;  { an index into the soundfont arrays, or -1 for none }
  SoundfontFetched: Boolean;
  SoundRadios: array of TNewRadioButton;
  SoundfontKeys, SoundfontNames, SoundfontSizes, SoundfontLicences: array of String;
  SoundfontFiles, SoundfontURLs, SoundfontHashes: array of String;
  DownloadPage: TDownloadWizardPage;
  LibraryPage: TInputDirWizardPage;

{ One soundfont the installer can fetch. The URL names one fixed version of the file and the
  SHA-256 is that version's: the download is refused unless the file matches, so a moved or
  changed file can never be installed. }
procedure AddSoundfont(Key, Name, Size, Licence, FileName, Url, Hash: String);
var
  I: Integer;
begin
  I := GetArrayLength(SoundfontKeys);
  SetArrayLength(SoundfontKeys, I + 1);
  SetArrayLength(SoundfontNames, I + 1);
  SetArrayLength(SoundfontSizes, I + 1);
  SetArrayLength(SoundfontLicences, I + 1);
  SetArrayLength(SoundfontFiles, I + 1);
  SetArrayLength(SoundfontURLs, I + 1);
  SetArrayLength(SoundfontHashes, I + 1);
  SoundfontKeys[I] := Key;
  SoundfontNames[I] := Name;
  SoundfontSizes[I] := Size;
  SoundfontLicences[I] := Licence;
  SoundfontFiles[I] := FileName;
  SoundfontURLs[I] := Url;
  SoundfontHashes[I] := Hash;
end;

{ The free General MIDI soundfonts on offer, lightest first. Each was downloaded, hashed and
  opened by Euterpes' own reader, and plays its grand piano (bank 0, program 0). }
procedure FillSoundfontChoices();
begin
  AddSoundfont('light', 'Light: TimGM6mb', 'about 6 MB', 'GPL 2', 'TimGM6mb.sf2',
    'https://raw.githubusercontent.com/craffel/pretty-midi/' +
    'c58acefd146c2c6f33c4436d2d66859032bf3956/pretty_midi/TimGM6mb.sf2',
    '82475b91a76de15cb28a104707d3247ba932e228bada3f47bba63c6b31aaf7a1');
  AddSoundfont('standard', 'Standard: GeneralUser GS 2.0.3', 'about 32 MB',
    'GeneralUser GS licence', 'GeneralUser-GS.sf2',
    'https://raw.githubusercontent.com/mrbumpy409/GeneralUser-GS/' +
    '97049183643d5fc5a9322a69c5b09efb667c6c3a/GeneralUser-GS.sf2',
    '9575028c7a1f589f5770fccc8cff2734566af40cd26ed836944e9a5152688cfe');
  AddSoundfont('best', 'Best: MuseScore General', 'about 216 MB', 'MIT',
    'MuseScore_General.sf2',
    'https://ftp.osuosl.org/pub/musescore/soundfont/MuseScore_General/MuseScore_General.sf2',
    'ee51d2c4b1525e70f19a45909c4fd7a2e26d91d115fa89dbf5a6bc413d8b9bf3');
end;

{ The soundfont the command line asks for: /SOUNDFONT=light, standard, best or none, or the
  older /DOWNLOADSOUNDFONT for the standard one. -2 when it asks for nothing. }
function SoundfontAsked(): Integer;
var
  I: Integer;
  Value: String;
begin
  Result := -2;
  for I := 1 to ParamCount do
    if CompareText(ParamStr(I), '/DOWNLOADSOUNDFONT') = 0 then
      Result := StandardSoundfont;
  Value := ExpandConstant('{param:SOUNDFONT|}');
  if Value = '' then
    Exit;
  Result := -1;
  for I := 0 to GetArrayLength(SoundfontKeys) - 1 do
    if CompareText(Value, SoundfontKeys[I]) = 0 then
      Result := I;
end;

{ What to download: the radio ticked on the sound page, or, in a silent install, only what the
  command line asked for. }
function ChosenSoundfont(): Integer;
var
  I: Integer;
begin
  if WizardSilent() then
  begin
    Result := SoundfontAsked();
    if Result < -1 then
      Result := -1;
    Exit;
  end;
  Result := -1;
  for I := 1 to GetArrayLength(SoundRadios) - 1 do
    if SoundRadios[I].Checked then
      Result := I - 1;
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
    Label2.Caption := 'Every piece of the library in ' + LibraryFolder() +
      ' goes; anything else in that folder is kept.';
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

{ Copy the downloaded soundfont into the program's own copies folder, where Options > Sound
  lists it, and choose it in the preferences for the music and the tuner's tone. }
procedure InstallSoundfont();
var
  FileName, TargetFolder, TargetPath: String;
begin
  FileName := SoundfontFiles[SoundChoice];
  TargetFolder := ExpandConstant('{localappdata}\{#AppName}\Soundfonts');
  TargetPath := TargetFolder + '\' + FileName;
  if not ForceDirectories(TargetFolder) then
  begin
    Log('Could not create the Soundfonts folder: ' + TargetFolder);
    Exit;
  end;
  if not CopyFile(ExpandConstant('{tmp}\') + FileName, TargetPath, False) then
  begin
    Log('The soundfont could not be saved to ' + TargetPath);
    Exit;
  end;
  RegWriteStringValue(HKCU, SoundKey, 'soundfont', TargetPath);
  RegWriteStringValue(HKCU, SoundKey, 'playbackPreset', GrandPiano);
  RegWriteStringValue(HKCU, SoundKey, 'tunerPreset', GrandPiano);
  Log('The soundfont was saved to ' + TargetPath + ' and chosen in the preferences.');
end;

{ The library folder to use: the one on the library page, or in a silent install the command
  line's /LIBRARY=, else the one chosen before, else Euterpes\Library in Documents. }
function ChosenLibrary(): String;
begin
  if WizardSilent() then
  begin
    Result := ExpandConstant('{param:LIBRARY|}');
    if Result = '' then
      Result := LibraryFolder();
    if Result = '' then
      Result := ExpandConstant('{userdocs}\Euterpes\Library');
  end
  else
    Result := LibraryPage.Values[0];
end;

{ Write the library folder where the program reads it. A new folder is marked to be filled with
  the pieces Euterpes ships at the program's first start; a library chosen before is left as it
  is, so installing again never adds the bundled pieces back. }
procedure ChooseLibrary();
var
  Path: String;
begin
  Path := RemoveBackslashUnlessRoot(ChosenLibrary());
  if CompareText(Path, LibraryFolder()) = 0 then
  begin
    Log('The library stays in ' + Path);
    Exit;
  end;
  if not ForceDirectories(Path) then
  begin
    Log('Could not create the library folder: ' + Path);
    Exit;
  end;
  RegWriteStringValue(HKCU, LibraryKey, 'path', Path);
  RegWriteStringValue(HKCU, LibraryKey, 'seed', 'true');
  Log('The library is in ' + Path + ', to be filled at the first start.');
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep <> ssPostInstall then
    Exit;
  ChooseLibrary();
  if SoundfontFetched then
    InstallSoundfont();
end;

function OnDownloadProgress(const Url, FileName: String; const Progress, ProgressMax: Int64): Boolean;
begin
  if (ProgressMax > 0) and (Progress = ProgressMax) then
    Log('Downloaded ' + FileName);
  Result := True;
end;

{ Before installing, fetch the chosen soundfont with a progress bar. A failed or cancelled
  download never stops the install: the program plays its built-in sound until one is added. }
function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID <> wpReady then
    Exit;
  SoundChoice := ChosenSoundfont();
  SoundfontFetched := False;
  if SoundChoice < 0 then
    Exit;
  DownloadPage.Clear;
  DownloadPage.Add(SoundfontURLs[SoundChoice], SoundfontFiles[SoundChoice],
    SoundfontHashes[SoundChoice]);
  DownloadPage.Show;
  try
    try
      DownloadPage.Download;
      SoundfontFetched := True;
    except
      if DownloadPage.AbortedByUser then
        Log('The soundfont download was cancelled.')
      else
      begin
        Log('The soundfont could not be downloaded: ' + GetExceptionMessage);
        SuppressibleMsgBox('The soundfont could not be downloaded: ' +
          AddPeriod(GetExceptionMessage) + #13#10#13#10 +
          'Euterpes is installed with its built-in sound. You can add a soundfont later ' +
          'under Options > Sound.', mbInformation, MB_OK, IDOK);
      end;
    end;
  finally
    DownloadPage.Hide;
  end;
end;

{ The page that asks which sound to download, if any: none, then each soundfont, lightest
  first. The standard one is ticked unless the command line chose another. Returns its ID. }
function CreateSoundPage(): Integer;
var
  Page: TWizardPage;
  Intro: TNewStaticText;
  I, Count, Ticked: Integer;
begin
  Page := CreateCustomPage(wpSelectTasks, 'Sound', 'Choose how the music and the tuner sound.');
  Intro := TNewStaticText.Create(Page);
  Intro.Parent := Page.Surface;
  Intro.Left := ScaleX(8);
  Intro.Top := ScaleY(4);
  Intro.Width := Page.SurfaceWidth - ScaleX(16);
  Intro.Height := ScaleY(52);
  Intro.AutoSize := False;
  Intro.Wordwrap := True;
  Intro.Caption :=
    'Euterpes plays pure tones by itself. A soundfont gives it real instruments, and gives ' +
    'the tuner an instrument''s tone. The file is downloaded now, checked, and kept on this ' +
    'computer; you can add or change soundfonts later under Options > Sound.';
  Count := GetArrayLength(SoundfontKeys) + 1;
  SetArrayLength(SoundRadios, Count);
  for I := 0 to Count - 1 do
  begin
    SoundRadios[I] := TNewRadioButton.Create(Page);
    SoundRadios[I].Parent := Page.Surface;
    SoundRadios[I].Left := ScaleX(16);
    SoundRadios[I].Top := ScaleY(64 + I * 32);
    SoundRadios[I].Width := Page.SurfaceWidth - ScaleX(32);
    if I = 0 then
      SoundRadios[I].Caption := 'None: the built-in pure tones, nothing to download'
    else
      SoundRadios[I].Caption := SoundfontNames[I - 1] + '  (' + SoundfontSizes[I - 1] + ', ' +
        SoundfontLicences[I - 1] + ')';
    if I - 1 = StandardSoundfont then
      SoundRadios[I].Caption := SoundRadios[I].Caption + ', recommended';
  end;
  Ticked := SoundfontAsked();
  if Ticked < -1 then
    Ticked := StandardSoundfont;
  SoundRadios[Ticked + 1].Checked := True;
  Result := Page.ID;
end;

{ The page that asks where the library lives: the folder chosen before, if any, else
  Euterpes\Library in Documents. }
procedure CreateLibraryPage(After: Integer);
begin
  LibraryPage := CreateInputDirPage(After, 'Library',
    'Choose where your pieces are kept.',
    'Euterpes keeps a library of pieces, each in a folder of its own, with its score, a PDF ' +
    'and its sound. It starts with the pieces Euterpes comes with; folders you make in it are ' +
    'categories. You can move it later under Library > Change library location.',
    False, 'Euterpes');
  LibraryPage.Add('Library folder:');
  LibraryPage.Values[0] := LibraryFolder();
  if LibraryPage.Values[0] = '' then
    LibraryPage.Values[0] := ExpandConstant('{userdocs}\Euterpes\Library');
end;

procedure InitializeWizard();
var
  SoundPageID: Integer;
begin
  FillSoundfontChoices();
  SoundPageID := CreateSoundPage();
  CreateLibraryPage(SoundPageID);
  DownloadPage := CreateDownloadPage(SetupMessage(msgWizardPreparing),
    'Downloading the soundfont you chose...', @OnDownloadProgress);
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
