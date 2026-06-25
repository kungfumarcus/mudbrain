$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')

podman compose up -d --force-recreate
Write-Host 'Stack up. Dashboard http://localhost:8000/dashboard  MUD localhost:4000'
