$ErrorActionPreference = 'Stop'
$root = Join-Path $PSScriptRoot '..'
$env:PYTHONPATH = Join-Path $root 'lib'

Push-Location (Join-Path $root 'mud-manager')
python -m pytest tests/ -q
if ($LASTEXITCODE -ne 0) { Pop-Location; exit $LASTEXITCODE }
Pop-Location

Push-Location (Join-Path $root 'agent-host')
python -m pytest tests/ -q
$code = $LASTEXITCODE
Pop-Location
exit $code
