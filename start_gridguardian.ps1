# GridGuardian One-Click PowerShell Launcher
Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "       GridGuardian: Power Outage Risk Forecaster      " -ForegroundColor Yellow
Write-Host "========================================================" -ForegroundColor Cyan

$RootPath = $PSScriptRoot

Write-Host "`n[1/3] Starting FastAPI Backend on http://localhost:8000 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$RootPath'; python -m uvicorn apps.api.main:app --port 8000 --reload"

Start-Sleep -Seconds 3

Write-Host "[2/3] Starting React Web Dashboard on http://localhost:3000 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$RootPath\apps\web'; npm.cmd run dev"

Start-Sleep -Seconds 2

Write-Host "`n[3/3] Opening Browser at http://localhost:3000 ..." -ForegroundColor Cyan
Start-Process "http://localhost:3000"

Write-Host "`nServers successfully launched in independent windows!" -ForegroundColor Green
Write-Host "Backend API docs: http://localhost:8000/docs" -ForegroundColor Yellow
Write-Host "Web Dashboard:    http://localhost:3000" -ForegroundColor Yellow
