[CmdletBinding()]
param([switch]$Refresh, [string]$Replay)
$ErrorActionPreference = 'Stop'
Push-Location
try {
    . "$PSScriptRoot\common.ps1"
    $python = "$Root\.venv\Scripts\python.exe"
    if (-not (Test-Path $python)) { throw 'Run setup.ps1 -SkipData first.' }
    if ($Replay) { Invoke-Checked $python -m geoagent.etl --replay $Replay }
    elseif ($Refresh -or -not (Test-Path data\current)) {
        Test-GeoConnection 'gis.dallascityhall.com'
        Invoke-Checked $python -m geoagent.etl
    } else {
        Invoke-Checked $python -c 'from geoagent.etl import snapshot; snapshot()'
        Write-Host 'Existing Dallas snapshot verified. Use -Refresh to replace it.'
    }
} finally { Pop-Location }
