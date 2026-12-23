param([Parameter(Mandatory=$true)][string]$PythonDir)
$ErrorActionPreference = 'Stop'
# A disposable CI standard account, never the owner device.
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Refusing elevated setup qualification.' }
if ($identity.Name -notmatch '\\ing-ci-exe$') { throw 'Unexpected CI account.' }
$profileDir = [Environment]::GetFolderPath([Environment+SpecialFolder]::UserProfile)
if ((Split-Path -Leaf $profileDir) -ne 'ing-ci-exe') { throw 'Unexpected standard-user profile.' }
$env:USERPROFILE = $profileDir
$env:HOME = $profileDir
$env:LOCALAPPDATA = Join-Path $profileDir 'AppData/Local'
$env:APPDATA = Join-Path $profileDir 'AppData/Roaming'
$env:TEMP = Join-Path $env:LOCALAPPDATA 'Temp'
$env:TMP = $env:TEMP
$env:RUNNER_TEMP = $env:TEMP
New-Item -ItemType Directory -Path $env:LOCALAPPDATA,$env:APPDATA,$env:TEMP -Force | Out-Null
# A separately provisioned Python runtime already in the hosted tool cache;
# supply only the disposable test process PATH, never modify registry PATH.
if ([IO.Path]::GetFullPath($PythonDir) -notmatch '^C:\\hostedtoolcache\\windows\\Python\\[0-9.]+\\x64$' -or -not (Test-Path (Join-Path $PythonDir 'python.exe') -PathType Leaf)) { throw 'Unexpected external Python runtime location.' }
$env:Path = "$PythonDir;" + [Environment]::GetEnvironmentVariable('Path','Machine')
$python = Join-Path $PythonDir 'python.exe'
& $python --version
if ($LASTEXITCODE -ne 0) { throw 'External Python runtime unavailable under standard account.' }
$setup = Join-Path $PSScriptRoot 'ING-Setup-0.1.2-x64.exe'
$dir = Join-Path $env:LOCALAPPDATA 'UniqueOSS ING'
$programs = Join-Path $env:APPDATA 'Microsoft/Windows/Start Menu/Programs'
$desktopLink = Join-Path $programs 'ING Desktop.lnk'
$docsLink = Join-Path $programs 'ING Documentation.lnk'
if ((Test-Path $dir) -or (Test-Path $desktopLink) -or (Test-Path $docsLink) -or (Get-Command ing -ErrorAction SilentlyContinue)) { throw 'Unexpected preexisting ING files or entry points.' }
function Get-RawRegistryPath([Microsoft.Win32.RegistryKey]$Hive,[string]$Subkey) {
  $key = $Hive.OpenSubKey($Subkey)
  if (-not $key) { return [pscustomobject]@{Kind='Missing';Value=$null} }
  try {
    if ($key.GetValueNames() -notcontains 'Path') { return [pscustomobject]@{Kind='Missing';Value=$null} }
    return [pscustomobject]@{
      Kind=[string]$key.GetValueKind('Path')
      Value=$key.GetValue('Path',$null,[Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
    }
  } finally { $key.Close() }
}
$machineKey='SYSTEM\CurrentControlSet\Control\Session Manager\Environment'
$rawUserBefore=Get-RawRegistryPath ([Microsoft.Win32.Registry]::CurrentUser) 'Environment'
$rawMachineBefore=Get-RawRegistryPath ([Microsoft.Win32.Registry]::LocalMachine) $machineKey
$userPathBefore=[string][Environment]::GetEnvironmentVariable('Path','User')
$machinePathBefore=[string][Environment]::GetEnvironmentVariable('Path','Machine')
$processPathBefore=$env:Path
$policyBefore=Get-ExecutionPolicy -List | Out-String
function Assert-Unchanged([string]$Phase) {
  $u=Get-RawRegistryPath ([Microsoft.Win32.Registry]::CurrentUser) 'Environment'
  $m=Get-RawRegistryPath ([Microsoft.Win32.Registry]::LocalMachine) $machineKey
  if ($u.Kind -cne $rawUserBefore.Kind -or [string]$u.Value -cne [string]$rawUserBefore.Value -or [string][Environment]::GetEnvironmentVariable('Path','User') -cne $userPathBefore) { throw "$Phase changed original user PATH." }
  if ($m.Kind -cne $rawMachineBefore.Kind -or [string]$m.Value -cne [string]$rawMachineBefore.Value -or [string][Environment]::GetEnvironmentVariable('Path','Machine') -cne $machinePathBefore) { throw "$Phase changed original machine PATH." }
  if ($env:Path -cne $processPathBefore) { throw "$Phase changed original test process PATH." }
  if ((Get-ExecutionPolicy -List | Out-String) -cne $policyBefore) { throw "$Phase changed execution policy." }
}
function Assert-NoSetupTemp {
  if (Get-ChildItem -LiteralPath $env:TEMP -Directory -Filter 'ING-Setup-*' -ErrorAction Stop) { throw 'Installer left temporary files.' }
}
Assert-NoSetupTemp
# Invalid launcher options are rejected before any setup action.
& $setup --not-an-option
if ($LASTEXITCODE -ne 2 -or (Test-Path $dir)) { throw 'Unexpected invalid-option behavior.' }
Assert-NoSetupTemp
Assert-Unchanged 'Invalid option'
$p=Start-Process -FilePath $setup -ArgumentList '--quiet' -Wait -PassThru
if ($p.ExitCode -ne 0) { throw "EXE install failed with code $($p.ExitCode)." }
Assert-NoSetupTemp
Assert-Unchanged 'Install'
if ((Get-FileHash "$dir/ing.pyz" -Algorithm SHA256).Hash.ToLowerInvariant() -ne '9938fe61a439d201f8f645e73476c47d5045a1802633ca46ddc9997080211659') { throw 'Installed application digest mismatch.' }
if ((Get-FileHash "$dir/LICENSE" -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30') { throw 'Installed application license mismatch.' }
if ((-not (Test-Path $desktopLink -PathType Leaf)) -or (-not (Test-Path $docsLink -PathType Leaf))) { throw 'Expected per-user Start Menu shortcuts missing.' }
$shell=New-Object -ComObject WScript.Shell
$desk=$shell.CreateShortcut($desktopLink)
$docs=$shell.CreateShortcut($docsLink)
if ($desk.TargetPath -ne (Join-Path $dir 'Open ING.cmd') -or $docs.TargetPath -ne (Join-Path $dir 'README.md')) { throw 'Incorrect shortcut targets.' }
$cli=Join-Path $dir 'ing.cmd'
$runtime=& $cli doctor | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or -not $runtime.python_supported) { throw 'Installed runtime check failed.' }
Write-Output ('Actual external runtime Python '+$runtime.runtime)
& (Join-Path $PSScriptRoot 'smoke-ing.ps1') -ExpectedCommandDirectory $dir -CommandPath $cli
if (Get-Command ing -ErrorAction SilentlyContinue) { throw 'Unexpected PATH launcher.' }
$log=Join-Path $env:TEMP 'ing-uninstall.log'
$arguments=@('/x','{8B3B109B-38F2-5A85-8EA2-5C49B51A1092}','/qn','/norestart','/l*v',('"{0}"' -f $log))
$p=Start-Process -FilePath (Join-Path $env:WINDIR 'System32/msiexec.exe') -ArgumentList $arguments -Wait -PassThru
if ($p.ExitCode -ne 0) { Get-Content $log -Tail 80; throw "Uninstall failed: $($p.ExitCode)" }
if ((Test-Path "$dir/ing.pyz") -or (Test-Path $desktopLink) -or (Test-Path $docsLink)) { throw 'Installed application files or shortcuts remain.' }
Assert-NoSetupTemp
Assert-Unchanged 'Uninstall'
Write-Output 'PASS: genuine standard user, exact EXE installed exact MSI and license; CLI smoke; no PATH or execution policy modifications; normal product uninstall; temporary installer cleanup.'
exit 0
