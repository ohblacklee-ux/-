$ErrorActionPreference = "Stop"

Set-Location "$PSScriptRoot\frontend"

Write-Host "Installing frontend dependencies..." -ForegroundColor Cyan
npm install

$env:VITE_API_BASE = "http://127.0.0.1:8010/api"
$env:VITE_WS_BASE = "ws://127.0.0.1:8010/api"

Write-Host "Starting frontend demo server at http://localhost:5173 ..." -ForegroundColor Green
npm run dev
