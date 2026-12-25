# Build the Windows distribution: PyInstaller folder, portable zip, Inno Setup installer.
# Usage: powershell -ExecutionPolicy Bypass -File packaging\build.ps1 [-SkipInstaller] [-SkipZip]
param(
    [switch]$SkipInstaller,
    [switch]$SkipZip
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$venvPython = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) { $venvPython = "python" }

# The list of interface messages is generated from the code; bring it up to date before the tests
# compare it (the translations themselves are still written by hand: `tools\i18n.py check`).
& $venvPython tools\i18n.py extract
if ($LASTEXITCODE -ne 0) { throw "could not update the message list" }

# Run the test suite first: a broken build is worse than no build.
& $venvPython -m pytest -q
if ($LASTEXITCODE -ne 0) { throw "tests failed; aborting build" }

# The version, read once, given to every artefact.
$version = & $venvPython -c "import euterpes; print(euterpes.__version__)"
$env:EUTERPES_VERSION = $version
Write-Host "Building Euterpes $version"

# Version resource for the executable.
New-Item -ItemType Directory -Force -Path "build" | Out-Null
& $venvPython packaging\make_version_info.py | Out-File -FilePath "build\version_info.txt" -Encoding ascii

# PyInstaller one-folder build.
& $venvPython -m PyInstaller --noconfirm --clean packaging\euterpes.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

# What reads printed music comes inside the program: nothing for the user to install.
& $venvPython tools\fetch_engines.py
if ($LASTEXITCODE -ne 0) { throw "fetching homr's models failed" }
Copy-Item -Recurse -Force "engines" "dist\Euterpes\engines"
foreach ($file in "homr\LICENSE.txt", "homr\OCR-LICENSE.txt", "homr\SOURCE.txt",
    "homr\segnet_*.onnx", "homr\encoder_*.onnx", "homr\decoder_*.onnx",
    "homr\staff_relations_*.onnx", "homr\staff_pieces_*.onnx", "homr\numbers_*.onnx",
    "homr\PP-OCRv6_*.onnx", "homr\ch_ppocr_*.onnx") {
    if (-not (Test-Path "dist\Euterpes\engines\$file")) { throw "the package lacks engines\$file" }
}

# The packaged program must prove itself. It is a windowed program, so PowerShell would not
# wait for it with "&": wait for it explicitly, and read its real exit code.
$selfTest = Start-Process (Join-Path $root "dist\Euterpes\Euterpes.exe") -ArgumentList "--self-test" `
    -Wait -PassThru -NoNewWindow
if ($selfTest.ExitCode -ne 0) { throw "packaged self-test failed ($($selfTest.ExitCode))" }
& (Join-Path $root "dist\Euterpes\euterpes-cli.exe") check (Join-Path $root "euterpes\resources\library_seed\seikilos-epitaph\seikilos-epitaph.ly")
if ($LASTEXITCODE -ne 0) { throw "packaged command line failed ($LASTEXITCODE)" }

if (-not $SkipZip) {
    # A virus scanner may still be reading the files just made: wait, and try again.
    for ($try = 1; ; $try++) {
        try {
            Compress-Archive -Path "dist\Euterpes" -DestinationPath "dist\Euterpes-Portable.zip" -Force
            break
        } catch {
            if ($try -ge 3) { throw }
            Write-Warning "the zip could not be made ($($_.Exception.Message)); trying again"
            Start-Sleep -Seconds 30
        }
    }
}

if (-not $SkipInstaller) {
    $iscc = "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
    if (-not (Test-Path $iscc)) {
        $iscc = (Get-Command "ISCC.exe" -ErrorAction SilentlyContinue).Source  # on the PATH
    }
    if ($iscc) {
        & $iscc "packaging\installer.iss"
        if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed" }
    } else {
        Write-Warning "Inno Setup 6 not found; installer skipped."
    }
}

# Checksums over everything in dist.
$hashes = Get-ChildItem "dist" -File | Where-Object { $_.Name -ne "SHA256SUMS.txt" } |
    ForEach-Object { "{0}  {1}" -f (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower(), $_.Name }
$hashes | Out-File -FilePath "dist\SHA256SUMS.txt" -Encoding ascii
Write-Host "Done. Artefacts in $root\dist"
