param([Parameter(Mandatory=$true)][string]$Msi,[Parameter(Mandatory=$true)][string]$OutDir)
$ErrorActionPreference = 'Stop'
$hash = (Get-FileHash -LiteralPath $Msi -Algorithm SHA256).Hash
New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
@'
# yaml-language-server: $schema=https://aka.ms/winget-manifest.version.1.9.0.schema.json
PackageIdentifier: UniqueOSS.ING
PackageVersion: 0.1.2
DefaultLocale: en-US
ManifestType: version
ManifestVersion: 1.9.0
'@ | Set-Content -Encoding utf8 (Join-Path $OutDir 'UniqueOSS.ING.yaml')
@"
# yaml-language-server: `$schema=https://aka.ms/winget-manifest.installer.1.9.0.schema.json
PackageIdentifier: UniqueOSS.ING
PackageVersion: 0.1.2
InstallerType: msi
Scope: user
InstallModes:
  - silent
  - silentWithProgress
  - interactive
Installers:
  - Architecture: x64
    InstallerUrl: https://github.com/uniqueopensource/ING/releases/download/v0.1.2/ING-Setup-0.1.2-x64.msi
    InstallerSha256: "$hash"
    ProductCode: '{8B3B109B-38F2-5A85-8EA2-5C49B51A1092}'
    AppsAndFeaturesEntries:
      - DisplayName: ING
        Publisher: UniqueOSS
        DisplayVersion: 0.1.2
        ProductCode: '{8B3B109B-38F2-5A85-8EA2-5C49B51A1092}'
        UpgradeCode: '{49581275-5B2C-54F2-B8E6-6B94B9297887}'
    Dependencies:
      PackageDependencies:
        - PackageIdentifier: Python.Python.3.13
          MinimumVersion: 3.13.0
ManifestType: installer
ManifestVersion: 1.9.0
"@ | Set-Content -Encoding utf8 (Join-Path $OutDir 'UniqueOSS.ING.installer.yaml')
@'
# yaml-language-server: $schema=https://aka.ms/winget-manifest.defaultLocale.1.9.0.schema.json
PackageIdentifier: UniqueOSS.ING
PackageVersion: 0.1.2
PackageLocale: en-US
Publisher: UniqueOSS
PublisherUrl: https://uniqueoss.com
PackageName: ING
PackageUrl: https://github.com/uniqueopensource/ING
License: Apache-2.0
LicenseUrl: https://github.com/uniqueopensource/ING/blob/v0.1.2/LICENSE
ShortDescription: Portable requirement graphs and verified local change-impact planning
Description: ING is a local requirement graph and change-impact planner. This testing release requires a separate Python runtime.
ManifestType: defaultLocale
ManifestVersion: 1.9.0
'@ | Set-Content -Encoding utf8 (Join-Path $OutDir 'UniqueOSS.ING.locale.en-US.yaml')
