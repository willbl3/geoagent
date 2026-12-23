function Assert-PublicationOrigin {
    $expected = 'https://github.com/willbl3/geoagent.git'
    $remotes = @(Invoke-Checked git remote)
    if ($remotes.Count -ne 1 -or $remotes[0] -cne 'origin') { throw 'Expected only origin.' }
    $fetch = @(Invoke-Checked git remote get-url --all origin)
    $push = @(Invoke-Checked git remote get-url --push --all origin)
    if ($fetch.Count -ne 1 -or $push.Count -ne 1 -or
        $fetch[0] -cne $expected -or $push[0] -cne $expected) {
        throw 'Unexpected or multiple Git destinations. Review origin and Git URL rewrites.'
    }
}

function Get-ReleaseFiles {
    # Changes to the M1 publication set require explicit review.
    $expected = @(
        '.env.example', '.gitattributes', '.github/workflows/ci.yml', '.gitignore', '.python-version',
        'AGENTS.md', 'LICENSE', 'README.md', 'ROADMAP.md', 'SECURITY.md', 'STATUS.md',
        'Start-GeoAgent.cmd', 'data/registry.json', 'docs/SPEC.md',
        'docs/architecture/0001-local-workspace.md', 'docs/data-catalog.md',
        'frontend/e2e/workspace.spec.ts', 'frontend/eslint.config.js', 'frontend/index.html',
        'frontend/package-lock.json', 'frontend/package.json', 'frontend/playwright.config.ts',
        'frontend/src/MapView.tsx', 'frontend/src/main.tsx', 'frontend/src/model.ts',
        'frontend/src/style.css', 'frontend/tsconfig.json',
        'geoagent/__init__.py', 'geoagent/analysis.py', 'geoagent/api.py', 'geoagent/engine.py',
        'geoagent/etl.py', 'geoagent/planner.py', 'geoagent/serve.py', 'geoagent/sources.py',
        'geoagent/verify.py', 'pyproject.toml', 'scripts/common.ps1', 'scripts/data.ps1',
        'scripts/publish.ps1', 'scripts/review.ps1', 'scripts/verify.ps1', 'setup.ps1', 'start.ps1',
        'tests/test_core.py', 'tests/test_replay.py', 'tests/test_spatial.py', 'uv.lock'
    )
    $files = @(Invoke-Checked git ls-files --cached --others --exclude-standard)
    if ($files.Count -ne $expected.Count -or (Compare-Object $expected $files -CaseSensitive)) {
        throw 'Release paths differ from the reviewed M1 list. Inspect git ls-files before publishing.'
    }
    foreach ($file in $files) {
        if ((Get-Item -LiteralPath $file -Force).Length -gt 5MB) { throw "Oversized file: $file" }
    }
    return $files
}

function Test-ReleaseFiles {
    $files = @(Get-ReleaseFiles)
    $stage = Join-Path $Cache ("scan-" + [guid]::NewGuid())
    $null = New-Item -ItemType Directory -Path $stage
    try {
        foreach ($file in $files) {
            $target = Join-Path $stage $file
            $null = New-Item -ItemType Directory -Force -Path (Split-Path $target)
            Copy-Item -LiteralPath $file -Destination $target
        }
        Invoke-Checked gitleaks dir $stage --redact --no-banner
    } finally {
        if ((Split-Path $stage) -eq $Cache -and (Split-Path $stage -Leaf) -match '^scan-[a-f0-9-]+$') {
            Remove-Item -LiteralPath $stage -Recurse -Force
        }
    }
    Write-Host "Reviewed source allowlist ($($files.Count) files). Municipal extracts excluded."
}
