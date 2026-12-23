$ErrorActionPreference = 'Stop'
$toolsDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$packageArgs = @{
  PackageName = 'uniqueoss-ing'
  Url = 'https://github.com/uniqueopensource/ING/releases/download/v0.1.2/ING-Portable.zip'
  Checksum = 'd42e8c1e35a55ee8f199d35c2620831333a6f839555dae859f8f592a2a13265c'
  ChecksumType = 'sha256'
  UnzipLocation = $toolsDir
}
Install-ChocolateyZipPackage @packageArgs
$launcher = Join-Path $toolsDir 'ing.cmd'
if (-not (Test-Path -LiteralPath $launcher -PathType Leaf)) { throw 'Expected ING launcher missing.' }
Install-BinFile -Name 'ing' -Path $launcher
