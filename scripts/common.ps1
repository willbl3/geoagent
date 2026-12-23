$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root
$Cache = Join-Path $Root '.cache'
$null = New-Item -ItemType Directory -Force -Path $Cache
$env:UV_CACHE_DIR = Join-Path $Cache 'uv'
$env:UV_LINK_MODE = 'copy'
$env:npm_config_cache = Join-Path $Cache 'npm'
$env:PLAYWRIGHT_BROWSERS_PATH = Join-Path $Cache 'browsers'
$env:RTK_TELEMETRY_DISABLED = '1'
$env:PATH = "$Cache\node;$HOME\.local\bin;$env:PATH"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Assert-Program([string]$Name) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Missing $Name. Load your toolkit environment or see README.md prerequisites."
    }
}

function Invoke-Checked {
    $exe, $paramsList = $args
    if ($args.Count -eq 2) { $paramsList = @($args[1]) }
    if ($args.Count -eq 1) { $paramsList = @() }
    & $exe @paramsList
    if ($LASTEXITCODE -ne 0) { throw "$exe failed (exit $LASTEXITCODE). See diagnostic above." }
}

function Test-GeoConnection([string]$HostName) {
    $client = New-Object Net.Sockets.TcpClient
    try {
        if (-not $client.ConnectAsync($HostName,443).Wait(8000) -or -not $client.Connected) {
            throw 'timeout'
        }
        Write-Host "Connected to $HostName on port 443"
    } catch {
        throw "Cannot connect to $HostName on port 443. Check internet access and retry outside a restricted sandbox."
    } finally { $client.Dispose() }
}

function Initialize-NodeRuntime {
    if ((Get-Command node.exe -ErrorAction SilentlyContinue) -and
        (Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
        $version = [version](& node.exe -p 'process.versions.node')
        if ($version -ge [version]'22.12.0') { return }
    }
    if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') {
        throw 'Install Node.js 24 LTS with npm for your platform.'
    }
    Test-GeoConnection 'nodejs.org'
    $base = 'https://nodejs.org/dist/latest-v24.x'
    $list = (Invoke-WebRequest "$base/SHASUMS256.txt" -UseBasicParsing).Content
    if ($list -is [byte[]]) { $list = [Text.Encoding]::UTF8.GetString($list) }
    if ($list -notmatch '(?m)^([0-9a-f]{64})\s+(node-v24\.\d+\.\d+-win-x64\.zip)\s*$') {
        throw 'Unable to verify Node.js archive name.'
    }
    $expected = $Matches[1]
    $file = $Matches[2]
    $archive = Join-Path $Cache $file
    Invoke-WebRequest "$base/$file" -UseBasicParsing -OutFile $archive
    if ((Get-FileHash $archive -Algorithm SHA256).Hash -ne $expected) {
        throw 'Node.js checksum mismatch. Installation stopped.'
    }
    Expand-Archive -LiteralPath $archive -DestinationPath $Cache -Force
    $folder = Join-Path $Cache ([IO.Path]::GetFileNameWithoutExtension($file))
    Copy-Item -Path "$folder\*" -Destination (New-Item -ItemType Directory -Force "$Cache\node").FullName -Recurse -Force
    Assert-Program 'npm.cmd'
}

function Get-ProjectFingerprint {
    $files = @(Invoke-Checked git ls-files --cached --others --exclude-standard)
    $rows = foreach ($file in ($files | Sort-Object -Unique)) {
        $hash = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash
        "$hash $file"
    }
    $bytes = [Text.Encoding]::UTF8.GetBytes(($rows -join [Environment]::NewLine))
    return [BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($bytes))
}
