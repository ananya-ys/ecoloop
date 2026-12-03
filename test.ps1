$ErrorActionPreference = 'Continue'
Set-Location -Path $PSScriptRoot
$failed = $false

Write-Host "`n=== Backend automated tests ===" -ForegroundColor Cyan
docker compose exec -T -w /app api python -m pytest tests -v
if ($LASTEXITCODE -ne 0) { $failed = $true }

Write-Host "`n=== Frontend production build ===" -ForegroundColor Cyan
docker compose exec -T frontend npm run build
if ($LASTEXITCODE -ne 0) { $failed = $true }

Write-Host "`n=== API liveness and database readiness ===" -ForegroundColor Cyan
try {
    $health = Invoke-RestMethod -Uri 'http://localhost:8001/health' -TimeoutSec 5
    $ready = Invoke-RestMethod -Uri 'http://localhost:8001/ready' -TimeoutSec 5
    $health | ConvertTo-Json -Depth 5
    $ready | ConvertTo-Json -Depth 5
} catch {
    Write-Error "Health/readiness checks failed: $($_.Exception.Message)"
    $failed = $true
}

if ($failed) {
    Write-Host "`nOne or more checks failed. Inspect with: docker compose logs --tail=150 api frontend db" -ForegroundColor Red
    exit 1
}
Write-Host "`nAll automated checks passed." -ForegroundColor Green
