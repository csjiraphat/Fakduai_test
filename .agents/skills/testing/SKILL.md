---
name: testing
description: >-
  Use when writing, running or fixing backend tests in backend/tests/ - status
  transition rules, create validation, duplicate tracking numbers, list
  pagination, Redis cache-aside and invalidation, or before declaring any
  backend change done.
---

# Backend testing (pytest)

Requirement: at least 5 backend unit tests. Target ~15 small, named cases;
they double as executable documentation of the rules in
`.agents/rules/backend.md`.

## Setup
- `backend/tests/conftest.py`:
  - SQLite in-memory engine with `StaticPool` and
    `connect_args={"check_same_thread": False}`; create tables from
    `Base.metadata` (tests only; the app uses Alembic).
  - `FakeCache` - dict-backed, same interface as `cache.Cache`, records calls
    (`gets`, `sets`, `deletes`) so tests can assert on them. A `BrokenCache`
    whose methods behave like Redis is down (return `None`/no-op after logging),
    or a cache built on a Redis client that raises `ConnectionError`, to prove
    the wrapper swallows errors.
  - `client` fixture: `TestClient(app)` with `dependency_overrides` for
    `get_db` and `get_cache`.
  - `make_parcel(status=...)` helper to insert a row directly in a given state.
- Tests must not need Docker, PostgreSQL or Redis.
- Run: `cd backend && pytest -q` or
  `docker compose run --rm --no-deps backend pytest -q`.

## Required cases (minimum set)
Pure rule tests call `ensure_transition` directly; API tests go through
`client`.

| # | Test | Expect |
|---|------|--------|
| 1 | Happy path PENDING->PACKED->SHIPPED->DELIVERED via PATCH | 200 each, final `allowed_transitions == []` |
| 2 | Skip a step (parametrize: PENDING->SHIPPED, PENDING->DELIVERED, PACKED->DELIVERED) | 409 `INVALID_STATUS_TRANSITION` |
| 3 | Go backwards (PACKED->PENDING, SHIPPED->PACKED, DELIVERED->SHIPPED) | 409 |
| 4 | Cancel from PENDING and PACKED succeeds; from SHIPPED fails | 200 / 200 / 409 |
| 5 | Final states: DELIVERED and CANCELLED to every status | 409 |
| 6 | Same status (PENDING->PENDING) | 409 |
| 7 | Create with blank / whitespace-only fields (parametrize per field) | 422 `VALIDATION_ERROR`, `details[0].field` names the field |
| 8 | Create trims values and always starts `PENDING`; body with `status` | 201 trimmed + PENDING / 422 |
| 9 | Duplicate `tracking_number` | 409 `DUPLICATE_TRACKING_NUMBER` |
| 10 | GET / PATCH unknown id | 404 `PARCEL_NOT_FOUND` |
| 11 | Cache: second GET is a cache hit (no DB re-read, FakeCache `gets` hit) | same body |
| 12 | Cache invalidation: GET (cached) -> PATCH -> FakeCache key deleted -> GET returns new status | new status |
| 13 | Redis down: GET with broken cache still returns 200 from DB | 200 |
| 14 | List: `page`, `page_size`, `status` filter, `total`, order `created_at DESC, id DESC` | correct slice |
| 15 | List validation: `page=0`, `page_size=101`, `status=FOO` | 422 |

Parametrize instead of copy-pasting; each test name states the rule
(`test_cannot_cancel_after_shipped`).

## Why this design
- **Pure function for transitions** - the most important rule is testable in
  microseconds with no fixtures, and is the first thing to edit live.
- **SQLite + fake cache** - tests run anywhere in seconds, which the
  reviewer will appreciate. Trade-off (state it in README): SQLite ignores
  `FOR UPDATE` and differs from PostgreSQL in some constraints, so the row
  lock itself is not exercised by unit tests; it is verified manually with
  two concurrent PATCH requests against the Docker stack.
- **Asserting on `error.code`, not message text** - messages can be reworded
  without breaking tests.

## Checklist
- [ ] `pytest -q` green; count of collected tests reported in the summary.
- [ ] Every row of the status table in `backend.md` has at least one test.
- [ ] Every error code in AGENTS.md is asserted at least once.
- [ ] Cache hit, invalidation-after-commit and Redis-down are all covered.
- [ ] No test depends on another test's data or on execution order.
