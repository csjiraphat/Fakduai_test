---
name: backend-api
description: >-
  Use when creating or changing anything in backend/ - FastAPI routes, the
  service layer and status transitions, SQLAlchemy models, Alembic migrations,
  the Redis cache, error handling, or Swagger docs for the parcel API.
---

# Backend API (FastAPI)

Behaviour is defined in `.agents/rules/backend.md`; the contract is in
AGENTS.md. This skill is the build order and the reasoning to explain.

## Build order
Implement and verify in this order; each step is a small commit.

1. **Skeleton** - `config.py` (pydantic-settings: `DATABASE_URL`, `REDIS_URL`,
   `CACHE_TTL_SECONDS`), `main.py` with `GET /health`, `requirements.txt`.
2. **Model + migration** - `models.py`: `ParcelStatus(StrEnum)` and `Parcel`
   with the unique and CHECK constraints named explicitly
   (`uq_parcels_tracking_number`, `ck_parcels_status`). Generate the first
   Alembic revision, read it, fix anything autogenerate missed (CHECK
   constraints, index order).
3. **Errors** - `errors.py`: `AppError(status_code, code, message, details)`
   with subclasses `ParcelNotFound`, `DuplicateTrackingNumber`,
   `InvalidStatusTransition`. Register the four handlers in `main.py` so
   *every* response, including FastAPI's own 422 and unknown routes, uses the
   envelope.
4. **Schemas** - `schemas.py`: a reusable
   `NonBlankStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=N)]`;
   `ParcelCreate` and `StatusUpdate` with `ConfigDict(extra="forbid")`;
   `ParcelOut` (`from_attributes=True`), `ParcelPage`, `ErrorResponse`.
5. **Service** - `service.py`:
   - `ALLOWED_TRANSITIONS: dict[ParcelStatus, frozenset[ParcelStatus]]`
   - `ensure_transition(current, target)` - pure function, raises
     `InvalidStatusTransition`. Easiest thing to unit test and to change live.
   - `create_parcel`, `list_parcels`, `get_parcel` (cache-aside),
     `update_status` (lock -> validate -> write -> commit -> invalidate).
   - `to_out(parcel)` builds `ParcelOut` incl. `allowed_transitions`.
6. **Cache** - `cache.py`: class with `get(key) -> str | None`,
   `set(key, value, ttl)`, `delete(key)`; each wraps Redis in
   `try/except RedisError` and logs. Inject it with a FastAPI dependency so
   tests can pass a fake.
7. **Routes** - `routes.py`: four endpoints, thin, with full OpenAPI metadata.
8. **Verify** - run the `testing` skill; open `/docs` and exercise every error
   path once by hand.

## Key snippets

```python
ALLOWED_TRANSITIONS = {
    ParcelStatus.PENDING:   frozenset({ParcelStatus.PACKED, ParcelStatus.CANCELLED}),
    ParcelStatus.PACKED:    frozenset({ParcelStatus.SHIPPED, ParcelStatus.CANCELLED}),
    ParcelStatus.SHIPPED:   frozenset({ParcelStatus.DELIVERED}),
    ParcelStatus.DELIVERED: frozenset(),
    ParcelStatus.CANCELLED: frozenset(),
}

def update_status(db: Session, cache: Cache, parcel_id: int, target: ParcelStatus) -> ParcelOut:
    parcel = db.scalars(
        select(Parcel).where(Parcel.id == parcel_id).with_for_update()
    ).one_or_none()
    if parcel is None:
        raise ParcelNotFound(parcel_id)
    ensure_transition(parcel.status, target)
    parcel.status = target
    db.commit()                      # lock released here
    cache.delete(cache_key(parcel_id))   # only after commit
    db.refresh(parcel)
    return to_out(parcel)
```

## Why these choices (be ready to explain)
- **Transition table as data, in one place** - a lookup is easier to read
  and change than nested `if`s; adding a status or a path is a one-line edit
  plus a test.
- **`FOR UPDATE` over conditional UPDATE** - reads like normal code (load,
  check, save) and the lock makes "check then write" atomic. Alternative:
  `UPDATE ... WHERE id=:id AND status=:expected` and check `rowcount`; worth
  mentioning, not worth the extra branching here.
- **Catch `IntegrityError` instead of only pre-checking** - two creates with
  the same number can both pass a pre-check; only the DB constraint is safe.
- **Cache delete after commit** - deleting first opens a window where a reader
  caches the old row for a full TTL.
- **Redis errors swallowed in `cache.py`** - the cache is an optimisation;
  PostgreSQL must keep serving if Redis is down.
- **409 vs 422** - 422 means the request itself is malformed (blank field,
  unknown status). 409 means it is well-formed but conflicts with current
  state (duplicate, illegal transition).
- **VARCHAR + CHECK instead of PG ENUM** - adding a status later is a simple
  migration that changes one constraint, not `ALTER TYPE`.
- **Sync SQLAlchemy** - the app is tiny; sync code is simpler to read, test
  and debug, and FastAPI runs `def` routes in a threadpool.

## Checklist
- [ ] Transition table exists only in `service.py`; grep finds no other copy.
- [ ] Same-status, skip, backward, cancel-after-SHIPPED, final-status all 409.
- [ ] Unknown status value, blank/whitespace field, extra `status` on create,
      `page=0`, `page_size=101`, `GET /parcels/abc` all 422 with envelope.
- [ ] Duplicate tracking number -> 409, session rolled back.
- [ ] Unknown route -> 404 envelope; unexpected exception -> 500 envelope,
      no stack trace in body.
- [ ] Cache: hit skips DB, miss populates, PATCH deletes after commit,
      Redis stopped -> GET still 200.
- [ ] List order `created_at DESC, id DESC`, `total` matches filter.
- [ ] `/docs` shows every endpoint with examples and error responses.
- [ ] Tests pass.
