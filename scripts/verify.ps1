[CmdletBinding()]
param([switch]$UseExisting)
$ErrorActionPreference = 'Stop'
Push-Location
try {
    . "$PSScriptRoot\common.ps1"
    . "$PSScriptRoot\review.ps1"
    Assert-Program 'git'
    Assert-Program 'gitleaks'
    $receipt = Join-Path $Cache 'verified.txt'
    Set-Content -LiteralPath $receipt -Value 'pending'
    if ($UseExisting) {
        $before = Get-ProjectFingerprint
        Invoke-Checked uv sync --locked --check
        Assert-Program 'node.exe'
        Assert-Program 'npm.cmd'
        if (-not (Test-Path frontend\package-lock.json)) { throw 'Missing npm lockfile.' }
        Invoke-Checked npm.cmd --prefix frontend ls --all --silent | Out-Null
        Invoke-Checked npm.cmd --prefix frontend run build
    } else {
        & "$Root\setup.ps1"
        $before = Get-ProjectFingerprint
    }
    $env:PATH = "$Root\.venv\Scripts;$env:PATH"
    $env:GEOAGENT_PORT = '8765'
    Invoke-Checked uv run --locked ruff check .
    Invoke-Checked uv run --locked pytest -q
    Invoke-Checked uv run --locked python -m geoagent.verify
    Invoke-Checked "$Root\Start-GeoAgent.cmd" -Check
    Push-Location frontend
    try {
        Invoke-Checked npm.cmd run lint
        if (-not $UseExisting) {
            Invoke-Checked "$Root\frontend\node_modules\.bin\playwright.cmd" install chromium --only-shell
        }
        Invoke-Checked npm.cmd test
    } finally { Pop-Location }
    Test-ReleaseFiles
    $after = Get-ProjectFingerprint
    if ($before -ne $after) { throw 'Files changed during verification. Inspect changes and run again.' }
    Set-Content -LiteralPath $receipt -Value $after
    Write-Host 'Local checks passed. Review git status, source rights, and lockfiles before publishing.'
} finally { Pop-Location }
