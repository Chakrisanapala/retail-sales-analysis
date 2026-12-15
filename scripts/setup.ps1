# RetailIQ One-Command Windows Setup Script
$ErrorActionPreference = "Stop"

Write-Host "==> Setting up RetailIQ..." -ForegroundColor Cyan
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\pip.exe install -r backend\requirements.txt
.\.venv\Scripts\python.exe scripts\download_dataset.py

Push-Location frontend
npm install
npm run build
Pop-Location

Write-Host "==> Setup complete! Run .\scripts\run_app.ps1 to start RetailIQ." -ForegroundColor Green
