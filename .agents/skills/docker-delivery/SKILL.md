---
name: docker-delivery
description: >-
  Use when creating or changing docker-compose.yml, Dockerfiles, nginx.conf,
  .env.example, .gitignore/.gitattributes, the README, or when preparing the
  repository for submission so the whole stack starts with one
  `docker compose up --build`.
---

# Docker & delivery

Goal: a reviewer clones the repo, runs `docker compose up --build`, and gets
a working UI, API and Swagger - no `.env` copy, no manual migration.

## Services (`docker-compose.yml`)

| Service    | Image / build              | Healthcheck                                   | depends_on (condition) |
| ---------- | -------------------------- | --------------------------------------------- | ---------------------- |
| `db`       | `postgres:16-alpine`       | `pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB` | -                   |
| `redis`    | `redis:7-alpine`           | `redis-cli ping`                              | -                      |
| `backend`  | `./backend`                | python `urllib` GET `http://localhost:8000/health` | db, redis: `service_healthy` |
| `frontend` | `./frontend` (node build -> nginx) | `wget -qO- http://localhost/`         | backend: `service_healthy` |

- Backend `command`:
  `sh -c "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"`.
  Migration in `command` (not the image ENTRYPOINT) so
  `docker compose run --rm --no-deps backend pytest` skips it.
- Every variable uses a default: `${POSTGRES_PASSWORD:-parcel}` etc., so it
  works without `.env`. `.env` (if present) overrides.
- Ports to host: frontend `${FRONTEND_PORT:-8080}:80`, backend
  `${BACKEND_PORT:-8000}:8000` (Swagger). Do not publish 5432/6379 by default
  to avoid clashes with local installs.
- Named volume `pgdata` for PostgreSQL. Redis needs no volume (cache only).
- Healthchecks use `interval: 5s`, `retries: 10`, `start_period` where needed.

## Images
- Backend: `python:3.12-slim`, `PYTHONDONTWRITEBYTECODE=1`,
  `PYTHONUNBUFFERED=1`, install `requirements.txt` before copying source
  (layer cache), non-root user.
- Frontend: stage 1 `node:22-alpine` `npm ci && npm run build`; stage 2
  `nginx:alpine` with `dist/` and `nginx.conf`:
  - `location /api/ { proxy_pass http://backend:8000/; }` (trailing slash
    strips `/api`)
  - `location / { try_files $uri $uri/ /index.html; }`
- `.dockerignore` in both: `node_modules`, `dist`, `.venv`, `__pycache__`,
  `.env`, `.git`.

## Repo hygiene
- `.gitignore`: `.env`, `.venv/`, `__pycache__/`, `.pytest_cache/`,
  `node_modules/`, `dist/`, `*.log`.
- `.gitattributes`: `* text=auto eol=lf` (at least `*.sh`, `*.conf`, `*.yml`).
  The dev machine is Windows; CRLF in a shell script or nginx.conf breaks
  inside Linux containers.
- `.env.example` lists every variable with a comment:
  `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `DATABASE_URL`,
  `REDIS_URL`, `CACHE_TTL_SECONDS`, `BACKEND_PORT`, `FRONTEND_PORT`.

## README.md sections
1. What it is (2 lines) + stack.
2. Run: `docker compose up --build`; URLs (UI, API, Swagger); optional
   `cp .env.example .env`; stop with `docker compose down` (add `-v` only to
   wipe data).
3. Run tests: Docker and local commands.
4. API summary + status flow diagram + error envelope (link to Swagger).
5. Design decisions: transition table location, row lock, cache-aside,
   409 vs 422, SQLite for unit tests.
6. Known limitations: stale-cache window (bounded by TTL), SQLite does not
   test `FOR UPDATE`, no auth (out of scope).
7. AI usage note: AI-assisted, every part reviewed and understood.

## Checklist
- [ ] Fresh clone, no `.env`: `docker compose up --build` -> all four
      services `healthy` (`docker compose ps`).
- [ ] UI at :8080 lists/creates/updates; Swagger at :8000/docs works.
- [ ] Migration applied automatically (table exists on first boot).
- [ ] `docker compose stop redis` -> parcel detail still loads.
- [ ] `docker compose run --rm --no-deps backend pytest -q` passes.
- [ ] `git status` shows no `.env`, `node_modules`, `dist`, `.venv`.
- [ ] README commands copy-paste and work as written.
