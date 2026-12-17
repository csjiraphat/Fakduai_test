---
name: change-request
description: >-
  Use when the user asks to modify an existing business rule or field - for
  example add a new status, allow or forbid a transition, change validation
  limits, change page size limits or cache TTL, or add a parcel field -
  especially during a live interview edit.
---

# Change request (live rule edits)

The interview will ask for on-the-spot changes. Goal: smallest correct diff,
explained while making it, with a test proving it.

## Steps
1. **Restate** the new rule in one sentence and list the edge cases it
   touches (final states, cancel, same status). Ask if anything is unclear.
2. **Locate** the single source using the map below. Show the user the exact
   lines before editing.
3. **Test first**: add or change the test that captures the new rule; run it
   and show it failing.
4. **Edit** the source; follow the ripple list for that change type only.
5. **Run all backend tests** (and `npm run type-check` if the frontend
   changed). Show the output.
6. **Explain** in 3-5 lines: what changed, why there, what did not need to
   change and why (e.g. the UI updated itself via `allowed_transitions`).
7. Commit as one small commit (`feat: allow cancel from SHIPPED`).

## Where things live

| Change                                  | Source                                   | Ripple                                                                 |
| --------------------------------------- | ---------------------------------------- | ---------------------------------------------------------------------- |
| Allow/forbid a transition               | `ALLOWED_TRANSITIONS` in `service.py`    | tests only; UI follows automatically                                   |
| New status (e.g. `RETURNED`)            | `ParcelStatus` in `models.py` + table    | Alembic migration updating `ck_parcels_status`; frontend `ParcelStatus` type, `statusColor`, filter options; tests; AGENTS.md contract |
| Validation (length, required, pattern)  | `schemas.py` field types                 | Alembic migration if column length changes; form rules; tests          |
| New parcel field                        | `models.py`, `schemas.py`                | migration, `ParcelOut`, frontend type/table/form, tests, AGENTS.md     |
| Page size limit / default               | list query params in `routes.py`         | frontend items-per-page options; tests                                 |
| Cache TTL                               | `CACHE_TTL_SECONDS` env / `config.py`    | `.env.example`, README                                                 |
| New error case                          | new `AppError` subclass in `errors.py`   | route `responses=` docs, AGENTS.md error table, tests                  |

## Why
- One source per rule means one edit per rule change; if a change needs
  edits in two places that encode the *same* rule, flag it as a design smell.
- Test-first makes the demo convincing: red, then green.
- Existing rows are not touched by a status-rule change. If a change would
  invalidate existing data (e.g. removing a status), stop and ask how to
  migrate it.

## Checklist
- [ ] New rule restated and confirmed.
- [ ] Failing test shown, then passing.
- [ ] Only files from the ripple list changed.
- [ ] Migration added and reviewed when the DB schema or CHECK changed.
- [ ] AGENTS.md contract updated if API shape or codes changed.
- [ ] Full test suite green.
