[CmdletBinding()]
param([switch]$NoBrowser, [switch]$Check)
$ErrorActionPreference = 'Stop'
Push-Location
try {
    . "$PSScriptRoot\scripts\common.ps1"
    $python = "$Root\.venv\Scripts\python.exe"
    $ready = (Test-Path $python) -and (Test-Path frontend\dist\index.html) -and (Test-Path data\current)
    if (-not $ready -and $Check) { throw 'Setup incomplete. Run setup.ps1.' }
    if (-not $ready) { & "$Root\setup.ps1" }
    if ($Check) {
        Invoke-Checked $python -c 'from geoagent.api import app; from geoagent.etl import snapshot; snapshot()'
        Write-Host 'Launcher preflight passed.'
    } elseif ($NoBrowser) { Invoke-Checked $python -m geoagent.serve --no-browser }
    else { Invoke-Checked $python -m geoagent.serve }
} finally { Pop-Location }
