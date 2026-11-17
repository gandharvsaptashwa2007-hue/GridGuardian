@echo off
title GridGuardian Launcher
echo ========================================================
echo        GridGuardian: Power Outage Risk Forecaster
echo ========================================================
echo.
echo [1/3] Starting FastAPI Backend on http://localhost:8000 ...
start "GridGuardian Backend (FastAPI)" cmd /k "cd /d "%~dp0" && python -m uvicorn apps.api.main:app --port 8000 --reload"

echo [2/3] Waiting 3 seconds for backend initialization ...
timeout /t 3 /nobreak >nul

echo [3/3] Starting Web Dashboard on http://localhost:3000 ...
start "GridGuardian Frontend (React/Vite)" cmd /k "cd /d "%~dp0apps\web" && npm.cmd run dev"

echo.
echo Both servers are launching in separate windows!
echo Web Dashboard URL: http://localhost:3000
echo FastAPI Docs URL:  http://localhost:8000/docs
echo.
echo Opening browser...
start http://localhost:3000
echo ========================================================
echo Press any key to exit this launcher window.
pause >nul
