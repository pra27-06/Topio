# Topio 1-Command Local Launcher (Windows PowerShell)
# Starts FastAPI backend on :8000 and Next.js frontend on :3000 cleanly.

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

# 2. Auto-create frontend\.env.local if missing
$FrontendEnv = Join-Path $FrontendDir ".env.local"
if (-not (Test-Path $FrontendEnv)) {
    @(
        "NEXT_PUBLIC_API_URL=http://localhost:8000",
        "NEXT_PUBLIC_SUPABASE_URL=",
        "NEXT_PUBLIC_SUPABASE_ANON_KEY="
    ) | Set-Content $FrontendEnv -Encoding UTF8
    Write-Host "[Topio] Created frontend/.env.local" -ForegroundColor Cyan
}

# 3. Clear stale production .next cache before running dev server (prevents missing error components)
$NextDir = Join-Path $FrontendDir ".next"
$NextBuildId = Join-Path $NextDir "BUILD_ID"
if (Test-Path $NextBuildId) {
    Remove-Item -Path $NextDir -Recurse -Force
    Write-Host "[Topio] Cleared production frontend/.next cache before starting dev server" -ForegroundColor Cyan
}

Write-Host "[Topio] Starting FastAPI Backend (http://localhost:8000) & Next.js Frontend (http://localhost:3000)..." -ForegroundColor Green

$BackendProc = Start-Process -FilePath "python" `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--reload", "--port", "8000" `
    -WorkingDirectory $BackendDir `
    -PassThru

$FrontendProc = Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run", "dev", "--", "--port", "3000" `
    -WorkingDirectory $FrontendDir `
    -PassThru

Write-Host "[Topio] Backend PID: $($BackendProc.Id) | Frontend PID: $($FrontendProc.Id)" -ForegroundColor Yellow
Write-Host "[Topio] Press Ctrl+C to stop both servers." -ForegroundColor Gray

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
