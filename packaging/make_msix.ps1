# Build the Microsoft Store package (MSIX) from the PyInstaller folder.
# Usage: powershell -ExecutionPolicy Bypass -File packaging\make_msix.ps1 [-Sign] [-Publisher "CN=..."]
#
#   -Publisher  The publisher the package is made for. The default is the one Partner Center gives
#               Euterpes under Product identity, as are the package's name and publisher display
#               name below; the Store takes no other, and signs the package itself.
#   -Sign       Sign it with a self-signed certificate for that publisher, made once in the
#               current user's store, to install it for testing (test_msix.ps1 trusts it for the
#               test and takes the trust back). Windows installs no unsigned package that starts
#               a program, so a package to install must be signed, by this or by the Store.
#
# Requires: dist\Euterpes (build.ps1 first), Windows SDK (makeappx, makepri, signtool).
# The package installs to a read-only folder and redirects writes to %LOCALAPPDATA% and to the
# registry into its own private copies, which go when it is uninstalled; the library, in
# Documents, is not redirected. packaging\test_msix.ps1 installs one and checks it.
param(
    [switch]$Sign,
    [string]$Publisher = "CN=53099347-7B2E-461F-AD4A-B9F301A1269D"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "python" }
$version = & $python -c "import euterpes; print(euterpes.__version__)"
$identity = "DutraIRS.Euterpes"
# The Store takes no package whose first number is 0, so the package counts one higher:
# Euterpes 0.9.0 is package 1.9.0.0, and 1.0.0 is 2.0.0.0.
$parts = ($version -split "-")[0] -split "\."
$packageVersion = "{0}.{1}.{2}.0" -f ([int]$parts[0] + 1), $parts[1], $parts[2]
$folder = Join-Path $root "dist\msix-staging\Euterpes"
$packages = Join-Path $root "dist\msix"
$package = Join-Path $packages "Euterpes-$version.msix"

if (-not (Test-Path "dist\Euterpes\Euterpes.exe")) {
    throw "dist\Euterpes is missing; run packaging\build.ps1 first"
}

# The SDK tools, newest version first.
$sdkRoot = "C:\Program Files (x86)\Windows Kits\10\bin"
$tool = $null
foreach ($dir in Get-ChildItem $sdkRoot -Directory | Sort-Object Name -Descending) {
    $candidate = Join-Path $dir.FullName "x64\makeappx.exe"
    if (Test-Path $candidate) { $tool = Split-Path -Parent $candidate; break }
}
if (-not $tool) { throw "Windows SDK not found (makeappx.exe)" }
Write-Host "SDK tools: $tool"

# The program, copied afresh into the layout an MSIX expects, with its tile logos.
if (Test-Path $folder) { Remove-Item $folder -Recurse -Force }
New-Item -ItemType Directory -Force -Path $folder, $packages | Out-Null
Copy-Item "dist\Euterpes\*" $folder -Recurse -Force
& $python (Join-Path $PSScriptRoot "msix_logos.py") (Join-Path $folder "assets")
if ($LASTEXITCODE -ne 0) { throw "the logos could not be drawn" }

# The package manifest. The only capabilities are the microphone (practice and the tuner) and
# full trust, which a desktop program needs. The alias lets "euterpes" run from a terminal.
$escapedPublisher = [System.Security.SecurityElement]::Escape($Publisher)
$manifest = @"
<?xml version="1.0" encoding="utf-8"?>
<Package
    xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
    xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
    xmlns:uap3="http://schemas.microsoft.com/appx/manifest/uap/windows10/3"
    xmlns:uap5="http://schemas.microsoft.com/appx/manifest/uap/windows10/5"
    xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
    IgnorableNamespaces="uap uap3 uap5 rescap">

  <Identity Name="$identity" Publisher="$escapedPublisher" Version="$packageVersion" ProcessorArchitecture="x64"/>
  <Properties>
    <DisplayName>Euterpes</DisplayName>
    <PublisherDisplayName>DutraIRS</PublisherDisplayName>
    <Logo>assets\StoreLogo.png</Logo>
  </Properties>
  <Resources>
    <Resource Language="en-us"/>
  </Resources>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.19041.0" MaxVersionTested="10.0.26100.0"/>
  </Dependencies>
  <Capabilities>
    <rescap:Capability Name="runFullTrust"/>
    <DeviceCapability Name="microphone"/>
  </Capabilities>
  <Applications>
    <Application Id="Euterpes" Executable="Euterpes.exe" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="Euterpes" Description="A score writer that plays, listens and teaches."
        BackgroundColor="transparent" Square150x150Logo="assets\Square150x150Logo.png"
        Square44x44Logo="assets\Square44x44Logo.png">
        <uap:DefaultTile Wide310x150Logo="assets\Wide310x150Logo.png"
          Square310x310Logo="assets\Square310x310Logo.png"/>
      </uap:VisualElements>
      <Extensions>
        <uap3:Extension Category="windows.fileTypeAssociation">
          <uap3:FileTypeAssociation Name="lilypond">
            <uap:DisplayName>LilyPond score</uap:DisplayName>
            <uap:Logo>assets\Square44x44Logo.png</uap:Logo>
            <uap:SupportedFileTypes>
              <uap:FileType>.ly</uap:FileType>
            </uap:SupportedFileTypes>
          </uap3:FileTypeAssociation>
        </uap3:Extension>
        <uap5:Extension Category="windows.appExecutionAlias" Executable="Euterpes.exe"
          EntryPoint="Windows.FullTrustApplication">
          <uap5:AppExecutionAlias>
            <uap5:ExecutionAlias Alias="euterpes.exe"/>
          </uap5:AppExecutionAlias>
        </uap5:Extension>
      </Extensions>
    </Application>
  </Applications>
</Package>
"@
[System.IO.File]::WriteAllText((Join-Path $folder "AppxManifest.xml"), $manifest)

# MakePri: the resources index, which picks the right logo for each size and scale.
$pri = Join-Path $tool "makepri.exe"
$priConfig = Join-Path $root "build\priconfig.xml"
New-Item -ItemType Directory -Force -Path (Split-Path $priConfig) | Out-Null
& $pri createconfig /cf $priConfig /dq en-US /o | Out-Null
if ($LASTEXITCODE -ne 0) { throw "makepri createconfig failed ($LASTEXITCODE)" }
& $pri new /pr $folder /cf $priConfig /of (Join-Path $folder "resources.pri") /mn (Join-Path $folder "AppxManifest.xml") /o | Out-Null
if ($LASTEXITCODE -ne 0) { throw "makepri failed ($LASTEXITCODE)" }

# MakeAppx: the package itself, from the whole folder.
& (Join-Path $tool "makeappx.exe") pack /o /d $folder /p $package | Select-Object -Last 3
if ($LASTEXITCODE -ne 0) { throw "makeappx failed ($LASTEXITCODE)" }

# A self-signed certificate, so the package can be installed for testing.
if ($Sign) {
    $pfx = Join-Path $packages "Euterpes.pfx"
    $cert = Get-ChildItem Cert:\CurrentUser\My |
        Where-Object { $_.Subject -eq $Publisher -and $_.HasPrivateKey } | Select-Object -First 1
    if (-not $cert) {
        $cert = New-SelfSignedCertificate -Type Custom -Subject $Publisher `
            -KeyUsage DigitalSignature -FriendlyName "Euterpes Packaging" `
            -CertStoreLocation "Cert:\CurrentUser\My" `
            -TextExtension @("2.5.29.37={text}1.3.6.1.5.5.7.3.3", "2.5.29.19={text}")  # code signing
        Write-Host "Made a self-signed certificate for $Publisher in the current user's store."
    }
    $password = ConvertTo-SecureString -String "euterpes" -Force -AsPlainText
    Export-PfxCertificate -Cert $cert -FilePath $pfx -Password $password | Out-Null
    & (Join-Path $tool "signtool.exe") sign /fd SHA256 /f $pfx /p "euterpes" $package
    if ($LASTEXITCODE -ne 0) { throw "signtool failed ($LASTEXITCODE)" }
}

Write-Host "Package: $package"
