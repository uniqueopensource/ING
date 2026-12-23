param([switch]$PublicBucket)
$ErrorActionPreference = 'Stop'
# This script is launched under a dedicated disposable CI standard account.
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Refusing Scoop test under an administrator token.' }
if ($identity.Name -notmatch '\\ing-ci-scoop$') { throw 'Unexpected CI account.' }
$policy = Get-ExecutionPolicy
if ($policy -ne 'RemoteSigned') { throw "Existing per-user execution policy is $policy; standard Scoop test requires RemoteSigned already configured. No policy change attempted." }
$profileDir = [Environment]::GetFolderPath([Environment+SpecialFolder]::UserProfile)
if ((Split-Path -Leaf $profileDir) -ne 'ing-ci-scoop') { throw 'Unexpected standard-user profile.' }
$env:USERPROFILE = $profileDir
$env:HOME = $profileDir
# The alternate-user token/profile was confirmed above. KnownFolder APIs on hosted
# runners can inherit cached parent-profile paths, so use only this test account's
# verified loaded profile, never the provisioning administrator's AppData.
$env:LOCALAPPDATA = Join-Path $profileDir 'AppData/Local'
$env:APPDATA = Join-Path $profileDir 'AppData/Roaming'
$env:TEMP = Join-Path $env:LOCALAPPDATA 'Temp'
New-Item -ItemType Directory -Path $env:LOCALAPPDATA,$env:APPDATA -Force | Out-Null
Write-Output "Confirmed non-admin token, existing RemoteSigned policy and isolated profile: $profileDir" 
$env:TMP = $env:TEMP
$env:RUNNER_TEMP = $env:TEMP
New-Item -ItemType Directory -Path $env:TEMP -Force | Out-Null
$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine')
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
  $gitDir = Join-Path $env:ProgramFiles 'Git/cmd'
  if (Test-Path (Join-Path $gitDir 'git.exe')) { $env:Path = "$gitDir;$env:Path" }
}
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'Required supported Git is not present in standard-user PATH.' }
if (Get-Command scoop -ErrorAction SilentlyContinue) { throw 'Unexpected preexisting Scoop installation.' }
$mainCommit = 'f5f71981bde4bfa13ea4861ea4090b29491eff77'
$coreCommit = 'fdd8f6a77e42e9650a53b0a6f033b92f263e6dc5'
function Confirm-BranchTip([string]$Url,[string]$Expected) {
  $tip=git ls-remote $Url refs/heads/master
  if ($LASTEXITCODE -ne 0 -or ($tip -split '\s+')[0] -ne $Expected) { throw "Official upstream revision drift: $Url; refresh the reviewed pin." }
}
# The official installer itself clones upstream branch tips, not custom pins.
# Verify exact current official commits immediately before and after normal install.
Confirm-BranchTip 'https://github.com/ScoopInstaller/Scoop.git' $coreCommit
Confirm-BranchTip 'https://github.com/ScoopInstaller/Main.git' $mainCommit
$installer = Join-Path $env:TEMP 'scoop-install.ps1'
Invoke-WebRequest -UseBasicParsing -Uri 'https://raw.githubusercontent.com/ScoopInstaller/Install/e983215f03f87e63e341337fe106fb5fc9c35bd1/install.ps1' -OutFile $installer
if ((Get-FileHash $installer -Algorithm SHA256).Hash.ToLowerInvariant() -ne '4d2e09ddc6deba5268dc8125f5234c16327cc3f39b104172e91fe3838ac9c639') { throw 'Official installer checksum mismatch.' }
$scoopDir=Join-Path $profileDir 'scoop'
# Normal documented invocation without RunAsAdmin, execution-policy overrides or unblocking.
$global:LASTEXITCODE=0
& $installer -ScoopDir $scoopDir
if ($LASTEXITCODE -ne 0) { throw "Official Scoop install failed: $LASTEXITCODE" }
function Confirm-InstalledRevision {
  $core=git -C "$scoopDir/apps/scoop/current" rev-parse HEAD
  if ($LASTEXITCODE -ne 0 -or $core.Trim() -ne $coreCommit) { throw 'Installed Scoop revision was not the reviewed commit.' }
  $main=git -C "$scoopDir/buckets/main" rev-parse HEAD
  if ($LASTEXITCODE -ne 0 -or $main.Trim() -ne $mainCommit) { throw 'Installed Main bucket revision was not the reviewed commit.' }
}
Confirm-InstalledRevision
$env:Path = "$scoopDir/shims;$env:Path"
if ($PublicBucket) {
  # Use only the fixed first-party public URL and reviewed exact Git commit.
  $bucketUrl='https://github.com/uniqueopensource/scoop-ing.git'
  $expected='8b2a21dfb88fe739302553145022ab6f323782cc'
  $tip=git ls-remote $bucketUrl refs/heads/main
  if ($LASTEXITCODE -ne 0 -or ($tip -split '\s+')[0] -ne $expected) { throw 'Public bucket does not match the reviewed commit.' }
  scoop bucket add uniqueoss-ing $bucketUrl
  if ($LASTEXITCODE -ne 0) { throw 'Public bucket add failed.' }
  $cloned=git -C "$scoopDir/buckets/uniqueoss-ing" rev-parse HEAD
  if ($LASTEXITCODE -ne 0 -or $cloned.Trim() -ne $expected) { throw 'Wrong public bucket cloned.' }
  $manifest=Join-Path $scoopDir 'buckets/uniqueoss-ing/bucket/ing.json'
  $actual=([IO.File]::ReadAllText($manifest)).Replace("`r`n","`n")
  $digest=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($actual))).ToLowerInvariant()
  if ($digest -ne '9059c99793b5978b51739299c40333e7c989a59cd8797f1758e465eec41449cf') { throw 'Public manifest content differs from reviewed LF Git source.' }
  $bucketName='uniqueoss-ing'
} else {
  $bucket=Join-Path $profileDir 'ing-local-bucket'
  New-Item -ItemType Directory -Path (Join-Path $bucket 'bucket') | Out-Null
  Copy-Item (Join-Path $PSScriptRoot 'ing.json') (Join-Path $bucket 'bucket/ing.json')
  git -C $bucket init
  if ($LASTEXITCODE -ne 0) { throw 'Local bucket init failed.' }
  git -C $bucket add bucket/ing.json
  if ($LASTEXITCODE -ne 0) { throw 'Local bucket staging failed.' }
  git -C $bucket -c user.name='ING qualification' -c user.email='ing-qualification@example.invalid' commit -m 'Local qualification manifest only'
  if ($LASTEXITCODE -ne 0) { throw 'Local bucket commit failed.' }
  # Scoop validates Git URL syntax before cloning. Use a normal Git file URL for
  # this exact local test bucket only; do not use the raw Windows filesystem path.
  $bucketUri = [Uri]::new([IO.Path]::GetFullPath($bucket))
  if (-not $bucketUri.IsFile -or $bucketUri.IsUnc -or $bucketUri.Host -or [IO.Path]::GetFullPath($bucketUri.LocalPath) -ne [IO.Path]::GetFullPath($bucket)) {
    throw 'Refusing any non-local or redirected bucket URI.'
  }
  $localHead = git -C $bucket rev-parse HEAD
  if ($LASTEXITCODE -ne 0) { throw 'Could not verify local bucket commit.' }
  $remoteHead = git ls-remote $bucketUri.AbsoluteUri HEAD
  if ($LASTEXITCODE -ne 0 -or ($remoteHead -split '\s+')[0] -ne $localHead.Trim()) { throw 'Local file URL does not resolve to exact local bucket commit.' }
  scoop bucket add uniqueoss-test $bucketUri.AbsoluteUri
  if ($LASTEXITCODE -ne 0) { throw 'Local test bucket add failed.' }
  $cloned = git -C "$scoopDir/buckets/uniqueoss-test" rev-parse HEAD
  if ($LASTEXITCODE -ne 0 -or $cloned.Trim() -ne $localHead.Trim()) { throw 'Wrong local bucket cloned.' }
  $bucketName='uniqueoss-test'
}
scoop install "$bucketName/ing"
if ($LASTEXITCODE -ne 0) { throw 'Scoop install failed.' }
Confirm-InstalledRevision
if ((Get-FileHash "$scoopDir/apps/ing/current/ing.pyz" -Algorithm SHA256).Hash.ToLowerInvariant() -ne '9938fe61a439d201f8f645e73476c47d5045a1802633ca46ddc9997080211659') { throw 'Installed ZIPapp digest mismatch.' }
& (Join-Path $PSScriptRoot 'smoke-ing.ps1') -ExpectedCommandDirectory (Join-Path $scoopDir 'shims')
scoop uninstall ing
if ($LASTEXITCODE -ne 0) { throw 'Scoop uninstall failed.' }
if (Get-Command ing -ErrorAction SilentlyContinue) { throw 'ING command remains after uninstall.' }
if (Test-Path "$scoopDir/apps/ing/current/ing.pyz") { throw 'Application remains after uninstall.' }
if ((Get-ExecutionPolicy) -ne $policy) { throw 'Unexpected execution-policy change.' }
Write-Output "PASS: genuine non-admin standard test account, unchanged RemoteSigned policy, official installer and reviewed upstream revisions, exact $bucketName bucket and payload, installed CLI checks and uninstall."
