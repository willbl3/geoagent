[CmdletBinding()]
param([switch]$Refresh, [switch]$SkipData)
$ErrorActionPreference = 'Stop'
Push-Location
try {
    . "$PSScriptRoot\scripts\common.ps1"
    Assert-Program 'uv'
    Test-GeoConnection 'pypi.org'
    Test-GeoConnection 'files.pythonhosted.org'
    Test-GeoConnection 'registry.npmjs.org'
    Initialize-NodeRuntime
    if (Test-Path uv.lock) { Invoke-Checked uv sync --locked }
    else { Invoke-Checked uv sync }
    Push-Location frontend
    try {
        if (Test-Path package-lock.json) { Invoke-Checked npm.cmd ci --no-fund --no-audit }
        else { Invoke-Checked npm.cmd install --no-fund --no-audit }
        Invoke-Checked npm.cmd run build
    } finally { Pop-Location }
    if (-not $SkipData) { & "$Root\scripts\data.ps1" -Refresh:$Refresh }
    Write-Host 'GeoAgent setup complete.'
} finally { Pop-Location }
