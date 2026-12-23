[CmdletBinding()]
param([switch]$RightsReviewed)
$ErrorActionPreference = 'Stop'
Push-Location
try {
    . "$PSScriptRoot\common.ps1"
    . "$PSScriptRoot\review.ps1"
    if (-not $RightsReviewed) { throw 'Review docs/data-catalog.md and the source-only release files first.' }
    $receipt = Join-Path $Cache 'verified.txt'
    if (-not (Test-Path $receipt) -or (Get-Content $receipt -Raw).Trim() -ne (Get-ProjectFingerprint)) {
        throw 'No matching passing tests. Run scripts\verify.ps1 first.'
    }
    Assert-Program 'gh'
    $repo = 'willbl3/geoagent'
    $url = "https://github.com/$repo.git"
    $marker = Join-Path $Cache 'created-repo.txt'
    if ((Invoke-Checked git branch --show-current) -cne 'main') { throw 'Expected branch main.' }
    $remotes = @(Invoke-Checked git remote)
    if ($remotes.Count) {
        if (-not (Test-Path $marker)) { throw 'Refusing to publish over an existing remote.' }
        Assert-PublicationOrigin
    }
    Test-ReleaseFiles
    Test-GeoConnection 'api.github.com'
    Test-GeoConnection 'github.com'
    & gh auth status --hostname github.com *> $null
    if ($LASTEXITCODE) { throw 'GitHub authentication failed. Check gh auth status outside Codex.' }
    $user = (Invoke-Checked gh api --hostname github.com user --jq '{login,id}') | ConvertFrom-Json
    if ($user.login -cne 'willbl3' -or -not $user.id) { throw 'Expected the willbl3 GitHub account.' }
    $files = @(Get-ReleaseFiles)
    Invoke-Checked git add '--' @files
    Invoke-Checked git diff --cached --check
    if ((Get-Content $receipt -Raw).Trim() -ne (Get-ProjectFingerprint)) {
        throw 'Files changed while staging. Run verification again.'
    }
    & git diff --cached --quiet
    if ($LASTEXITCODE -eq 1) {
        $email = "$($user.id)+willbl3@users.noreply.github.com"
        Invoke-Checked git -c 'user.name=William Croteau' -c "user.email=$email" commit -m 'Build Dallas GeoAgent workspace and validation pipeline'
    } elseif ($LASTEXITCODE) { throw 'Git diff failed.' }
    Invoke-Checked gitleaks git . --redact --no-banner
    if ((Invoke-Checked git status --porcelain) -or (Get-Content $receipt -Raw).Trim() -ne (Get-ProjectFingerprint)) {
        throw 'Working tree changed. Run verification again.'
    }
    if ((Invoke-Checked git rev-list --count HEAD) -ne '1') { throw 'Review existing history before publishing.' }
    if (-not (Test-Path $marker)) {
        $created = (Invoke-Checked gh api --hostname github.com user/repos -X POST -f name=geoagent -F private=false -F auto_init=false --jq '.id')
        if ($created -notmatch '^\d+$') { throw 'No new repository ID. Inspect GitHub before proceeding.' }
        Set-Content -LiteralPath $marker -Value $created
    }
    $remote = (Invoke-Checked gh api --hostname github.com "repos/$repo" --jq '{id,full_name,visibility,default_branch}') | ConvertFrom-Json
    if ($remote.id -ne [long](Get-Content $marker) -or $remote.full_name -cne $repo -or
        $remote.visibility -ne 'public') { throw 'Unexpected repository identity or visibility.' }
    if (-not $remotes.Count) { Invoke-Checked git remote add origin $url }
    Assert-PublicationOrigin
    Invoke-Checked git -c 'credential.helper=' -c 'credential.helper=!gh auth git-credential' push --no-follow-tags -u origin refs/heads/main:refs/heads/main
    if ($remote.default_branch -ne 'main') {
        Invoke-Checked gh api --hostname github.com "repos/$repo" -X PATCH -f default_branch=main --silent
    }
    $head = Invoke-Checked gh api --hostname github.com "repos/$repo/commits/main" --jq .sha
    if ($head -ne (Invoke-Checked git rev-parse HEAD)) { throw 'Remote SHA mismatch.' }
    # Keep the CLI field list a single argument through the PowerShell wrapper.
    $view = (Invoke-Checked gh repo view "github.com/$repo" --json 'url,visibility,defaultBranchRef') | ConvertFrom-Json
    if ($view.url -cne "https://github.com/$repo" -or $view.visibility -cne 'PUBLIC' -or
        $view.defaultBranchRef.name -cne 'main') {
        throw 'Unexpected GitHub URL, visibility or default branch. Inspect the existing repository.'
    }
    $view
} finally { Pop-Location }
