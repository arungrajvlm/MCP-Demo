# Contractor CRM API

Modular FastAPI-based Contractor CRM application with **1,000 seeded dummy contractor records**, a vanilla HTML/CSS/JS frontend, Docker support, and OpenAPI metadata designed for future **MCP server** integration.

## Implemented & Planned Modules

- **Contractors** (`app/modules/contractors/`) — Implemented
- **Contracts** — Planned
- **Timesheets** — Planned
- **Payroll** — Planned

## Quick Start (Docker)

```bash
docker compose up --build
```

Then open:
- Frontend UI: `http://localhost:8000`
- Swagger API Docs: `http://localhost:8000/docs`
- OpenAPI JSON (for MCP generators/clients): `http://localhost:8000/openapi.json`
- Health Check: `http://localhost:8000/health`

## Quick Start (Local Python)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

On first startup, the SQLite database (`./data/contractor_crm.db`) is created and automatically seeded with **1,000** contractor records (`CTR-0001` through `CTR-1000`).

## Contractor API Endpoints (`/api/v1/contractors`)

- `GET /api/v1/contractors` — Paginated list with search (`q`), filters (`status`, `specialty`, `country`, `tax_classification`, `min_rate`, `max_rate`), and sorting (`sort_by`, `sort_order`).
- `GET /api/v1/contractors/stats` — Summary counts by status, specialty, country, average hourly rate, and total weekly capacity.
- `GET /api/v1/contractors/{contractor_id}` — Fetch contractor by numeric ID.
- `GET /api/v1/contractors/by-code/{contractor_code}` — Fetch contractor by code (e.g., `CTR-0042`).
- `POST /api/v1/contractors` — Create a contractor (auto-generates `contractor_code` if omitted).
- `PATCH /api/v1/contractors/{contractor_id}` — Partially update a contractor.
- `DELETE /api/v1/contractors/{contractor_id}` — Delete a contractor.

## Running Tests

```bash
pytest -v
```
