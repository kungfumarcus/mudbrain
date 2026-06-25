$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')

Write-Host 'Stopping and removing volumes (fresh Postgres + MUD player data)...'
podman compose down -v
podman compose up -d --force-recreate
Write-Host 'Reset complete. Dashboard http://localhost:8000/dashboard  MUD localhost:4000'
