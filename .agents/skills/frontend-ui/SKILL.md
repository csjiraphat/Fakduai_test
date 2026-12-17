---
name: frontend-ui
description: >-
  Use when building or changing the Vue 3 + Vuetify frontend in frontend/ -
  the parcel table with pagination and status filter, the create form, the
  status change buttons, the API client, loading states, or success/error
  notifications.
---

# Frontend UI (Vue 3 + Vuetify 3 + TypeScript)

Constraints live in `.agents/rules/frontend.md`; data shapes in AGENTS.md.

## Build order
1. **Scaffold** (after dependency approval) - Vite `vue-ts` template,
   add Vuetify 3 + `vite-plugin-vuetify`. `vite.config.ts` proxies `/api` to
   `http://localhost:8000` with `rewrite: p => p.replace(/^\/api/, '')`.
   Add `type-check` script (`vue-tsc --noEmit`).
2. **Types** - `src/types/parcel.ts`: `ParcelStatus`, `Parcel`, `ParcelPage`,
   `ParcelCreate`, `ApiErrorBody`.
3. **API client** - `src/api/parcels.ts`:
   - one `request<T>(path, init)` that calls `fetch('/api' + path)`, parses
     JSON, and on non-2xx throws `ApiError { status, code, message, details }`
     built from the envelope; network failures become
     `ApiError { status: 0, code: 'NETWORK_ERROR' }`.
   - `listParcels({ page, pageSize, status })`, `createParcel(body)`,
     `updateStatus(id, status)`.
4. **Notify** - `src/composables/useNotify.ts`: module-level reactive state
   `{ show, text, color }` with `success(msg)` / `error(msg)`; one
   `v-snackbar` in `App.vue`.
5. **ParcelTable.vue** - `v-data-table-server` with `items`, `items-length`
   (= `total`), `loading`, `v-model:page`, `v-model:items-per-page`
   (options 10/20/50/100), `@update:options` triggers load. A `v-select` for
   status with an "All" option above it. Columns: tracking number, sender,
   receiver, destination, status chip, updated at, actions.
6. **StatusActions.vue** - props `parcel`; renders one small button per value
   in `parcel.allowed_transitions` (CANCELLED styled as error/outlined);
   clicking any status or Cancel button opens a confirmation `v-dialog` with
   parcel context (`tracking_number`, current status, target status) and
   Confirm/Cancel buttons with loading/disabled state while patching; emits
   `changed` / `failed`. Shows "-" when the list is empty.
7. **CreateParcelForm.vue** - `v-form` with four `v-text-field`s (`tracking_number`,
   `sender_name`, `receiver_name`, `destination`), each with a persistent
   above-field `<label>` and `placeholder`, rules `v => !!v?.trim() || 'Required'`
   and max length; submit trims values, calls the API, maps 422 `details[].field`
   to field errors, includes `tracking_number` in the success notification,
   emits `created`.
8. **App.vue** - layout: form card on top, table below; wires `created` to
   "reset to page 1 and reload".

## Why these choices
- **`allowed_transitions` from the API** - keeps one transition table (in the
  backend service). If the rule changes in the interview, the UI follows with
  zero frontend edits.
- **Server-side pagination table** - the API already pages; loading every row
  to page on the client would not scale and would bypass the requirement.
- **Refresh after 409** - the UI may be showing a stale status; refreshing is
  the simplest honest fix and demonstrates the concurrency handling.
- **Relative `/api` base URL** - same build works in Docker (nginx) and in
  dev (Vite proxy); no build-time URL, no CORS.
- **No Pinia/router/axios** - one screen with little shared state; fewer
  concepts to explain.

## Checklist
- [ ] `npm run type-check` and `npm run build` pass with no errors.
- [ ] Paging, page size and status filter hit the API with correct params;
      filter change resets to page 1; total shown correctly.
- [ ] Create: blank/whitespace fields blocked client-side; persistent above-field
      labels and placeholders on all 4 fields; server 422 and 409 (duplicate)
      messages appear; success notification shows `tracking_number`, resets form
      and reloads page 1.
- [ ] Only allowed status buttons render; DELIVERED/CANCELLED rows show none;
      clicking any status or Cancel button opens a confirmation dialog before
      patching.
- [ ] Loading indicators on table, submit and the clicked status button;
      no double submit.
- [ ] Status change 409 shows the API message and refreshes the row.
- [ ] Backend stopped -> a readable network error, no blank screen.
- [ ] Empty state "No parcels" visible when the filter returns nothing.
