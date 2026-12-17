$ErrorActionPreference = "Stop"

if (-not (Test-Path ".env")) {
    Write-Host "Creating .env from .env.example (development defaults)..."
    Copy-Item ".env.example" ".env"
}

if (Test-Path ".venv\Scripts\Activate.ps1") {
    & ".venv\Scripts\Activate.ps1"
}

Write-Host "Running database migrations..."
alembic upgrade head

Write-Host "Starting FastAPI backend on http://localhost:8000 ..."
$backend = Start-Process -FilePath "uvicorn" -ArgumentList "app.main:app", "--host", "0.0.0.0", "--port", "8000" -PassThru

try {
    Write-Host "Starting React frontend on http://localhost:3000 ..."
    Push-Location frontend
    npm run dev
} finally {
    Pop-Location
    if ($backend -and -not $backend.HasExited) {
        Stop-Process -Id $backend.Id -Force
    }
}
