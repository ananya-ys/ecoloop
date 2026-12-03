# End-to-end API smoke test against the running local Compose stack.
# Creates a one-off operator, exercises core workflow, and does not delete any data.
$ErrorActionPreference = 'Stop'
$base = 'http://localhost:8001'
$api = "$base/api/v1"

$health = Invoke-RestMethod "$base/health"
if ($health.status -ne 'ok') { throw 'API liveness check failed.' }
$ready = Invoke-RestMethod "$base/ready"
if ($ready.status -ne 'ready') { throw 'Database readiness check failed.' }

$suffix = [Guid]::NewGuid().ToString('N').Substring(0,10)
$credentials = @{ email = "smoke.$suffix@example.com"; full_name = 'ECO-LOOP Smoke Test'; password = "Smoke-Test-$suffix-2026"; role = 'operator' }
$registered = Invoke-RestMethod -Method Post -Uri "$api/auth/register" -ContentType 'application/json' -Body ($credentials | ConvertTo-Json)
$loginBody = @{ email = $credentials.email; password = $credentials.password } | ConvertTo-Json
$login = Invoke-RestMethod -Method Post -Uri "$api/auth/login" -ContentType 'application/json' -Body $loginBody
$headers = @{ Authorization = "Bearer $($login.access_token)" }

$recordBody = @{ scope = 'smoke'; category = 'cardboard'; quantity_kg = 12.5; observed_at = (Get-Date).ToUniversalTime().ToString('o') } | ConvertTo-Json
$record = Invoke-RestMethod -Method Post -Uri "$api/waste-records" -Headers $headers -ContentType 'application/json' -Body $recordBody
$readBack = Invoke-RestMethod -Uri "$api/waste-records?scope=smoke" -Headers $headers
if (-not ($readBack | Where-Object { $_.id -eq $record.id })) { throw 'Waste record was not returned after creation.' }

$forecastBody = @{ scope = 'north'; horizon_days = 3; category = 'cardboard' } | ConvertTo-Json
$forecasts = Invoke-RestMethod -Method Post -Uri "$api/forecasts" -Headers $headers -ContentType 'application/json' -Body $forecastBody
if ($forecasts.Count -ne 3) { throw "Expected three forecast rows; received $($forecasts.Count)." }

$pointBody = @{ name = "Smoke Point $suffix"; latitude = 12.9716; longitude = 77.5946; capacity_kg = 300; service_minutes = 15 } | ConvertTo-Json
$point = Invoke-RestMethod -Method Post -Uri "$api/collection-points" -Headers $headers -ContentType 'application/json' -Body $pointBody
$scheduleBody = @{ scope = 'north'; forecast_ids = @($forecasts[0].id) } | ConvertTo-Json
$schedules = Invoke-RestMethod -Method Post -Uri "$api/schedules" -Headers $headers -ContentType 'application/json' -Body $scheduleBody
if ($schedules.Count -lt 1) { throw 'No schedules were generated.' }
$routeBody = @{ schedule_ids = @($schedules | ForEach-Object { $_.id }); start_latitude = 12.9716; start_longitude = 77.5946 } | ConvertTo-Json
$route = Invoke-RestMethod -Method Post -Uri "$api/routes" -Headers $headers -ContentType 'application/json' -Body $routeBody
if ($route.stop_order.Count -lt 1) { throw 'Routing returned no stops.' }

$recovery = Invoke-RestMethod -Method Post -Uri "$api/recovery/$($record.id)" -Headers $headers
$stakeBody = @{ name = "Smoke Cardboard Recycler $suffix"; stakeholder_type = 'recycler'; accepted_categories = @('cardboard'); capacity_kg = 1000 } | ConvertTo-Json
$stakeholder = Invoke-RestMethod -Method Post -Uri "$api/stakeholders" -Headers $headers -ContentType 'application/json' -Body $stakeBody
$matches = Invoke-RestMethod -Method Post -Uri "$api/matching/$($recovery.id)" -Headers $headers
$dashboard = Invoke-RestMethod -Uri "$api/dashboard" -Headers $headers

[pscustomobject]@{
    API = 'PASS'
    Authentication = 'PASS'
    WasteCreateAndRead = 'PASS'
    ForecastRows = $forecasts.Count
    ScheduleRows = $schedules.Count
    RouteStatus = $route.status
    RouteStops = $route.stop_order.Count
    Recovery = $recovery.pathway
    StakeholderCreated = $stakeholder.name
    PotentialMatches = $matches.matches.Count
    DashboardWasteRecords = $dashboard.metrics.waste_records
} | Format-List
Write-Host 'Smoke test passed. This run added test records and did not delete existing data.' -ForegroundColor Green
