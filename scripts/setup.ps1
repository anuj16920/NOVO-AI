# Nova Setup Script — Windows PowerShell
# Run from the repo root: .\scripts\setup.ps1

$ErrorActionPreference = "Stop"

Write-Host "`n===================================================" -ForegroundColor Cyan
Write-Host "  NOVA Setup" -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan

# ── Check prerequisites ───────────────────────────────────────────────────
Write-Host "`n[1/6] Checking prerequisites..." -ForegroundColor Yellow

$pythonOk = $false
try { python --version 2>$null; $pythonOk = $true } catch {}
if (-not $pythonOk) { try { python3 --version 2>$null; $pythonOk = $true } catch {} }
if (-not $pythonOk) { Write-Error "Python 3.10+ is required. Install from python.org"; exit 1 }
Write-Host "  Python: OK" -ForegroundColor Green

$nodeOk = $false
try { node --version 2>$null; $nodeOk = $true } catch {}
if (-not $nodeOk) { Write-Error "Node.js 18+ is required. Install from nodejs.org"; exit 1 }
Write-Host "  Node.js: OK" -ForegroundColor Green

# ── Python virtual environment ────────────────────────────────────────────
Write-Host "`n[2/6] Creating Python virtual environment..." -ForegroundColor Yellow
$venvPath = ".\backend\.venv"
if (-not (Test-Path $venvPath)) {
    python -m venv $venvPath
}
Write-Host "  Virtual env: $venvPath" -ForegroundColor Green

# ── Install Python packages ───────────────────────────────────────────────
Write-Host "`n[3/6] Installing Python packages..." -ForegroundColor Yellow
$pip = ".\backend\.venv\Scripts\pip.exe"
& $pip install --upgrade pip -q
& $pip install -r ".\backend\requirements.txt"
Write-Host "  Python packages: installed" -ForegroundColor Green

# ── Install Playwright browsers ───────────────────────────────────────────
Write-Host "`n[4/6] Installing Playwright browser (Chromium)..." -ForegroundColor Yellow
$playwright = ".\backend\.venv\Scripts\playwright.exe"
try {
    & $playwright install chromium
    Write-Host "  Playwright Chromium: installed" -ForegroundColor Green
} catch {
    Write-Host "  Playwright install failed (non-fatal, browser tools won't work): $_" -ForegroundColor Red
}

# ── Install frontend packages ─────────────────────────────────────────────
Write-Host "`n[5/6] Installing frontend packages..." -ForegroundColor Yellow
Push-Location ".\desktop"
npm install --silent
Write-Host "  Frontend packages: installed" -ForegroundColor Green
Pop-Location

# ── .env file ─────────────────────────────────────────────────────────────
Write-Host "`n[6/6] Environment file..." -ForegroundColor Yellow
$envDest = ".\backend\.env"
if (-not (Test-Path $envDest)) {
    Copy-Item ".\backend\.env.example" $envDest
    Write-Host "  Created backend\.env — EDIT THIS FILE and add your NVIDIA_API_KEY" -ForegroundColor Magenta
} else {
    Write-Host "  backend\.env already exists" -ForegroundColor Green
}

Write-Host "`n===================================================" -ForegroundColor Cyan
Write-Host "  Setup Complete!" -ForegroundColor Green
Write-Host "===================================================" -ForegroundColor Cyan
Write-Host "`nNext steps:"
Write-Host "  1. Edit backend\.env and set NVIDIA_API_KEY"
Write-Host "  2. Run: .\scripts\run.ps1"
Write-Host ""
