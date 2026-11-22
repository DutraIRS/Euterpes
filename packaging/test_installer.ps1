# Test the installer and the uninstaller on this machine, end to end.
#
# Installs dist\Euterpes-Setup.exe silently into a temporary folder, runs the installed
# program's self-test, checks the Start menu shortcut and the uninstall entry, then
# uninstalls it silently and checks that nothing is left but what was meant to stay.
#
#   powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1             # keep data
#   powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -DeleteData # delete it
#
# With -DeleteData the uninstaller deletes the library, the settings and the local data. The
# script first backs up the settings and the local data, points the library setting at a
# throwaway folder (and stops unless that took), and restores everything afterwards, even if
# a check fails. Your own library is never touched. The log is kept in the temporary folder.
#
# -Soundfont light|standard|best installs that soundfont tier (/SOUNDFONT=); -DownloadSoundfont
# is the standard one. Without either, a silent install downloads nothing.
param(
    [switch]$DeleteData,
    [switch]$DownloadSoundfont,
    [ValidateSet("", "light", "standard", "best")][string]$Soundfont = ""
)
if ($DownloadSoundfont -and -not $Soundfont) { $Soundfont = "standard" }
$soundfontFiles = @{
    light = "TimGM6mb.sf2"; standard = "GeneralUser-GS.sf2"; best = "MuseScore_General.sf2"
}
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$setup = Join-Path $root "dist\Euterpes-Setup.exe"
if (-not (Test-Path $setup)) { throw "No installer: build it with packaging\build.ps1 first." }

$appId = "{8D40A28E-6C73-4E5C-A74E-9F4A6D885C10}_is1"
$uninstallKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\$appId"
if (Test-Path $uninstallKey) { throw "Euterpes is installed on this machine; uninstall it before testing." }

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

$settings = "HKCU\Software\Euterpes"
$settingsPath = "HKCU:\Software\Euterpes"
$hadSettings = Test-Path $settingsPath
$settingsBackup = Join-Path $work "settings.reg"
if ($hadSettings) { & reg export $settings $settingsBackup /y | Out-Null }
$local = Join-Path $env:LOCALAPPDATA "Euterpes"
$localBackup = Join-Path $work "local-backup"
if (Test-Path $local) { Copy-Item $local $localBackup -Recurse }
Note "Testing $setup in $work (delete data: $DeleteData; soundfont: $(if ($Soundfont) { $Soundfont } else { 'none' }))"

try {
    $installArgs = @(
        "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/TASKS=",
        "/DIR=`"$app`"", "/LOG=`"$(Join-Path $work 'install.log')`""
    )
    if ($Soundfont) { $installArgs += "/SOUNDFONT=$Soundfont" }
    $install = Start-Process $setup -Wait -PassThru -ArgumentList $installArgs
    Check ($install.ExitCode -eq 0) "the installer finished without an error"
    Check (Test-Path (Join-Path $app "Euterpes.exe")) "the program is installed in the chosen folder"
    $selfTest = Start-Process (Join-Path $app "Euterpes.exe") -ArgumentList "--self-test" -Wait -PassThru
    Check ($selfTest.ExitCode -eq 0) "the installed program passes its self-test"
    $shortcut = Join-Path ([Environment]::GetFolderPath("Programs")) "Euterpes\Euterpes.lnk"
    Check (Test-Path $shortcut) "the Start menu has a shortcut"
    Check (Test-Path $uninstallKey) "Windows lists Euterpes as installed"

    $library = Join-Path $work "library"
    $soundKey = "$settingsPath\Euterpes\sound"  # QSettings reads sound/soundfont from here
    if ($Soundfont) {
        $sf = Join-Path $local ("Soundfonts\" + $soundfontFiles[$Soundfont])
        Check (WaitUntil { Test-Path $sf }) "the soundfont was downloaded into the program's folder"
        Check ((Get-Item $sf).Length -gt 1000000) "the downloaded soundfont is a real SoundFont 2 file"
        $sound = Get-ItemProperty $soundKey
        Check ($sound.soundfont -eq $sf) "the soundfont setting points at the downloaded file"
        Check ($sound.playbackPreset -eq "0:0") "the music plays the soundfont's grand piano"
    } else {
        $chosen = if (Test-Path $soundKey) { (Get-ItemProperty $soundKey).soundfont } else { $null }
        Check (-not $chosen -or $hadSettings) "nothing was downloaded unless asked"
    }
    if ($DeleteData) {
        New-Item -ItemType Directory -Force -Path $library | Out-Null
        Set-Content -Path (Join-Path $library "piece.ly") -Value "{ c'4 }"
        & reg add "$settings\Euterpes\library" /v path /t REG_SZ /d $library /f | Out-Null
        $pointed = (Get-ItemProperty "$settingsPath\Euterpes\library").path
        Check ($pointed -eq $library) "the library setting points at the throwaway library"
    }

    $arguments = @("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART")
    if ($DeleteData) { $arguments += "/DELETEDATA" }
    Start-Process (Join-Path $app "unins000.exe") -ArgumentList $arguments -Wait | Out-Null
    # The uninstaller hands over to a copy of itself; wait until it has finished.
    Check (WaitUntil { -not (Test-Path $uninstallKey) }) "Windows no longer lists Euterpes"
    Check (WaitUntil { -not (Test-Path (Join-Path $app "Euterpes.exe")) }) "the program's files are gone"
    Check (-not (Test-Path $shortcut)) "the Start menu shortcut is gone"
    if ($DeleteData) {
        Check (WaitUntil { -not (Test-Path $library) }) "the library was deleted, as asked"
        Check (-not (Test-Path $settingsPath)) "the settings were deleted, as asked"
        Check (-not (Test-Path $local)) "the logs and caches were deleted, as asked"
    } elseif ($hadSettings) {
        Check (Test-Path $settingsPath) "the settings were kept"
    }
    Note "PASSED"
}
finally {
    $ErrorActionPreference = "Continue"  # reg.exe reports success on its error stream
    if ($hadSettings) {
        if (Test-Path $settingsPath) { & reg delete $settings /f | Out-Null }
        & reg import $settingsBackup 2>$null | Out-Null
    }
    if ((Test-Path $localBackup) -and -not (Test-Path $local)) { Copy-Item $localBackup $local -Recurse }
    Note "Settings and local data restored. Log: $log"
}
