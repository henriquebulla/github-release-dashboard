# Sobe backend (SQLite + mock) e frontend localmente, sem Docker.
# Uso:  powershell -ExecutionPolicy Bypass -File run-local.ps1
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

Write-Host "==> Backend (FastAPI + SQLite + mock) em http://localhost:8000" -ForegroundColor Cyan
Start-Process -FilePath "$root\backend\.venv\Scripts\python.exe" `
  -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
  -WorkingDirectory "$root\backend"

Write-Host "==> Frontend (Vite) em http://localhost:5173" -ForegroundColor Cyan
Start-Process -FilePath "npm" -ArgumentList "run", "dev" -WorkingDirectory "$root\frontend"

Write-Host ""
Write-Host "Abra:  http://localhost:5173" -ForegroundColor Green
Write-Host "API docs: http://localhost:8000/docs" -ForegroundColor Green
