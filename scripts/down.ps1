$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')

podman compose down
Write-Host 'Stack stopped. Volumes preserved.'
