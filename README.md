# TollPlaza AI Traffic Analytics

A maintainable vehicle-detection, tracking, and traffic-analytics application for authorized toll-plaza and traffic-monitoring environments.

## Stack

- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL (or SQLite for local dev), PyJWT, bcrypt, openpyxl
- **ML / Vision:** Ultralytics YOLOv8 (CPU or GPU), DeepSORT-style IoU + Hungarian tracker with line-crossing deduplication, OpenCV, optional PaddleOCR (disabled by default)
- **Frontend:** React 18, Vite, Tailwind CSS, Chart.js (`react-chartjs-2`)
- **Testing:** pytest + FastAPI TestClient

## Setup & Run (Linux / macOS)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Optional: start local PostgreSQL
docker compose up -d postgres

alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Or run both with `./run.sh`.

## Setup & Run (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

Copy-Item .env.example .env
alembic upgrade head
.\run.ps1
```

## Model Weights & CPU-Only Mode

Model weight files (`.pt`) are **not** bundled in this repository.

1. Download a YOLOv8 model (for example `yolov8n.pt` for CPU) and place it at `./weights/yolov8n.pt` (or set `YOLO_WEIGHTS_PATH`).
2. Keep `ML_DEVICE=cpu` in `.env` for CPU-only inference.
3. For local UI/API development without model weights, set `MOCK_ML_INFERENCE=true` in `.env`.

## Optional License Plate Recognition (Privacy-First)

- Disabled by default (`ENABLE_LPR=false`, `EXPOSE_LPR_IN_REPORTS=false`, `EXPOSE_LPR_IN_LOGS=false`).
- To enable, install `pip install -r requirements-ocr.txt`, set `ENABLE_LPR=true`, and document `LPR_LAWFUL_BASIS` in `.env`.
- Use `/api/v1/admin/retention/purge-expired` or `/api/v1/admin/retention/purge-all` to enforce retention and erasure.

## Running Tests

```bash
pytest -v
```

Tests run deterministically in CPU-only mode with `MOCK_ML_INFERENCE=true` and an isolated SQLite database.
