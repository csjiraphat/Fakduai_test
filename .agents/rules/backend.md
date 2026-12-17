---
trigger: glob
globs: "**/backend/**"
description: Business rules, API behaviour, data and cache rules for the FastAPI backend.
---

# Backend rules

API shapes and error codes are defined once in AGENTS.md ("API contract").
This file defines behaviour. Implementation steps: skill `backend-api`.

## Layers (one direction only: routes -> service -> models/db/cache)
- `routes.py`: HTTP only. Parse input via Pydantic, call one service function,
  return a schema. No business logic, no SQL, no Redis calls.
- `service.py`: all business rules, transactions, cache read/invalidate.
  Raises `AppError` subclasses; never `HTTPException`.
- `errors.py` + handlers in `main.py`: map every error to the single envelope.
- Use sync SQLAlchemy 2 style (`select()`, `Session`) and plain `def` routes.

## Status rules
`ALLOWED_TRANSITIONS` in `service.py` is the only place transitions are
defined. Everything else (validation, `allowed_transitions` in responses,
frontend buttons) derives from it.

| From      | Allowed to           |
| --------- | -------------------- |
| PENDING   | PACKED, CANCELLED    |
| PACKED    | SHIPPED, CANCELLED   |
| SHIPPED   | DELIVERED            |
| DELIVERED | (none, final)        |
| CANCELLED | (none, final)        |

- Anything not in the table is rejected with 409 `INVALID_STATUS_TRANSITION`,
  including skipping, going back, cancelling after SHIPPED, changing a final
  status, and setting the same status again.
- A value that is not a `ParcelStatus` member is 422 (schema), not 409.
- Order of checks in PATCH: 422 (body/path) -> 404 (load) -> 409 (rule).

## Concurrency
- PATCH loads the row with `SELECT ... FOR UPDATE` (`.with_for_update()`)
  inside the transaction, validates against the locked current status, writes,
  commits. Two concurrent requests serialise; the second sees the new status
  and gets 409 if its transition is no longer valid.

## Create and validation
- Create body: `tracking_number`, `sender_name`, `receiver_name`,
  `destination`. Strip leading/trailing whitespace first, then require
  non-empty. Max lengths: tracking_number 50, names 100, destination 255.
- `extra="forbid"` on request models: sending `status` (or any unknown field)
  is 422. New parcels are always `PENDING`, set by the service.
- `tracking_number` is user-supplied, stored trimmed, case-sensitive.
  Uniqueness is enforced by a DB unique constraint
  (`uq_parcels_tracking_number`). Catch `IntegrityError` on commit, roll back,
  raise 409 `DUPLICATE_TRACKING_NUMBER`. Do not rely on a pre-check alone
  (race condition).

## Data model (`parcels`)
- `id` integer PK (identity); `status` VARCHAR(20) with a CHECK constraint
  listing the five values (simpler Alembic migrations than a PG enum).
- `created_at`, `updated_at`: `timestamptz`, server default `now()`;
  `updated_at` changes on every status update. API returns ISO 8601 UTC.
- Index on `(status, created_at DESC, id DESC)` serves the filtered list.
- Schema changes only via Alembic migrations; never `create_all()` in app code.

## List
- Query params: `page` >= 1 (default 1), `page_size` 1..100 (default 10),
  optional `status` (enum). Out-of-range or unknown values -> 422, no clamping.
- Order is always `created_at DESC, id DESC` (id breaks ties so pages are
  stable). `total` is a `COUNT` with the same filter. A page past the end
  returns `items: []` with the real `total`. The list is not cached.

## Cache (cache-aside, `GET /parcels/{id}` only)
- Key `parcel:{id}`, value = serialized `ParcelOut` JSON, TTL from
  `CACHE_TTL_SECONDS` (default 60).
- Read: try Redis -> hit returns it; miss loads DB, then sets the key. 404s
  are not cached.
- Write: after a successful status update **commit**, delete the key. Never
  delete before commit (a reader could re-cache the old row).
- Redis failure must never fail a request: `cache.py` catches `RedisError`,
  logs a warning, and behaves as a miss/no-op. Use short socket timeouts
  (~0.5 s) so a dead Redis does not stall requests.
- Known limitation (document in README): a reader that loaded the old row
  just before commit can write it back after the delete, and a delete can be
  lost if Redis is down. Either case is stale for at most the TTL; the short
  TTL is the mitigation. PostgreSQL stays the source of truth.

## Errors
- Handlers in `main.py` for `AppError`, `RequestValidationError`,
  Starlette `HTTPException`, and a catch-all `Exception` (500, logs the stack
  trace server-side, generic message to the client).
- Messages are short English sentences that a UI can show directly.

## Swagger
- Every route declares `response_model`, `status_code`, `summary`, and
  `responses` for its error codes using the `ErrorResponse` schema, plus
  example request bodies, so `/docs` is usable for manual testing.
