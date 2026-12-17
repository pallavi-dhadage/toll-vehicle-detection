#!/usr/bin/env bash
set -euo pipefail

if [ ! -f ".env" ]; then
  echo "Creating .env from .env.example (development defaults)..."
  cp .env.example .env
fi

if [ -d ".venv" ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

echo "Running database migrations..."
alembic upgrade head

echo "Starting FastAPI backend on http://localhost:8000 ..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

cleanup() {
  echo "Stopping services..."
  kill "$BACKEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Starting React frontend on http://localhost:3000 ..."
(cd frontend && npm run dev)
