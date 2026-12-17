# Mini Parcel & Status Tracker

A lightweight parcel tracking web application for recording shipments and moving them through a strict status workflow.
Built with Vue 3 + Vuetify 3 (TypeScript), FastAPI (Python 3.12), PostgreSQL 16, Redis 7, and Docker Compose.

## Tech Stack

| Layer    | Choice                                                   |
| -------- | -------------------------------------------------------- |
| Frontend | Vue 3 (Composition API) + Vuetify 3 + Vite + TypeScript  |
| Backend  | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Pydantic v2 |
| Data     | PostgreSQL 16 (source of truth), Redis 7 (cache)         |
| Infra    | Docker Compose, Nginx (SPA + `/api/` reverse proxy)      |
| Tests    | pytest + FastAPI TestClient (SQLite + fake cache)        |

## Quick Start

Run the entire stack with a single command (no `.env` file required; defaults are configured in `docker-compose.yml`):

```bash
docker compose up --build
```

Optional environment override:

```bash
cp .env.example .env
```

Service URLs:
- **Frontend UI:** http://localhost:8080
- **Backend API:** http://localhost:8000
- **Swagger / OpenAPI:** http://localhost:8000/docs

Stop the stack:

```bash
docker compose down
```

To also remove the PostgreSQL data volume:

```bash
docker compose down -v
```

## Running Tests

### Backend Tests (Docker, no Postgres/Redis needed)

```bash
docker compose run --rm --no-deps backend pytest -q
```

### Backend Tests (Local)

```bash
cd backend
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -q
```

### Frontend Type-Check & Build

```bash
cd frontend
npm ci
npm run type-check
npm run build
```

## API Summary

Interactive documentation is available at [Swagger UI](http://localhost:8000/docs).

| Method | Path                    | Success | Errors        | Description                          |
| ------ | ----------------------- | ------- | ------------- | ------------------------------------ |
| POST   | `/parcels`              | `201`   | `409`, `422`  | Create a parcel (starts `PENDING`)   |
| GET    | `/parcels`              | `200`   | `422`         | List parcels (paginated + `status`)  |
| GET    | `/parcels/{id}`         | `200`   | `404`, `422`        | Get parcel by ID (Redis cache-aside)       |
| PATCH  | `/parcels/{id}`         | `200`   | `404`, `409`, `422` | Edit parcel details when `PENDING` or `PACKED` |
| DELETE | `/parcels/{id}`         | `204`   | `404`, `409`, `422` | Delete parcel when `PENDING` or `CANCELLED` |
| PATCH  | `/parcels/{id}/status`  | `200`   | `404`, `409`, `422` | Update parcel status                       |
| GET    | `/health`               | `200`   | -             | Container healthcheck                |

### Status Flow

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> PACKED
    PENDING --> CANCELLED
    PACKED --> SHIPPED
    PACKED --> CANCELLED
    SHIPPED --> DELIVERED
    DELIVERED --> [*]
    CANCELLED --> [*]
```

- `DELIVERED` and `CANCELLED` are terminal states.
- Skipping steps, reversing transitions, or cancelling after `SHIPPED` is rejected with `409 Conflict`.

### Error Envelope

All non-2xx responses return a consistent JSON structure:

```json
{
  "error": {
    "code": "INVALID_STATUS_TRANSITION",
    "message": "Cannot change status from SHIPPED to CANCELLED",
    "details": {
      "current_status": "SHIPPED",
      "requested_status": "CANCELLED",
      "allowed_transitions": ["DELIVERED"]
    }
  }
}
```

## Design Decisions

- **Single source of truth for transitions:** `ALLOWED_TRANSITIONS` lives in `backend/app/service.py`. The API returns `allowed_transitions` on every parcel so the frontend renders valid actions without duplicating business rules.
- **Row-level locking on status updates:** `update_status` uses `SELECT ... FOR UPDATE` inside a transaction before validating and committing, preventing concurrent race conditions.
- **Resilient cache-aside:** `GET /parcels/{id}` checks Redis first and populates it with `CACHE_TTL_SECONDS` on miss. `PATCH /parcels/{id}/status`, `PATCH /parcels/{id}`, and `DELETE /parcels/{id}` all invalidate the Redis key after commit. Redis errors are logged and swallowed so the API remains available if Redis is down.
- **409 vs 422 semantics:** Schema/type/blank-string/unknown-field errors return `422 VALIDATION_ERROR`; business rule violations (duplicate tracking number, invalid status transition, and `PARCEL_ACTION_NOT_ALLOWED` when editing or deleting in a disallowed status) return `409 Conflict`.
- **UI safeguards:** `CreateParcelForm.vue` uses persistent above-field labels/placeholders with receiver phone validation, cascading Thai address dropdowns (`province` -> `district` -> `subdistrict` -> auto-filled `postal_code`, composed into `destination` by the backend), optional `notes`, and displays `tracking_number` in the success notification; `ParcelDetailDialog.vue` fetches `GET /parcels/{id}` (exercising Redis cache-aside); `EditParcelDialog.vue` edits parcel details when `PENDING` or `PACKED`; `ParcelTable.vue` confirms before deleting (`PENDING` or `CANCELLED`); `StatusActions.vue` confirms transitions with a stepper preview dialog before calling `PATCH /parcels/{id}/status`.
- **SQLite for unit tests:** Backend tests run against an in-memory SQLite database with a fake in-memory cache so they execute fast with zero external dependencies.

## Known Limitations

- **Stale-cache window:** If a parcel row is modified directly in PostgreSQL outside the API, `GET /parcels/{id}` may serve stale data until `CACHE_TTL_SECONDS` expires.
- **SQLite vs PostgreSQL locking:** Unit tests use SQLite, which does not exercise PostgreSQL's `SELECT ... FOR UPDATE` row-level locking behavior.
- **No authentication:** Authentication and authorization are intentionally omitted per specification scope.

## AI Usage Note

This project was developed with AI coding assistant support. All architecture decisions, generated code, configurations, and tests were reviewed and verified to ensure full understanding and maintainability.
