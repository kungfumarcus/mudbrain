param(
    [ValidateSet('all', 'mud', 'manager', 'agent')]
    [string]$Target = 'all'
)

$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')

function Build-Mud {
    Write-Host 'Building mudbrain-mud-server...'
    podman build -f mud-server/Dockerfile -t mudbrain-mud-server:latest mud-server
}

function Build-Manager {
    Write-Host 'Building mudbrain-mud-manager...'
    podman build -f mud-manager/Dockerfile -t mudbrain-mud-manager:latest .
}

function Build-Agent {
    Write-Host 'Building mudbrain-agent-host...'
    podman build -f agent-host/Dockerfile -t mudbrain-agent-host:latest .
}

switch ($Target) {
    'mud'     { Build-Mud }
    'manager' { Build-Manager }
    'agent'   { Build-Agent }
    'all'     { Build-Mud; Build-Manager; Build-Agent }
}

Write-Host "Build complete ($Target). Images updated; running containers unchanged until up/recreate."
