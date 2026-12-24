# Test the installer and the uninstaller on this machine, end to end, without touching the
# real Euterpes: its install, its settings or its data.
#
# Builds a probe copy of the installer from dist\Euterpes with other names (the program is
# "EuterpesProbe", its own uninstall entry, settings key and data folder), installs it silently
# into a temporary folder, runs the installed program's self-test, checks the Start menu
# shortcut and the uninstall entry, then uninstalls it silently and checks that nothing is left
# but what was meant to stay. The real settings are compared before and after: the test fails
# if they changed.
#
#   powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1             # keep data
#   powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -DeleteData # delete it
#
# -Interactive uninstalls through the uninstaller's own window instead: its data form must open
# with the box to delete data clear; packaging	est_data_form.py answers it (ticking the box
# with -DeleteData) by window messages, never moving the mouse, and saves the form's picture.
#
# With -DeleteData the probe's uninstaller deletes the probe's data: a throwaway library made
# for the test, the probe's settings key and its data folder. -Soundfont light|standard|best
# installs that soundfont tier (/SOUNDFONT=), downloading it into the probe's data folder.
# Needs Inno Setup 6 and a built program folder (packaging\build.ps1 -SkipInstaller).
param(
    [switch]$DeleteData,
    [switch]$Interactive,
    [ValidateSet("", "light", "standard", "best")][string]$Soundfont = ""
)
$soundfontFiles = @{
    light = "TimGM6mb.sf2"; standard = "GeneralUser-GS.sf2"; best = "MuseScore_General.sf2"
}
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$program = Join-Path $root "dist\Euterpes"
if (-not (Test-Path (Join-Path $program "Euterpes.exe"))) {
    throw "No program folder: build it with packaging\build.ps1 -SkipInstaller first."
}
$iscc = Get-ChildItem "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" -ErrorAction SilentlyContinue
if (-not $iscc) { $iscc = Get-Command "ISCC.exe" -ErrorAction SilentlyContinue }
if (-not $iscc) { throw "Inno Setup 6 is not installed." }

$probe = "EuterpesProbe"
$probeGuid = "5B0E2F4C-91D7-4C1B-9E55-7A3C2D6B8F01"
$uninstallKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{$probeGuid}_is1"
$settingsPath = "HKCU:\Software\$probe"
$local = Join-Path $env:LOCALAPPDATA $probe
if (Test-Path $uninstallKey) { throw "A probe install is left from an earlier run; uninstall $probe first." }

$work = Join-Path $env:TEMP ("euterpes-installer-test-" + [guid]::NewGuid().ToString("N").Substring(0, 8))
New-Item -ItemType Directory -Force -Path $work | Out-Null
$app = Join-Path $work "app"
$log = Join-Path $work "test.log"
function Note([string]$text) { Add-Content -Path $log -Value $text; Write-Host $text }
function Check([bool]$ok, [string]$what) {
    if (-not $ok) { Note "FAILED: $what"; throw "installer test failed: $what" }
    Note "ok: $what"
}
function WaitUntil([scriptblock]$condition, [int]$seconds = 90) {
    $deadline = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $deadline) {
        if (& $condition) { return $true }
        Start-Sleep -Milliseconds 500
    }
    return $false
}
function RealSettings() {
    # A read-only snapshot of the real settings, to prove the test left them alone.
    $file = Join-Path $work ("real-" + [guid]::NewGuid().ToString("N") + ".reg")
    if (-not (Test-Path "HKCU:\Software\Euterpes")) { return "" }
    $ErrorActionPreference = "Continue"
    & reg export "HKCU\Software\Euterpes" $file /y 2>$null | Out-Null
    return (Get-Content $file -Raw)
}

$before = RealSettings
$innoBefore = @(Get-ChildItem $env:TEMP -Directory -Filter "is-*-uninstall.tmp" -ErrorAction SilentlyContinue | ForEach-Object Name)
$realInstalled = Test-Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{8D40A28E-6C73-4E5C-A74E-9F4A6D885C10}_is1"
Note "Testing a probe installer of $program in $work (delete data: $DeleteData; soundfont: $(if ($Soundfont) { $Soundfont } else { 'none' }))"

try {
    $env:EUTERPES_VERSION = & (Join-Path $root ".venv\Scripts\python.exe") -c "import euterpes; print(euterpes.__version__)"
    & $iscc.FullName "/Q" "/DAppName=$probe" "/DAppGuid=$probeGuid" "/DSettingsKey=Software\$probe" `
        "/DSourceDir=$program" "/O$work" "/F$probe-Setup" (Join-Path $PSScriptRoot "installer.iss")
    $setup = Join-Path $work "$probe-Setup.exe"
    Check (Test-Path $setup) "the probe installer was built"

    $library = Join-Path $work "library"
    $installArgs = @(
        "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/TASKS=",
        "/DIR=`"$app`"", "/LIBRARY=`"$library`"", "/LOG=`"$(Join-Path $work 'install.log')`""
    )
    if ($Soundfont) { $installArgs += "/SOUNDFONT=$Soundfont" }
    $install = Start-Process $setup -Wait -PassThru -ArgumentList $installArgs
    Check ($install.ExitCode -eq 0) "the installer finished without an error"
    Check (Test-Path (Join-Path $app "Euterpes.exe")) "the program is installed in the chosen folder"

    # The program's own settings and data go to the test's folder, never to the real ones.
    $env:EUTERPES_SETTINGS_FILE = Join-Path $work "program-settings.ini"
    $savedLocal = $env:LOCALAPPDATA
    $env:LOCALAPPDATA = Join-Path $work "program-local"
    $selfTest = Start-Process (Join-Path $app "Euterpes.exe") -ArgumentList "--self-test" -Wait -PassThru
    $env:LOCALAPPDATA = $savedLocal
    Check ($selfTest.ExitCode -eq 0) "the installed program passes its self-test"

    $shortcut = Join-Path ([Environment]::GetFolderPath("Programs")) "$probe\$probe.lnk"
    Check (Test-Path $shortcut) "the Start menu has a shortcut"
    Check (Test-Path $uninstallKey) "Windows lists the program as installed"

    $soundKey = "$settingsPath\Euterpes\sound"  # QSettings reads sound/soundfont from here
    if ($Soundfont) {
        $sf = Join-Path $local ("Soundfonts\" + $soundfontFiles[$Soundfont])
        Check (WaitUntil { Test-Path $sf }) "the soundfont was downloaded into the program's folder"
        Check ((Get-Item $sf).Length -gt 1000000) "the downloaded soundfont is a real SoundFont 2 file"
        $sound = Get-ItemProperty $soundKey
        Check ($sound.soundfont -eq $sf) "the soundfont setting points at the downloaded file"
        Check ($sound.playbackPreset -eq "0:0") "the music plays the soundfont's grand piano"
    } else {
        Check (-not (Test-Path $soundKey)) "nothing was downloaded unless asked"
    }

    # F5: the library folder is chosen in the installer (/LIBRARY= here, a page when shown),
    # written where the program reads it and marked to be filled at the first start.
    $librarySetting = Get-ItemProperty "$settingsPath\Euterpes\library"
    Check ($librarySetting.path -eq $library) "the installer wrote the library folder it was given"
    Check ($librarySetting.seed -eq "true") "the new library is marked to be filled at the first start"
    Check (Test-Path $library -PathType Container) "the installer made the library folder"
    # A piece in a category, as the program keeps it, and a file of the user's own beside it.
    $piece = Join-Path $library "studies\piece"
    New-Item -ItemType Directory -Force -Path $piece | Out-Null
    Set-Content -Path (Join-Path $piece "piece.ly") -Value "{ c'4 }"
    Set-Content -Path (Join-Path $piece "metadata.json") -Value '{"format": 1, "slug": "piece"}'
    $own = Join-Path $library "letters\mine.txt"
    New-Item -ItemType Directory -Force -Path (Split-Path $own) | Out-Null
    Set-Content -Path $own -Value "not Euterpes' to delete"
    New-Item -ItemType Directory -Force -Path $local | Out-Null
    Set-Content -Path (Join-Path $local "euterpes.log") -Value "a log the program would keep"

    if ($Interactive) {
        $mode = if ($DeleteData) { "delete" } else { "keep" }
        $python = Join-Path $root ".venv\Scripts\python.exe"
        $form = Join-Path $work "data-form.png"
        & $python (Join-Path $PSScriptRoot "test_data_form.py") $mode $app $local $form | ForEach-Object { Note $_ }
        Check ($LASTEXITCODE -eq 0) "the data form opened with the box clear and did as answered"
    } else {
        $arguments = @("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART")
        if ($DeleteData) { $arguments += "/DELETEDATA" }
        Start-Process (Join-Path $app "unins000.exe") -ArgumentList $arguments -Wait | Out-Null
    }
    # The uninstaller hands over to a copy of itself; wait until it has finished.
    Check (WaitUntil { -not (Test-Path $uninstallKey) }) "Windows no longer lists the program"
    Check (WaitUntil { -not (Test-Path (Join-Path $app "Euterpes.exe")) }) "the program's files are gone"
    Check (-not (Test-Path $shortcut)) "the Start menu shortcut is gone"
    if ($DeleteData) {
        Check (WaitUntil { -not (Test-Path (Split-Path $piece)) }) "the library's pieces were deleted, as asked"
        Check (Test-Path $own) "what else is in the library's folder was kept"
        Check (-not (Test-Path $settingsPath)) "the settings were deleted, as asked"
        Check (-not (Test-Path $local)) "the logs and caches were deleted, as asked"
    } else {
        Check (Test-Path (Join-Path $piece "piece.ly")) "the library was kept"
        Check (Test-Path $settingsPath) "the settings were kept"
        Check (Test-Path (Join-Path $local "euterpes.log")) "the logs were kept"
    }
    Check ((RealSettings) -eq $before) "the real Euterpes settings are untouched"
    $stillInstalled = Test-Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{8D40A28E-6C73-4E5C-A74E-9F4A6D885C10}_is1"
    Check ($stillInstalled -eq $realInstalled) "the real Euterpes install is untouched"
    Note "PASSED"
}
finally {
    $ErrorActionPreference = "Continue"
    if (Test-Path $settingsPath) { Remove-Item $settingsPath -Recurse -Force }
    if (Test-Path $local) { Remove-Item $local -Recurse -Force }
    Remove-Item Env:EUTERPES_SETTINGS_FILE -ErrorAction SilentlyContinue
    # The uninstaller's copy of itself, left behind when its closing message had to be ended.
    Get-ChildItem $env:TEMP -Directory -Filter "is-*-uninstall.tmp" -ErrorAction SilentlyContinue |
        Where-Object { $innoBefore -notcontains $_.Name } | Remove-Item -Recurse -Force
    Note "The probe's settings and data folder removed. Log: $log"
}
