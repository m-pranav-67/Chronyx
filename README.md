# Chronyx (AstraQ)

Chronyx is the backend foundation for **AstraQ**, providing YAML-based service discovery, normalized service inventory, and structural dependency graph construction and analysis using FastAPI and NetworkX.

## Project Structure

```text
Chronyx/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── discovery.py
│   │   │   ├── graph.py
│   │   │   └── router.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   └── database.py
│   │   ├── discovery/
│   │   │   ├── inventory.py
│   │   │   └── parser.py
│   │   ├── graph/
│   │   │   ├── analyzer.py
│   │   │   ├── builder.py
│   │   │   └── models.py
│   │   ├── schemas/
│   │   │   ├── dependency.py
│   │   │   └── service.py
│   │   └── main.py
│   ├── tests/
│   ├── .env.example
│   ├── Dockerfile
│   └── requirements.txt
├── docs/
│   ├── api-contract.md
│   └── architecture.md
├── .gitignore
├── docker-compose.yml
└── README.md
```

## Backend Setup

1. **Create and activate the virtual environment**:
   ```bash
   cd backend
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Install dependencies**:
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

3. **Configure environment variables**:
   ```bash
   cp .env.example .env
   ```
   Key variables in `backend/.env`:
   - `APP_NAME`: Application name (`Chronyx`)
   - `PRODUCT_IDENTITY`: Product identity (`AstraQ`)
   - `API_V1_PREFIX`: API route prefix (`/api/v1`)
   - `CORS_ORIGINS`: Comma-separated allowed frontend origins (e.g. `http://localhost:3000,http://localhost:5173`)
   - `SERVICES_CONFIG_PATH`: Optional path to a YAML service discovery file loaded at startup

4. **Start the application**:
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

5. **API Documentation**:
   - Swagger UI: `http://localhost:8000/docs`
   - ReDoc: `http://localhost:8000/redoc`
   - OpenAPI JSON: `http://localhost:8000/openapi.json`

## Running with Docker

### Prerequisites
- Docker Engine 24+ and Docker Compose v2+

### Build and Start
```bash
docker compose build
docker compose up -d
```

### View Logs and Stop
```bash
docker compose logs -f backend
docker compose down
```

### Mounting Service Configurations
Place YAML configuration files in `./config/` at the repository root (mounted read-only at `/app/config` inside the container) and set `SERVICES_CONFIG_PATH=/app/config/services.yaml` in your environment.

## Running Tests

```bash
cd backend
source .venv/bin/activate
pytest -v
```

## Frontend Setup (React + Vite)

1. **Install dependencies**:
   ```bash
   npm ci
   ```
2. **Configure environment variables**:
   ```bash
   cp .env.example .env
   ```
   - `VITE_API_BASE_URL`: Backend API base URL (default: `http://localhost:8000/api/v1`).
3. **Start the development server**:
   ```bash
   npm run dev
   ```
   The React app runs at `http://localhost:5173`.
4. **Build for production**:
   ```bash
   npm run build
   ```

## Integration Branch (`integration/phase-1`)

This branch combines the `backend` (FastAPI) and `frontend` (React) implementations for Phase 1 end-to-end integration without modifying the original `backend` or `frontend` branches.

## Frontend Integration (React)

- **API Base URL**: `http://localhost:8000/api/v1`
- **CORS**: Configured via `CORS_ORIGINS` in `backend/.env` (defaults to `http://localhost:3000,http://localhost:5173`).
- **API Contract**: See [docs/api-contract.md](docs/api-contract.md) for exact request/response schemas and error formats.

## Documentation

- [Architecture Overview](docs/architecture.md)
- [Frontend API Contract](docs/api-contract.md)
