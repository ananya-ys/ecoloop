param(
    [switch]$SkipClassifierWarmup
)

$ErrorActionPreference = 'Stop'
Set-Location -Path $PSScriptRoot

Write-Host "`n=== ECO-LOOP local setup ===" -ForegroundColor Cyan

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "Docker CLI was not found. Install Docker Desktop and open it before rerunning setup.ps1."
}

docker info *> $null
if ($LASTEXITCODE -ne 0) {
    throw "Docker Engine is not ready. Open Docker Desktop, wait until it says Running, then rerun this script."
}

if (-not (Test-Path '.env')) {
    Copy-Item '.env.example' '.env'
    $bytes = New-Object byte[] 48
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    $secret = [Convert]::ToBase64String($bytes).Replace('+','-').Replace('/','_').TrimEnd('=')
    $text = Get-Content '.env' -Raw
    $text = $text.Replace('replace-with-random-generated-secret', $secret)
    Set-Content -Path '.env' -Value $text -Encoding ascii -NoNewline
    Write-Host 'Created a local .env file with a generated signing secret.' -ForegroundColor Green
} else {
    Write-Host 'Keeping the existing .env file.' -ForegroundColor Yellow
}


# Force this fresh local project onto unused alternate host ports. This makes it
# possible to keep the previous ECO-LOOP copy running while validating this one.
function Set-EnvEntry([string]$Key, [string]$Value) {
    $lines = @(Get-Content '.env')
    $pattern = '^' + [regex]::Escape($Key) + '='
    $found = $false
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -match $pattern) {
            $lines[$i] = "$Key=$Value"
            $found = $true
        }
    }
    if (-not $found) { $lines += "$Key=$Value" }
    Set-Content -Path '.env' -Value $lines -Encoding ascii
}
Set-EnvEntry 'POSTGRES_HOST_PORT' '5435'
Set-EnvEntry 'API_HOST_PORT' '8001'
Set-EnvEntry 'FRONTEND_HOST_PORT' '5174'
Set-EnvEntry 'CORS_ORIGINS' 'http://localhost:5174'
Set-EnvEntry 'DATABASE_URL' 'postgresql+psycopg://ecoloop:ecoloop@localhost:5435/ecoloop'
Set-EnvEntry 'WASTE_CLASSIFIER_MODEL' 'prithivMLmods/Trash-Net'

Write-Host "`nBuilding and starting PostgreSQL, API, and frontend..." -ForegroundColor Cyan
docker compose up -d --build
if ($LASTEXITCODE -ne 0) {
    docker compose ps -a
    docker compose logs --tail=100 api db frontend
    throw "Docker Compose could not start. Review the service logs above. No volumes were deleted."
}

$deadline = (Get-Date).AddMinutes(5)
$ready = $false
while ((Get-Date) -lt $deadline) {
    try {
        $health = Invoke-RestMethod -Uri 'http://localhost:8001/health' -TimeoutSec 3
        $readiness = Invoke-RestMethod -Uri 'http://localhost:8001/ready' -TimeoutSec 3
        if ($health.status -eq 'ok' -and $readiness.status -eq 'ready') {
            $ready = $true
            break
        }
    } catch {
        Start-Sleep -Seconds 3
    }
}

if (-not $ready) {
    docker compose ps -a
    docker compose logs --tail=150 api db
    throw "The API/database did not become ready within five minutes. See the logs above. No volumes were deleted."
}

Write-Host "`nLoading repeat-safe synthetic demo data..." -ForegroundColor Cyan
docker compose exec -T api python -m scripts.seed_demo
if ($LASTEXITCODE -ne 0) {
    docker compose logs --tail=120 api
    throw "Demo data seeding failed. See the API logs above."
}

if (-not $SkipClassifierWarmup) {
    Write-Host "`nDownloading the six-class waste model into a persistent local cache (first run can be large)..." -ForegroundColor Cyan
    docker compose exec -T api python -m scripts.warm_classifier
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "The waste-classification model could not be downloaded. The application and non-image features remain available, but classification will return a clear 503 until model download/access is fixed. Check network access and rerun: docker compose exec api python -m scripts.warm_classifier"
    }
}

Write-Host "`nECO-LOOP is ready." -ForegroundColor Green
Write-Host 'Frontend:  http://localhost:5174'
Write-Host 'Swagger:   http://localhost:8001/docs'
Write-Host 'Health:    http://localhost:8001/health'
Write-Host 'Readiness: http://localhost:8001/ready'
Write-Host "`nRegister a local operator account in the frontend. The demo data is synthetic."
Write-Host 'Run .\test.ps1 to execute backend tests and build the frontend.'
