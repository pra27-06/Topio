# Topio 1-Command Local Launcher (Windows PowerShell)
# Starts FastAPI backend on :8000 (with -NoExit) and waits for /docs before starting Next.js on :3000.

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $RepoRoot "backend"
$FrontendDir = Join-Path $RepoRoot "frontend"

# 1. Auto-create backend\.env from .env.example if missing (never overwrite existing keys)
$BackendEnv = Join-Path $BackendDir ".env"
$BackendExample = Join-Path $BackendDir ".env.example"
if (-not (Test-Path $BackendEnv) -and (Test-Path $BackendExample)) {
    Copy-Item $BackendExample $BackendEnv
    Write-Host "[Topio] Created backend/.env from .env.example" -ForegroundColor Cyan
}

# 2. Auto-create frontend\.env.local if missing, or safely ensure required keys on new lines
$FrontendEnv = Join-Path $FrontendDir ".env.local"
if (-not (Test-Path $FrontendEnv)) {
    [System.IO.File]::WriteAllLines($FrontendEnv, [string[]]@(
        "NEXT_PUBLIC_API_URL=http://localhost:8000",
        "NEXT_PUBLIC_SUPABASE_URL=",
        "NEXT_PUBLIC_SUPABASE_ANON_KEY="
    ))
    Write-Host "[Topio] Created frontend/.env.local" -ForegroundColor Cyan
} else {
    $feRaw = Get-Content $FrontendEnv -Raw
    if ($null -eq $feRaw) { $feRaw = "" }
    $feRaw = $feRaw -replace "(?<!^|\n)(NEXT_PUBLIC_[A-Z0-9_]+=)", "`r`n`$1"
    $feLines = @($feRaw -split "\r?\n" | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne "" })
    if (-not ($feLines | Where-Object { $_ -match "^NEXT_PUBLIC_API_URL=" })) { $feLines += "NEXT_PUBLIC_API_URL=http://localhost:8000" }
    if (-not ($feLines | Where-Object { $_ -match "^NEXT_PUBLIC_SUPABASE_URL=" })) { $feLines += "NEXT_PUBLIC_SUPABASE_URL=" }
    if (-not ($feLines | Where-Object { $_ -match "^NEXT_PUBLIC_SUPABASE_ANON_KEY=" })) { $feLines += "NEXT_PUBLIC_SUPABASE_ANON_KEY=" }
    [System.IO.File]::WriteAllLines($FrontendEnv, [string[]]$feLines)
}

# 3. Clear stale production .next cache before running dev server (prevents missing error components)
$NextDir = Join-Path $FrontendDir ".next"
$NextBuildId = Join-Path $NextDir "BUILD_ID"
if (Test-Path $NextBuildId) {
    Remove-Item -Path $NextDir -Recurse -Force
    Write-Host "[Topio] Cleared production frontend/.next cache before starting dev server" -ForegroundColor Cyan
}

# 4. Auto-detect working Python executable & verify uvicorn + pymupdf imports
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
if (Test-Path $VenvPython) {
    $PythonExe = $VenvPython
} else {
    $PythonCmd = Get-Command "python" -ErrorAction SilentlyContinue
    if (-not $PythonCmd) {
        Write-Host "[Topio] ERROR: Neither backend/.venv/Scripts/python.exe nor 'python' was found on PATH." -ForegroundColor Red
        exit 1
    }
    $PythonExe = $PythonCmd.Source
}

Write-Host "[Topio] Using Python: $PythonExe" -ForegroundColor Cyan
$PrevErrorAction = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& $PythonExe -W ignore -c "import uvicorn, pymupdf" 2>$null
$ImportExitCode = $LASTEXITCODE
$ErrorActionPreference = $PrevErrorAction
if ($ImportExitCode -ne 0) {
    Write-Host "[Topio] ERROR: 'uvicorn' or 'pymupdf' failed to import using $PythonExe." -ForegroundColor Red
    Write-Host "[Topio] Run 'cd backend; pip install -e .' and retry." -ForegroundColor Yellow
    exit 1
}

# 5. Stop any stale processes listening on ports 8000 or 3000 before launching
foreach ($port in @(8000, 3000)) {
    $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    foreach ($c in $conns) {
        if ($c.OwningProcess -gt 0) {
            Stop-Process -Id $c.OwningProcess -Force -ErrorAction SilentlyContinue
            Write-Host "[Topio] Stopped stale process (PID $($c.OwningProcess)) on port $port" -ForegroundColor Yellow
        }
    }
}

# 6. Launch FastAPI Backend in a -NoExit PowerShell window so errors stay visible
$ShellExe = if (Get-Command "pwsh" -ErrorAction SilentlyContinue) { "pwsh" } else { "powershell" }
$BackendCmd = "Set-Location '$BackendDir'; & '$PythonExe' -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --reload-dir app"

Write-Host "[Topio] Starting FastAPI Backend (http://127.0.0.1:8000)..." -ForegroundColor Green
$BackendProc = Start-Process -FilePath $ShellExe `
    -ArgumentList @("-NoExit", "-Command", $BackendCmd) `
    -WorkingDirectory $BackendDir `
    -PassThru

# 6. Poll http://127.0.0.1:8000/docs until backend is live before launching Next.js
$BackendReady = $false
$MaxWaitSeconds = 30
for ($i = 0; $i -lt $MaxWaitSeconds; $i++) {
    if ($BackendProc.HasExited) {
        Write-Host "[Topio] ERROR: Backend process exited prematurely (check the backend PowerShell window)." -ForegroundColor Red
        exit 1
    }
    try {
        $resp = Invoke-WebRequest -Uri "http://127.0.0.1:8000/docs" -UseBasicParsing -TimeoutSec 2
        if ($resp.StatusCode -eq 200) {
            $BackendReady = $true
            break
        }
    }
    catch {
        Start-Sleep -Seconds 1
    }
}

if (-not $BackendReady) {
    Write-Host "[Topio] ERROR: Backend did not respond at http://127.0.0.1:8000/docs within ${MaxWaitSeconds}s." -ForegroundColor Red
    exit 1
}

Write-Host "[Topio] Backend is live! Starting Next.js Frontend (http://localhost:3000)..." -ForegroundColor Green
$FrontendCmd = "Set-Location '$FrontendDir'; npm run dev -- --port 3000"
$FrontendProc = Start-Process -FilePath $ShellExe `
    -ArgumentList @("-NoExit", "-Command", $FrontendCmd) `
    -WorkingDirectory $FrontendDir `
    -PassThru

Write-Host "[Topio] Backend PID: $($BackendProc.Id) | Frontend PID: $($FrontendProc.Id)" -ForegroundColor Yellow
Write-Host "[Topio] Press Ctrl+C in this window to stop both servers." -ForegroundColor Gray

try {
    while (-not $BackendProc.HasExited -and -not $FrontendProc.HasExited) {
        Start-Sleep -Seconds 1
    }
}
finally {
    if ($BackendProc -and -not $BackendProc.HasExited) { Stop-Process -Id $BackendProc.Id -Force -ErrorAction SilentlyContinue }
    if ($FrontendProc -and -not $FrontendProc.HasExited) { Stop-Process -Id $FrontendProc.Id -Force -ErrorAction SilentlyContinue }
    Write-Host "[Topio] Stopped both servers." -ForegroundColor Cyan
}
