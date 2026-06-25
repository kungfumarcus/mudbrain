param(
    [string]$Service = ''
)

$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')

if ($Service) {
    podman compose logs -f $Service
} else {
    podman compose logs -f
}
