param([Parameter(Mandatory=$true)][string]$ExpectedCommandDirectory,[string]$CommandPath)
$ErrorActionPreference = 'Stop'
if (Test-Path Variable:PSNativeCommandUseErrorActionPreference) { $PSNativeCommandUseErrorActionPreference = $false }
$command = if ($CommandPath) { Get-Command -Name $CommandPath -ErrorAction Stop } else { Get-Command ing -ErrorAction Stop }
if ($command.CommandType -notin @('Application','ExternalScript')) { throw "Unexpected ING command type: $($command.CommandType)" }
$actualDir = [IO.Path]::GetFullPath((Split-Path -Parent $command.Source)).TrimEnd('\')
$expectedDir = [IO.Path]::GetFullPath($ExpectedCommandDirectory).TrimEnd('\')
if ($actualDir -ne $expectedDir) { throw "Wrong installed launcher: $($command.Source)" }
Write-Output "Installed launcher: $($command.Source)"
function Invoke-Ing {
  param([string[]]$Arguments,[int]$Expected=0)
  $output = & $command.Source @Arguments 2>&1
  $code = $LASTEXITCODE
  if ($code -ne $Expected) { throw "ING command failed ($code, expected $Expected): $($Arguments -join ' ') $output" }
  return ($output -join [Environment]::NewLine)
}
if ((Invoke-Ing -Arguments @('--version')).Trim() -ne 'ING 0.1.2') { throw 'Version mismatch' }
$root = Join-Path $env:RUNNER_TEMP ('ING smoke – 数据 ' + [Guid]::NewGuid())
New-Item -ItemType Directory -Path $root | Out-Null
Push-Location $root
try {
  $doctor = Invoke-Ing -Arguments @('doctor') | ConvertFrom-Json
  if (-not $doctor.python_supported -or -not $doctor.workspace_readable) { throw 'Runtime not supported' }
  $doctor | ConvertTo-Json
  Invoke-Ing -Arguments @('init','--project','windows-package-test','--out','work.ing','--portable-output')
  [IO.File]::WriteAllText((Join-Path $root 'report.txt'),'Local work',[Text.Encoding]::UTF8)
  Invoke-Ing -Arguments @('validate','work.ing')
  Invoke-Ing -Arguments @('snapshot','work.ing','--out','baseline.json','--portable-output')
  Invoke-Ing -Arguments @('verify','baseline.json')
  Invoke-Ing -Arguments @('plan','baseline.json','work.ing','--format','json','--out','plan.json','--portable-output')
  $plan = Get-Content -Raw plan.json | ConvertFrom-Json
  if ($plan.counts.reuse -ne 1 -or $plan.counts.redo -ne 0 -or $plan.counts.review -ne 0) { throw 'Unexpected plan counts' }
  Invoke-Ing -Arguments @('check-plan','baseline.json','work.ing','plan.json')
  $before = (Get-FileHash plan.json -Algorithm SHA256).Hash
  Invoke-Ing -Arguments @('plan','baseline.json','work.ing','--format','json','--out','plan.json','--portable-output') -Expected 2
  if ((Get-FileHash plan.json -Algorithm SHA256).Hash -ne $before) { throw 'Existing output changed' }
  [IO.File]::WriteAllText((Join-Path $root 'report.txt'),'Updated local work',[Text.Encoding]::UTF8)
  Invoke-Ing -Arguments @('check-plan','baseline.json','work.ing','plan.json') -Expected 5
  Write-Output 'PASS: exact installed entry point, Unicode/spaced folder, version, runtime, graph validation, snapshot, plan, no overwrite and stale evidence detection.'
} finally { Pop-Location }
