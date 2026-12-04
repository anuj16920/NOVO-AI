# Nova Run Script — starts backend and frontend concurrently
# Run from the repo root: .\scripts\run.ps1

Write-Host "`n===================================================" -ForegroundColor Cyan
Write-Host "  Starting Nova" -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan

# Start backend
Write-Host "`nStarting Nova Backend on http://127.0.0.1:8787 ..." -ForegroundColor Yellow
$backendJob = Start-Job -ScriptBlock {
    Set-Location $using:PWD
    .\backend\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8787 --app-dir backend
}

Start-Sleep -Seconds 3

# Start frontend (Electron + Vite)
Write-Host "Starting Nova Desktop UI..." -ForegroundColor Yellow
Push-Location ".\desktop"
$env:NODE_ENV = "development"
npm run dev
Pop-Location

# Cleanup
Stop-Job $backendJob
Remove-Job $backendJob
Write-Host "`nNova stopped." -ForegroundColor Red
