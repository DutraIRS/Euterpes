# Build the Microsoft Store package (MSIX) from the PyInstaller folder.
# Usage: powershell -ExecutionPolicy Bypass -File packaging\make_msix.ps1 [-Sign]
# Requires: dist\Euterpes (build.ps1 first), Windows SDK (makeappx, makepri, signtool).
param(
    [switch]$Sign
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$version = & .\.venv\Scripts\python.exe -c "import euterpes; print(euterpes.__version__)"
$identity = "31733IagoDutra.Euterpes"
$folder = "dist\msix-staging\Euterpes"
$packages = "dist\msix"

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

New-Item -ItemType Directory -Force -Path $folder, $packages | Out-Null

# The program, copied into the flat layout an MSIX expects, with its tile icons.
Copy-Item "dist\Euterpes\*" $folder -Recurse -Force
New-Item -ItemType Directory -Force -Path "$folder\assets" | Out-Null
Copy-Item "euterpes\resources\icon-256.png" "$folder\assets\icon-256.png" -Force
Copy-Item "euterpes\resources\icon.ico" "$folder\assets\icon.ico" -Force

# The package manifest. The capabilities are only the ones the program uses:
# microphone (practice and tuner), musicLibrary and picturesLibrary (import and export).
$manifest = @"
<?xml version="1.0" encoding="utf-8"?>
<Package
    xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
    xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
    xmlns:uap3="http://schemas.microsoft.com/appx/manifest/uap/windows10/3"
    xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities">

  <Identity Name="$identity" Version="$version.0" ProcessorArchitecture="x64"/>
  <Properties>
    <DisplayName>Euterpes</DisplayName>
    <PublisherDisplayName>Iago Dutra</PublisherDisplayName>
    <Logo>assets\icon-256.png</Logo>
  </Properties>
  <Resources>
    <Resource Language="en"/>
    <Resource Language="ar"/>
    <Resource Language="de"/>
    <Resource Language="es"/>
    <Resource Language="fr"/>
    <Resource Language="it"/>
    <Resource Language="ja"/>
    <Resource Language="ko"/>
    <Resource Language="pt-BR"/>
    <Resource Language="ru"/>
    <Resource Language="zh-CN"/>
  </Resources>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.19041.0" MaxVersionTested="10.0.26100.0"/>
  </Dependencies>
  <Capabilities>
    <DeviceCapability Name="microphone"/>
    <rescap:Capability Name="runFullTrust"/>
  </Capabilities>
  <Applications>
    <Application Id="Euterpes" Executable="Euterpes.exe" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="Euterpes" Description="A score writer that plays, listens and teaches."
        BackgroundColor="transparent" Square150x150Logo="assets\icon-256.png" Square44x44Logo="assets\icon-256.png">
        <uap:DefaultTile Wide310x150Logo="assets\icon-256.png" Square310x310Logo="assets\icon-256.png"/>
      </uap:VisualElements>
      <Extensions>
        <uap3:Extension Category="windows.fileTypeAssociation">
          <uap3:FileTypeAssociation Name="lilypond">
            <uap:SupportedFileTypes>
              <uap:FileType>.ly</uap:FileType>
            </uap:SupportedFileTypes>
          </uap3:FileTypeAssociation>
        </uap3:Extension>
      </Extensions>
    </Application>
  </Applications>
</Package>
"@
$manifest | Out-File -FilePath "$folder\AppxManifest.xml" -Encoding utf8

# A mapping file, so makeappx takes only what the package needs.
$map = @"
[Files]
"$folder\AppxManifest.xml"     "AppxManifest.xml"
"$folder\resources.pri"        "resources.pri"
"$folder\assets\icon-256.png"  "assets\icon-256.png"
"$folder\assets\icon.ico"      "assets\icon.ico"
"@
Get-ChildItem $folder -Exclude AppxManifest.xml, resources.pri, assets |
    ForEach-Object { $map += "`n`"$($_.FullName)`" `"$($_.Name)`"" }
Get-ChildItem "$folder\_internal" -ErrorAction SilentlyContinue |
    ForEach-Object { $map += "`n`"$($_.FullName)`" `"_internal\$($_.Name)`"" }
$mapPath = "build\msix-mapping.txt"
$map | Out-File -FilePath $mapPath -Encoding ascii

# MakePri: the resources index (languages, tiles).
$pri = Join-Path $tool "makepri.exe"
$prifile = Join-Path $tool "makepri.exe.config"
& $pri new /pr $folder /cf $prifile /of (Join-Path $folder "resources.pri") /mf appx /o
if ($LASTEXITCODE -ne 0) { Write-Warning "makepri failed ($LASTEXITCODE); continuing without a resources index" }

# MakeAppx: the package itself.
& (Join-Path $tool "makeappx.exe") pack /o /f $mapPath /p "$packages\Euterpes-$version.msix"
if ($LASTEXITCODE -ne 0) { throw "makeappx failed ($LASTEXITCODE)" }

# A self-signed certificate, so the package can be installed for testing.
if ($Sign) {
    $cert = Get-ChildItem Cert:\CurrentUser\My |
        Where-Object { $_.Subject -match "Euterpes" -and $_.HasPrivateKey } | Select-Object -First 1
    if (-not $cert) {
        $cert = New-SelfSignedCertificate -Type Custom -Subject "CN=Euterpes, O=Iago Dutra, C=BR" `
            -KeyUsage DigitalSignature -FriendlyName "Euterpes Packaging" `
            -CertStoreLocation "Cert:\CurrentUser\My" `
            -TextExtension @("2.5.29.37={text}1.3.6.1.4.1.311.10.3.13", "2.5.29.19={text}")
        $password = ConvertTo-SecureString -String "euterpes" -Force -AsPlainText
        Export-PfxCertificate -Cert $cert -FilePath "$packages\Euterpes.pfx" -Password $password
        Write-Host "Made a self-signed certificate; import dist\msix\Euterpes.pfx (Local Machine, Trusted People) to install."
    }
    & (Join-Path $tool "signtool.exe") sign /fd SHA256 /a /f "$packages\Euterpes.pfx" /p "euterpes" `
        "$packages\Euterpes-$version.msix"
    if ($LASTEXITCODE -ne 0) { throw "signtool failed ($LASTEXITCODE)" }
}

Write-Host "Package: $packages\Euterpes-$version.msix"
