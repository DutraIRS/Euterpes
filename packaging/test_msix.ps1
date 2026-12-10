# Test the MSIX package on this machine, end to end.
#
# Installs dist\msix\Euterpes-<version>.msix (built with make_msix.ps1 -Sign) for the current
# user, checks its Start menu entry and logos, runs the packaged program's self-test through its
# "euterpes" alias, opens a .ly file in it and looks for the score's name in the window's title, then
# uninstalls it and checks that the package, its alias and its files are gone, and takes the
# certificate's trust back.
#
# Windows installs a self-signed package only when its certificate is trusted on the local
# machine (Trusted People), which needs an administrator: the test asks once with a UAC prompt
# to add it (certutil -addstore) and once to remove it again afterwards (certutil -delstore).
#
#   powershell -ExecutionPolicy Bypass -File packaging\test_msix.ps1
#
# The program's own settings go to a throwaway file (EUTERPES_SETTINGS_FILE) and its data to a
# throwaway folder, so the real Euterpes settings, library and data are never touched. Stops if
# Euterpes is running (a second window would hand the file to it) or the package is installed.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
$version = & $python -c "import euterpes; print(euterpes.__version__)"
$msix = Join-Path $root "dist\msix\Euterpes-$version.msix"
$name = "DutraIRS.Euterpes"
$alias = Join-Path $env:LOCALAPPDATA "Microsoft\WindowsApps\euterpes.exe"
if (-not (Test-Path $msix)) { throw "No package: build it with packaging\make_msix.ps1 -Sign." }
$signature = Get-AuthenticodeSignature $msix
if (-not $signature.SignerCertificate) { throw "The package is not signed: build it with -Sign." }
$signer = [System.Security.Cryptography.X509Certificates.X509Certificate2]::new($signature.SignerCertificate.RawData)
$trusted = "Cert:\LocalMachine\TrustedPeople\$($signer.Thumbprint)"
$trustedBefore = Test-Path $trusted
if (Get-AppxPackage -Name $name) { throw "Euterpes' package is installed already; remove it first." }
if (Get-Process -Name Euterpes -ErrorAction SilentlyContinue) { throw "Close Euterpes first." }

$work = Join-Path $env:TEMP ("euterpes-msix-test-" + [guid]::NewGuid().ToString("N").Substring(0, 8))
New-Item -ItemType Directory -Force -Path $work | Out-Null
$log = Join-Path $work "test.log"
function Note([string]$text) { Add-Content -Path $log -Value $text; Write-Host $text }
function Check([bool]$ok, [string]$what) {
    if (-not $ok) { Note "FAILED: $what"; throw "MSIX test failed: $what" }
    Note "ok: $what"
}
function Elevated([string]$arguments) {
    # certutil as an administrator, through a UAC prompt; its exit code.
    $run = Start-Process certutil.exe -ArgumentList $arguments -Verb RunAs -Wait -PassThru -WindowStyle Hidden
    return $run.ExitCode
}
function WaitUntil([scriptblock]$condition, [int]$seconds = 60) {
    $deadline = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $deadline) {
        if (& $condition) { return $true }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

# Settings for the packaged program: a library of its own, no tutorial, no update check.
$library = Join-Path $work "library"
New-Item -ItemType Directory -Force -Path $library | Out-Null
$settingsFile = Join-Path $work "settings.ini"
Set-Content -Path $settingsFile -Encoding ascii -Value @(
    "[library]", "path=$($library -replace '\\', '/')", "audioVersion=99",
    "[tutorial]", "state=declined", "[updates]", "check=false"
)
$score = Join-Path $work "seikilos-epitaph.ly"
Copy-Item (Join-Path $root "euterpes\resources\library_seed\seikilos-epitaph\seikilos-epitaph.ly") $score
Copy-Item (Join-Path $root "euterpes\resources\library_seed\seikilos-epitaph\seikilos.png") $work

Note "Testing $msix in $work"
$installed = $false
try {
    if (-not $trustedBefore) {
        $cer = Join-Path $work "Euterpes-test.cer"
        [System.IO.File]::WriteAllBytes($cer, $signer.Export("Cert"))
        Check ((Elevated "-addstore TrustedPeople `"$cer`"") -eq 0) "the test certificate is trusted on this machine (UAC)"
    }
    Add-AppxPackage -Path $msix
    $package = Get-AppxPackage -Name $name
    $installed = $true
    Check ($null -ne $package) "the package installed for this user"
    $parts = ($version -split "-")[0] -split "\."
    $expected = "{0}.{1}.{2}.0" -f ([int]$parts[0] + 1), $parts[1], $parts[2]
    Check ($package.Version -eq $expected) "it is version $version, package $expected"
    $location = $package.InstallLocation
    foreach ($logo in "Square44x44Logo.targetsize-48_altform-unplated.png", "Square44x44Logo.targetsize-256.png",
                      "Square150x150Logo.scale-200.png", "Wide310x150Logo.scale-100.png", "StoreLogo.scale-100.png") {
        Check (Test-Path (Join-Path $location "assets\$logo")) "it carries its $logo"
    }
    $family = $package.PackageFamilyName
    $listed = WaitUntil { @(Get-StartApps | Where-Object { $_.AppID -like "$family!*" }).Count -eq 1 } 30
    Check $listed "the Start menu lists it"
    Check (WaitUntil { Test-Path $alias } 20) "the euterpes alias is on the command line"

    $env:EUTERPES_SETTINGS_FILE = $settingsFile
    $savedLocal = $env:LOCALAPPDATA
    $env:LOCALAPPDATA = Join-Path $work "local"
    try {
        $selfTest = Start-Process $alias -ArgumentList "--self-test" -Wait -PassThru
        Check ($selfTest.ExitCode -eq 0) "the packaged program passes its self-test"

        Start-Process $alias -ArgumentList "`"$score`"" | Out-Null
        $opened = WaitUntil {
            Get-Process -Name Euterpes -ErrorAction SilentlyContinue |
                Where-Object { $_.MainWindowTitle -like "*seikilos*" }
        } 60
        $titles = (Get-Process -Name Euterpes -ErrorAction SilentlyContinue | ForEach-Object MainWindowTitle) -join " | "
        Note "window titles: $titles"
        Check ([bool]$opened) "the packaged program opened the .ly file"
        $running = Get-Process -Name Euterpes -ErrorAction SilentlyContinue
        Check ($running[0].Path -like "$location*") "the window is the packaged program's"
    }
    finally {
        $env:LOCALAPPDATA = $savedLocal
        Remove-Item Env:EUTERPES_SETTINGS_FILE -ErrorAction SilentlyContinue
        Get-Process -Name Euterpes -ErrorAction SilentlyContinue | ForEach-Object {
            $_.CloseMainWindow() | Out-Null
            if (-not $_.WaitForExit(10000)) { $_.Kill() }
        }
    }

    Remove-AppxPackage -Package $package.PackageFullName
    $installed = $false
    Check ($null -eq (Get-AppxPackage -Name $name)) "the package uninstalled"
    Check (WaitUntil { -not (Test-Path $alias) } 20) "the alias is gone"
    Check (WaitUntil { -not (Test-Path $location) } 30) "the program's files are gone"
    $privateData = Join-Path $env:LOCALAPPDATA "Packages\$($package.PackageFamilyName)"
    Check (WaitUntil { -not (Test-Path $privateData) } 30) "its private copies of settings and data are gone"
    Check (Test-Path $score) "the score it opened is kept"
    Note "PASSED"
}
finally {
    if ($installed) {
        Get-AppxPackage -Name $name | Remove-AppxPackage -ErrorAction SilentlyContinue
        Note "The package was removed after the failure."
    }
    if (-not $trustedBefore -and (Test-Path $trusted)) {
        if ((Elevated "-delstore TrustedPeople $($signer.Thumbprint)") -eq 0) {
            Note "The certificate's trust was taken back."
        } else {
            Note "WARNING: remove the test certificate $($signer.Thumbprint) from Local Machine, Trusted People."
        }
    }
    Note "Log: $log"
}
