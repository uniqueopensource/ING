# Installs ING on Windows, or updates it. Needs neither Node.js nor Python:
#   irm https://raw.githubusercontent.com/uniqueopensource/ING/main/install.ps1 | iex
# It uses uv (https://docs.astral.sh/uv/), and gets uv first if it is missing.
& {
  $ErrorActionPreference = 'Stop'
  $bin = Join-Path $HOME '.local\bin'

  function Find-Uv {
    $found = Get-Command uv -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($found) { return $found.Source }
    $own = Join-Path $bin 'uv.exe'
    if (Test-Path $own) { return $own }
  }

  $uv = Find-Uv
  if (-not $uv) {
    Write-Host 'Getting uv...'
    # Its own process, because uv's installer refuses to run under the default execution policy.
    powershell -NoProfile -ExecutionPolicy Bypass -Command 'irm https://astral.sh/uv/install.ps1 | iex'
    $uv = Find-Uv
    if (-not $uv) { throw 'uv could not be installed. See https://docs.astral.sh/uv/ for other ways.' }
  }
  if (($env:Path -split ';') -notcontains $bin) { $env:Path = "$bin;$env:Path" }

  # These tools report progress on the error stream, which must not count as a failure.
  $ErrorActionPreference = 'Continue'
  Write-Host 'Installing ING...'
  & $uv tool install --upgrade uniqueoss-ing
  if ($LASTEXITCODE -ne 0) { throw 'ING could not be installed.' }
  & $uv tool update-shell

  Write-Host ''
  Write-Host 'ING is installed. The command is: ing'
  Write-Host 'If that is not found, open a new terminal window first.'
}
