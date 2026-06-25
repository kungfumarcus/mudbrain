$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')

podman compose restart mudbrain-mud-server
Write-Host 'MUD restarted (world volume mount picked up).'
