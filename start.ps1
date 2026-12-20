$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "=== AgroSense AI One-Command Setup & Launch ===" -ForegroundColor Green

# 1. Ensure backend .env exists
$EnvFile = Join-Path $Root "backend\.env"
$EnvExample = Join-Path $Root "backend\.env.example"
if (-not (Test-Path $EnvFile) -and (Test-Path $EnvExample)) {
    Copy-Item $EnvExample $EnvFile
    Write-Host "Created backend\.env from .env.example" -ForegroundColor Yellow
}

# 2. Ensure Python virtual environment & dependencies exist
$BackendDir = Join-Path $Root "backend"
$VenvPy = Join-Path $BackendDir ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPy)) {
    Write-Host "Creating Python virtual environment and installing backend packages..." -ForegroundColor Cyan
    Push-Location $BackendDir
    python -m venv .venv
    & $VenvPy -m pip install -r requirements.txt
    Pop-Location
}

# 3. Build frontend static bundle if dist/ does not exist (or Pass -RebuildFrontend)
$DistIndex = Join-Path $Root "frontend\dist\index.html"
if (-not (Test-Path $DistIndex) -or ($args -contains "-RebuildFrontend")) {
    Write-Host "Building frontend production bundle..." -ForegroundColor Cyan
    Push-Location (Join-Path $Root "frontend")
    if (-not (Test-Path "node_modules")) {
        npm ci
    }
    npm run build
    Pop-Location
}

# 4. Launch full-stack FastAPI + Frontend server on port 8000
Write-Host "Starting AgroSense AI at http://127.0.0.1:8000 ..." -ForegroundColor Green
Set-Location $BackendDir
& $VenvPy -m uvicorn app.main:app --host 127.0.0.1 --port 8000
