$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $Root "backend"
$VenvPy = Join-Path $BackendDir ".venv\Scripts\python.exe"

Set-Location $BackendDir
$DbFile = Join-Path $BackendDir "agrosense.db"
$BakFile = Join-Path $BackendDir "agrosense.db.nfrbak"

if (Test-Path $DbFile) {
    Copy-Item $DbFile $BakFile -Force
}

try {
    Write-Host "`n[1/2] Running automated E2E & integration suite with coverage check (>= 60%)..." -ForegroundColor Cyan
    & $VenvPy run_coverage.py
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "`n[2/2] Running < 2s latency performance benchmark..." -ForegroundColor Cyan
    & $VenvPy perf_benchmark.py
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "`nALL TESTS, COVERAGE, AND PERFORMANCE CHECKS PASSED!" -ForegroundColor Green
} finally {
    if (Test-Path $BakFile) {
        Move-Item $BakFile $DbFile -Force
    }
}
