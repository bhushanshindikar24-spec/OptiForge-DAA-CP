param(
    [switch]$CpuOnly,
    [switch]$NoWait
)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$PidFile = Join-Path $Root ".optiforge_pids.json"
$TempLogDir = Join-Path $env:TEMP "optiforge_logs"
New-Item -ItemType Directory -Path $TempLogDir -Force | Out-Null

# Load settings from .env if present (without failing if absent)
$EnvConfig = @{
    "AI_BASE_URL"     = "http://127.0.0.1:8080"
    "AI_MODEL"        = "qwen3-4b"
    "AI_MODEL_PATH"   = ".\models\Qwen3-4B-Q4_K_M.gguf"
    "AI_N_GPU_LAYERS" = "99"
    "AI_CTX_SIZE"     = "2048"
}
$DotEnv = Join-Path $Root ".env"
if (Test-Path $DotEnv) {
    foreach ($rawLine in Get-Content $DotEnv) {
        $line = $rawLine.Trim()
        if (-not $line -or $line.StartsWith("#") -or -not $line.Contains("=")) { continue }
        $parts = $line.Split("=", 2)
        $k = $parts[0].Trim()
        $v = $parts[1].Trim().Trim('"').Trim("'")
        if ($k) { $EnvConfig[$k] = $v }
    }
}

$ModelAlias = $EnvConfig["AI_MODEL"]
$CtxSize = $EnvConfig["AI_CTX_SIZE"]
$GpuLayers = if ($CpuOnly) { "0" } else { $EnvConfig["AI_N_GPU_LAYERS"] }
$RelModelPath = $EnvConfig["AI_MODEL_PATH"]
$ModelPath = if ([System.IO.Path]::IsPathRooted($RelModelPath)) { $RelModelPath } else { Join-Path $Root $RelModelPath }

$OwnedPids = @{}
if (Test-Path $PidFile) {
    try {
        $prev = Get-Content $PidFile -Raw | ConvertFrom-Json
        foreach ($prop in $prev.PSObject.Properties) {
            $OwnedPids[$prop.Name] = $prop.Value
        }
    } catch {}
}

function Save-OwnedPids {
    $OwnedPids | ConvertTo-Json | Set-Content -Path $PidFile -Encoding UTF8
}

function Test-PortListening([int]$Port) {
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    return ($null -ne $conn)
}

function Find-LlamaServerExe {
    if ($env:LLAMA_SERVER_PATH -and (Test-Path $env:LLAMA_SERVER_PATH)) {
        return $env:LLAMA_SERVER_PATH
    }
    $wingetCandidates = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Filter "llama-server.exe" -Recurse -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending
    if ($wingetCandidates -and $wingetCandidates.Count -gt 0) {
        return $wingetCandidates[0].FullName
    }
    $cmd = Get-Command "llama-server.exe" -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $localBin = Join-Path $Root "llama_bin\llama-server.exe"
    if (Test-Path $localBin) { return $localBin }
    return $null
}

function Wait-HttpOk([string]$Url, [int]$TimeoutSec = 45) {
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    while ((Get-Date) -lt $deadline) {
        try {
            $resp = Invoke-WebRequest -Uri $Url -TimeoutSec 2 -UseBasicParsing
            if ($resp.StatusCode -ge 200 -and $resp.StatusCode -lt 300) {
                return $true
            }
        } catch {}
        Start-Sleep -Milliseconds 500
    }
    return $false
}

Write-Host "=== OptiForge Startup (Standard Ports: 8080 / 8000 / 5173) ===" -ForegroundColor Cyan

# 1. Local llama.cpp AI Server (Port 8080)
function Get-PreferredVulkanDevice([string]$LlamaExePath) {
    try {
        $devLines = & $LlamaExePath --list-devices 2>$null
        $nvidiaMatch = $devLines | Where-Object { $_ -match '^\s*(Vulkan\d+):.*\b(NVIDIA|GeForce|RTX|GTX)\b' } | Select-Object -First 1
        if ($nvidiaMatch -match '^\s*(Vulkan\d+):') {
            return $Matches[1]
        }
        $discreteMatch = $devLines | Where-Object { $_ -match '^\s*(Vulkan\d+):' -and $_ -notmatch 'Intel\(R\)|UHD|Iris|Integrated' } | Select-Object -First 1
        if ($discreteMatch -match '^\s*(Vulkan\d+):') {
            return $Matches[1]
        }
    } catch {}
    return $null
}

$NeedsFreshAiLaunch = $true
if (Test-PortListening 8080) {
    $staleLlama = Get-CimInstance Win32_Process -Filter "name = 'llama-server.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -match '--port\s+8080' -and ($_.CommandLine -match '-ngl\s+20\b' -or $_.CommandLine -notmatch '-fa\s+on') }
    if ($staleLlama) {
        Write-Host "[8080] Detected slower legacy llama-server flags; restarting with full GPU + Flash Attention..." -ForegroundColor Yellow
        $staleLlama | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
        Start-Sleep -Seconds 1
    } else {
        try {
            $health = Invoke-RestMethod -Uri "http://127.0.0.1:8080/health" -TimeoutSec 3
            $modelsResp = Invoke-RestMethod -Uri "http://127.0.0.1:8080/v1/models" -TimeoutSec 3
            $loadedIds = @()
            if ($modelsResp.data) { $loadedIds = @($modelsResp.data | ForEach-Object { $_.id }) }
            Write-Host "[8080] llama.cpp already running (status=$($health.status); models=$($loadedIds -join ', ')). Reusing existing server." -ForegroundColor Green
            $NeedsFreshAiLaunch = $false
        } catch {
            Write-Host "[8080] WARNING: Port 8080 is in use by a process that failed /health: $($_.Exception.Message)" -ForegroundColor Yellow
            $NeedsFreshAiLaunch = $false
        }
    }
}

if ($NeedsFreshAiLaunch) {
    $LlamaExe = Find-LlamaServerExe
    if (-not $LlamaExe) {
        Write-Host "[8080] ERROR: llama-server.exe not found in WinGet packages, PATH, or .\llama_bin\." -ForegroundColor Red
        Write-Host "       Install via: winget install ggml.llamacpp" -ForegroundColor Yellow
        exit 1
    }
    if (-not (Test-Path $ModelPath)) {
        Write-Host "[8080] ERROR: GGUF model not found at: $ModelPath" -ForegroundColor Red
        Write-Host "       Download Qwen3-4B-Q4_K_M.gguf (~2.5 GB) into .\models\ before starting." -ForegroundColor Yellow
        exit 1
    }
    Write-Host "[8080] Found llama-server: $LlamaExe" -ForegroundColor Gray
    $PreferredDevice = if (-not $CpuOnly) { Get-PreferredVulkanDevice $LlamaExe } else { $null }
    $devLabel = if ($PreferredDevice) { $PreferredDevice } else { "default" }
    Write-Host "[8080] Starting Qwen3 4B (-c $CtxSize -ngl $GpuLayers -fa on --device $devLabel)..." -ForegroundColor Cyan

    $aiArgs = @("-m", $ModelPath, "--host", "127.0.0.1", "--port", "8080", "--alias", $ModelAlias, "-c", $CtxSize, "-ngl", $GpuLayers, "-fa", "on", "-np", "1")
    if ($PreferredDevice) { $aiArgs += @("--device", $PreferredDevice) }
    $aiOut = Join-Path $TempLogDir "llama_server.out.log"
    $aiErr = Join-Path $TempLogDir "llama_server.err.log"
    $aiProc = Start-Process -FilePath $LlamaExe -ArgumentList $aiArgs -WorkingDirectory $Root -RedirectStandardOutput $aiOut -RedirectStandardError $aiErr -PassThru -WindowStyle Hidden
    Start-Sleep -Seconds 2
    if ($aiProc.HasExited -and $GpuLayers -ne "0") {
        Write-Host "[8080] GPU launch exited early; retrying CPU fallback (-ngl 0)..." -ForegroundColor Yellow
        $aiArgs = @("-m", $ModelPath, "--host", "127.0.0.1", "--port", "8080", "--alias", $ModelAlias, "-c", $CtxSize, "-ngl", "0", "-np", "1")
        $aiProc = Start-Process -FilePath $LlamaExe -ArgumentList $aiArgs -WorkingDirectory $Root -RedirectStandardOutput $aiOut -RedirectStandardError $aiErr -PassThru -WindowStyle Hidden
    }
    if ($aiProc.HasExited) {
        Write-Host "[8080] ERROR: llama-server failed to start. Check $aiErr" -ForegroundColor Red
        exit 1
    }
    $OwnedPids["llama_server"] = $aiProc.Id
    Save-OwnedPids

    if (-not $NoWait) {
        if (Wait-HttpOk "http://127.0.0.1:8080/health" 60) {
            Write-Host "[8080] llama.cpp server is healthy." -ForegroundColor Green
        } else {
            Write-Host "[8080] ERROR: Timed out waiting for http://127.0.0.1:8080/health." -ForegroundColor Red
            exit 1
        }
    }
}

# 2. FastAPI Backend (Port 8000)
if (Test-PortListening 8000) {
    try {
        $bh = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health" -TimeoutSec 3
        Write-Host "[8000] Backend already running ($($bh.problems_loaded) problems loaded). Skipping duplicate start." -ForegroundColor Green
    } catch {
        Write-Host "[8000] ERROR: Port 8000 is already occupied by an unresponsive process." -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "[8000] Starting FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
    $beOut = Join-Path $TempLogDir "backend.out.log"
    $beErr = Join-Path $TempLogDir "backend.err.log"
    $beProc = Start-Process -FilePath "python" -ArgumentList @("-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000") -WorkingDirectory $Root -RedirectStandardOutput $beOut -RedirectStandardError $beErr -PassThru -WindowStyle Hidden
    $OwnedPids["backend"] = $beProc.Id
    Save-OwnedPids

    if (-not $NoWait) {
        if (Wait-HttpOk "http://127.0.0.1:8000/api/health" 30) {
            Write-Host "[8000] Backend healthy at http://127.0.0.1:8000/api/health" -ForegroundColor Green
        } else {
            Write-Host "[8000] ERROR: FastAPI failed health check. Check $beErr" -ForegroundColor Red
            exit 1
        }
    }
}

# 3. React Frontend (Port 5173)
$FrontendDir = Join-Path $Root "frontend"
if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "[5173] frontend\node_modules missing; running npm ci..." -ForegroundColor Yellow
    Push-Location $FrontendDir
    npm ci
    Pop-Location
}

if (Test-PortListening 5173) {
    Write-Host "[5173] Frontend dev server already listening on http://localhost:5173." -ForegroundColor Green
} else {
    Write-Host "[5173] Starting Vite frontend on http://localhost:5173 ..." -ForegroundColor Cyan
    $feOut = Join-Path $TempLogDir "frontend.out.log"
    $feErr = Join-Path $TempLogDir "frontend.err.log"
    $feProc = Start-Process -FilePath "cmd.exe" -ArgumentList @("/c", "npm", "run", "dev", "--", "--port", "5173", "--strictPort") -WorkingDirectory $FrontendDir -RedirectStandardOutput $feOut -RedirectStandardError $feErr -PassThru -WindowStyle Hidden
    $OwnedPids["frontend"] = $feProc.Id
    Save-OwnedPids

    if (-not $NoWait) {
        if (Wait-HttpOk "http://localhost:5173" 30) {
            Write-Host "[5173] Frontend ready at http://localhost:5173" -ForegroundColor Green
        } else {
            Write-Host "[5173] ERROR: Frontend timed out waiting for port 5173. Check $feErr" -ForegroundColor Red
            exit 1
        }
    }
}

Write-Host "`nAll services ready:" -ForegroundColor Green
Write-Host "  AI Server : http://127.0.0.1:8080"
Write-Host "  Backend   : http://127.0.0.1:8000"
Write-Host "  Frontend  : http://localhost:5173"
Write-Host "Use .\check_health.ps1 to inspect status and .\stop_optiforge.ps1 to stop script-started services."
