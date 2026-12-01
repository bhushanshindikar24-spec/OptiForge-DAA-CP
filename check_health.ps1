$ErrorActionPreference = "SilentlyContinue"

Write-Host "=== OptiForge Health Status Check ===" -ForegroundColor Cyan

$allCriticalOk = $true

# 1. llama.cpp server (8080)
try {
    $h8080 = Invoke-RestMethod -Uri "http://127.0.0.1:8080/health" -TimeoutSec 3
    $m8080 = Invoke-RestMethod -Uri "http://127.0.0.1:8080/v1/models" -TimeoutSec 3
    $models = if ($m8080.data) { ($m8080.data | ForEach-Object { $_.id }) -join ", " } else { "none" }
    Write-Host "[OK]   AI Server (8080)   : status=$($h8080.status) | loaded_models=[$models]" -ForegroundColor Green
} catch {
    Write-Host "[WARN] AI Server (8080)   : unreachable ($($_.Exception.Message))" -ForegroundColor Yellow
}

# 2. FastAPI Backend (8000)
try {
    $h8000 = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health" -TimeoutSec 3
    $ai8000 = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/ai/status" -TimeoutSec 3
    Write-Host "[OK]   Backend (8000)     : status=$($h8000.status) | problems=$($h8000.problems_loaded) | ai_status=$($ai8000.status_code) ($($ai8000.configured_model))" -ForegroundColor Green
} catch {
    Write-Host "[FAIL] Backend (8000)     : unreachable ($($_.Exception.Message))" -ForegroundColor Red
    $allCriticalOk = $false
}

# 3. Frontend (5173)
try {
    $r5173 = Invoke-WebRequest -Uri "http://localhost:5173" -TimeoutSec 3 -UseBasicParsing
    Write-Host "[OK]   Frontend (5173)    : HTTP $($r5173.StatusCode)" -ForegroundColor Green
} catch {
    Write-Host "[FAIL] Frontend (5173)    : unreachable ($($_.Exception.Message))" -ForegroundColor Red
    $allCriticalOk = $false
}

if (-not $allCriticalOk) {
    exit 1
}
exit 0
