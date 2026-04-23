$ErrorActionPreference = "Stop"

Set-Location "$PSScriptRoot\backend"

Write-Host "Installing backend dependencies for demo mode..." -ForegroundColor Cyan
python -m pip install -r requirements.txt

Write-Host "Starting backend demo server at http://127.0.0.1:8010 ..." -ForegroundColor Green
python -m uvicorn app.main:app --host 127.0.0.1 --port 8010 --reload
