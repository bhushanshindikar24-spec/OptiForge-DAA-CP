$ErrorActionPreference = "Continue"
$Root = $PSScriptRoot
$PidFile = Join-Path $Root ".optiforge_pids.json"

if (-not (Test-Path $PidFile)) {
    Write-Host "No .optiforge_pids.json found. No OptiForge script-owned processes recorded (user-started servers left untouched)." -ForegroundColor Yellow
    exit 0
}

$pidsObj = Get-Content $PidFile -Raw | ConvertFrom-Json
foreach ($prop in $pidsObj.PSObject.Properties) {
    $svcName = $prop.Name
    $procId = [int]$prop.Value
    $existing = Get-Process -Id $procId -ErrorAction SilentlyContinue
    if ($existing) {
        Write-Host "Stopping script-owned service '$svcName' (PID $procId, $($existing.ProcessName))..." -ForegroundColor Cyan
        & taskkill /F /T /PID $procId 2>$null | Out-Null
    } else {
        Write-Host "Service '$svcName' (PID $procId) already exited." -ForegroundColor Gray
    }
}

Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
Write-Host "Stopped all OptiForge script-owned processes safely." -ForegroundColor Green
