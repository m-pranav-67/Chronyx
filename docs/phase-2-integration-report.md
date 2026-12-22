# Chronyx (AstraQ) — Phase 2 Integration Report

- **Integration Branch**: `integration`
- **Merged Branches**: `origin/backend` (`732a04e`) + `origin/frontend` (`443e0c0`)
- **Backend URL**: `http://localhost:8000/api/v1` (Swagger: `http://localhost:8000/docs`)
- **Frontend URL**: `http://localhost:5173` (`VITE_API_BASE_URL=http://localhost:8000/api/v1`)
- **Storage**: SQLite WAL (`data/chronyx_telemetry.db`) persisted via `./data:/app/data` in `docker-compose.yml`.
