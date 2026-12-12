[CmdletBinding()]
param([switch]$CheckOnly, [switch]$NoBrowser)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$projectName = 'querymind-desktop'

function Find-Docker {
    $command = Get-Command docker -ErrorAction SilentlyContinue
    if ($command) { return $command.Source }
    foreach ($candidate in @(
        "$env:ProgramFiles\Docker\Docker\resources\bin\docker.exe",
        "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin\docker.exe"
    )) { if (Test-Path -LiteralPath $candidate) { return $candidate } }
    return $null
}

function Invoke-Docker {
    & $script:dockerPath @args
    if ($LASTEXITCODE -ne 0) { throw "Docker could not finish '$($args[0])'. Check the message above and rerun Start QueryMind." }
}

function New-RandomValue([int]$Length, [switch]$Base64Url) {
    $bytes = New-Object byte[] $Length
    $generator = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $generator.GetBytes($bytes) } finally { $generator.Dispose() }
    if ($Base64Url) { return [Convert]::ToBase64String($bytes).Replace('+', '-').Replace('/', '_') }
    return -join ($bytes | ForEach-Object { $_.ToString('x2') })
}

try {
    if (-not (Test-Path -LiteralPath (Join-Path $projectRoot 'docker-compose.yml'))) { throw 'Keep this script inside the complete QueryMind project folder.' }
    $script:dockerPath = Find-Docker
    if ($CheckOnly) {
        Write-Host "Project: $projectRoot"
        Write-Host "Docker installed: $([bool]$script:dockerPath)"
        Write-Host "WinGet available: $([bool](Get-Command winget -ErrorAction SilentlyContinue))"
        Write-Host "Saved configuration: $(Test-Path -LiteralPath (Join-Path $projectRoot '.env'))"
        if ($script:dockerPath) {
            Invoke-Docker compose version
            & $script:dockerPath info --format '{{.OSType}}'
            if ($LASTEXITCODE -ne 0) { throw 'Docker is installed but not running. Open Docker Desktop, then rerun Start QueryMind.' }
        }
        exit 0
    }

    if (-not $script:dockerPath) {
        if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { throw 'Install Windows App Installer from Microsoft Store to enable WinGet, then rerun Start QueryMind. Alternatively install Docker Desktop from https://www.docker.com/products/docker-desktop/.' }
        Write-Host 'Installing Docker Desktop. Windows may ask for administrator approval.'
        & winget install --id Docker.DockerDesktop --exact --source winget --accept-source-agreements --accept-package-agreements
        if ($LASTEXITCODE -in @(3010, 1641)) { throw 'Docker was installed. Restart Windows, then run Start QueryMind again.' }
        if ($LASTEXITCODE -ne 0) { throw 'Docker installation did not finish. Complete its Windows/WSL setup, restart if requested, then rerun Start QueryMind.' }
        $script:dockerPath = Find-Docker
        if (-not $script:dockerPath) { throw 'Docker was installed. Restart Windows, then run Start QueryMind again.' }
    }

    $endpoint = (& $script:dockerPath context inspect --format '{{.Endpoints.docker.Host}}' 2>$null)
    if ($LASTEXITCODE -ne 0 -or $endpoint -notmatch '^npipe://') { throw 'Select a local Docker Desktop context before continuing. Setup will not change a remote Docker server.' }
    & $script:dockerPath info --format '{{.OSType}}' *> $null
    if ($LASTEXITCODE -ne 0) {
        $desktop = @("$env:LOCALAPPDATA\Programs\DockerDesktop\Docker Desktop.exe", "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe") | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
        if (-not $desktop) { throw 'Open Docker Desktop and complete its first-run setup, then rerun Start QueryMind.' }
        Start-Process -FilePath $desktop -WindowStyle Hidden
        Write-Host 'Waiting for Docker Desktop. Complete any first-run Windows or WSL prompts.'
        $deadline = (Get-Date).AddMinutes(3)
        do {
            Start-Sleep -Seconds 5
            & $script:dockerPath info --format '{{.OSType}}' *> $null
            if ($LASTEXITCODE -eq 0) { break }
        } while ((Get-Date) -lt $deadline)
        if ($LASTEXITCODE -ne 0) { throw 'Docker is not ready. Finish its WSL/virtualization setup or restart Windows if requested, then rerun Start QueryMind.' }
    }
    $osType = & $script:dockerPath info --format '{{.OSType}}'
    if ($osType -ne 'linux') { throw 'Switch Docker Desktop to Linux containers, then rerun Start QueryMind.' }
    Invoke-Docker compose version

    # Refuse to replace an existing local development installation or occupy its ports.
    foreach ($port in @(3000, 8000)) {
        $occupied = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
        if ($occupied) {
            $owned = & $script:dockerPath ps --filter "label=com.docker.compose.project=$projectName" --filter "publish=$port" --format '{{.ID}}'
            if (-not $owned) { throw "Port $port is already used by another application or QueryMind installation. This setup will not stop or replace it." }
        }
    }
    $environmentFile = Join-Path $projectRoot '.env'
    if (-not (Test-Path -LiteralPath $environmentFile)) {
        $config = @(
            "MYSQL_ROOT_PASSWORD=$(New-RandomValue 24)",
            "APP_DB_PASSWORD=$(New-RandomValue 24)",
            "QUERY_DB_PASSWORD=$(New-RandomValue 24)",
            "CONNECTION_ENCRYPTION_KEY=$(New-RandomValue 32 -Base64Url)",
            'OLLAMA_MODEL=llama3.2:3b', 'EMBEDDING_MODEL=nomic-embed-text',
            'PUBLIC_ORIGIN=http://localhost:3000', 'REGISTRATION_ENABLED=true', ''
        ) -join "`n"
        # CreateNew prevents an existing secrets file from being overwritten.
        $file = [System.IO.File]::Open($environmentFile, [System.IO.FileMode]::CreateNew)
        try {
            $encoded = [System.Text.Encoding]::UTF8.GetBytes($config)
            $file.Write($encoded, 0, $encoded.Length)
        } finally { $file.Dispose() }
        Write-Host 'Created private local configuration. Existing configuration is always kept.'
    }

    Push-Location $projectRoot
    try {
        Invoke-Docker compose -p $projectName config --quiet
        Write-Host 'Preparing QueryMind, databases, search and local models. The first download/build can take several minutes.'
        Invoke-Docker compose -p $projectName up --build --detach --wait --wait-timeout 1800
        Invoke-Docker compose -p $projectName exec -T backend python -c 'import urllib.request; urllib.request.urlopen("http://localhost:8000/api/health/ready", timeout=30); print("All required services are ready.")'
    } finally { Pop-Location }
    $response = Invoke-WebRequest -Uri 'http://localhost:3000' -UseBasicParsing -TimeoutSec 30
    if ($response.StatusCode -ne 200) { throw 'The frontend is not ready. Rerun Start QueryMind after checking Docker Desktop.' }
    Write-Host 'QueryMind is ready: http://localhost:3000'
    Write-Host 'Create your account in the browser. Saved data and model downloads are kept in Docker volumes.'
    if (-not $NoBrowser) { Start-Process 'http://localhost:3000' }
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
