# Mini Parcel & Status Tracker

Small web app to record parcels and move them through a strict status flow.
Source of truth: [REQUIREMENTS.md](REQUIREMENTS.md). If anything here conflicts
with it, REQUIREMENTS.md wins and the agent must ask before proceeding.

## Stack

| Layer    | Choice                                                                 |
| -------- | ---------------------------------------------------------------------- |
| Frontend | Vue 3 (Composition API, `<script setup lang="ts">`) + Vuetify 3 + Vite |
| Backend  | Python 3.12, FastAPI, SQLAlchemy 2 (sync), Alembic, Pydantic v2        |
| Data     | PostgreSQL 16 (source of truth), Redis 7 (cache for `GET /parcels/{id}`) |
| Infra    | Docker Compose, nginx (serves the SPA and proxies `/api/` to backend)  |
| Tests    | pytest + FastAPI TestClient (SQLite in-memory + fake cache)            |

## Folder layout (target)

```text
.
├── AGENTS.md / REQUIREMENTS.md / README.md
├── docker-compose.yml / .env.example / .gitignore / .gitattributes
├── .agents/
│   ├── rules/      workflow.md (always), backend.md, frontend.md (glob)
│   └── skills/     backend-api, frontend-ui, testing, docker-delivery, change-request
├── backend/
│   ├── app/
│   │   ├── main.py       # FastAPI app, exception handlers, router mount
│   │   ├── config.py     # settings from env
│   │   ├── db.py         # engine, SessionLocal, get_db dependency
│   │   ├── cache.py      # Redis wrapper (never raises on Redis failure)
│   │   ├── models.py     # Parcel ORM model + ParcelStatus enum
│   │   ├── schemas.py    # Pydantic request/response/error models
│   │   ├── errors.py     # AppError types + error envelope
│   │   ├── service.py    # business rules, ALLOWED_TRANSITIONS lives here only
│   │   └── routes.py     # HTTP layer: parse -> call service -> return
│   ├── alembic/ + alembic.ini
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
└── frontend/
    ├── src/
    │   ├── api/parcels.ts        # typed fetch client, error normalisation
    │   ├── types/parcel.ts       # mirrors the API contract below
    │   ├── composables/useNotify.ts
    │   ├── components/ParcelTable.vue, CreateParcelForm.vue, StatusActions.vue
    │   ├── plugins/vuetify.ts
    │   ├── App.vue
    │   └── main.ts
    ├── nginx.conf / vite.config.ts / Dockerfile
    └── package.json
```

## Commands

```bash
# Whole stack (works without a .env file; compose has defaults)
docker compose up --build
#   UI:      http://localhost:8080
#   API:     http://localhost:8000      Swagger: http://localhost:8000/docs

# Backend tests (no Postgres/Redis needed)
docker compose run --rm --no-deps backend pytest -q
# or locally
cd backend && python -m venv .venv && .venv/Scripts/activate && pip install -r requirements.txt && pytest -q

# Frontend checks
cd frontend && npm ci && npm run type-check && npm run build

# New migration after changing models.py (review the file before committing)
docker compose run --rm backend alembic revision --autogenerate -m "<msg>"
```

The shell on the dev machine is PowerShell on Windows; prefer commands that work
in both pwsh and the Linux containers.

## API contract (shared by backend and frontend)

Backend routes have no prefix. The browser calls `/api/...`; nginx (and the
Vite dev proxy) strip `/api` and forward to `backend:8000`, so there is no CORS.

| Method | Path                    | Success | Errors        |
| ------ | ----------------------- | ------- | ------------- |
| POST   | `/parcels`              | 201     | 409, 422      |
| GET    | `/parcels`              | 200     | 422           |
| GET    | `/parcels/{id}`         | 200     | 404, 422      |
| PATCH  | `/parcels/{id}`         | 200     | 404, 409, 422 |
| DELETE | `/parcels/{id}`         | 204     | 404, 409, 422 |
| PATCH  | `/parcels/{id}/status`  | 200     | 404, 409, 422 |
| GET    | `/health`               | 200     | (compose healthcheck only) |

Statuses: `PENDING`, `PACKED`, `SHIPPED`, `DELIVERED`, `CANCELLED`.

```jsonc
// Parcel
{ "id": 1, "tracking_number": "TH001", "sender_name": "A", "receiver_name": "B",
  "receiver_phone": "0812345678", "address_line": "99/1 ถ.พระราม 4",
  "subdistrict": "คลองเตย", "district": "คลองเตย", "province": "กรุงเทพมหานคร",
  "postal_code": "10110",
  "destination": "99/1 ถ.พระราม 4, คลองเตย, คลองเตย, กรุงเทพมหานคร 10110",
  "notes": "ฝากไว้ที่นิติบุคคล", "status": "PENDING",
  "allowed_transitions": ["PACKED", "CANCELLED"],          // computed by service
  "created_at": "2026-12-17T10:00:00Z", "updated_at": "2026-12-17T10:00:00Z" }

// POST /parcels body (unknown fields such as "status" -> 422; destination is composed by backend)
{ "tracking_number": "TH001", "sender_name": "A", "receiver_name": "B",
  "receiver_phone": "0812345678", "address_line": "99/1 ถ.พระราม 4",
  "subdistrict": "คลองเตย", "district": "คลองเตย", "province": "กรุงเทพมหานคร",
  "postal_code": "10110", "notes": "ฝากไว้ที่นิติบุคคล" }

// PATCH /parcels/{id}/status body
{ "status": "PACKED" }

// GET /parcels?page=1&page_size=10&status=PENDING
{ "items": [/* Parcel */], "total": 42, "page": 1, "page_size": 10 }

// Every non-2xx response
{ "error": { "code": "INVALID_STATUS_TRANSITION",
             "message": "Cannot change status from SHIPPED to CANCELLED",
             "details": { "current_status": "SHIPPED", "requested_status": "CANCELLED",
                          "allowed_transitions": ["DELIVERED"] } } }
```

| HTTP | `error.code`                  | When                                         |
| ---- | ----------------------------- | -------------------------------------------- |
| 404  | `PARCEL_NOT_FOUND`            | id does not exist                            |
| 404  | `NOT_FOUND`                   | unknown route                                |
| 409  | `DUPLICATE_TRACKING_NUMBER`   | unique constraint on `tracking_number` hit   |
| 409  | `INVALID_STATUS_TRANSITION`   | transition not allowed (incl. same status)   |
| 409  | `PARCEL_ACTION_NOT_ALLOWED`   | edit/delete not allowed in current status    |
| 422  | `VALIDATION_ERROR`            | body/query/path invalid; `details` = `[{field, message}]` |
| 500  | `INTERNAL_ERROR`              | unexpected; generic message, no stack trace  |
