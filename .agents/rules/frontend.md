---
trigger: glob
globs: "**/frontend/**"
description: Vue 3 + Vuetify 3 + TypeScript rules for the frontend SPA.
---

# Frontend rules

API shapes come from AGENTS.md ("API contract"). Implementation steps:
skill `frontend-ui`.

## Stack constraints
- Vue 3 `<script setup lang="ts">`, Vuetify 3 components, Vite. TypeScript
  `strict: true`; no `any` (use `unknown` and narrow).
- No router, no Pinia, no axios, no extra UI kits: one page, local component
  state, `ref`/`computed`, a small `fetch` wrapper.
- All HTTP goes through `src/api/parcels.ts`; components never call `fetch`.
  Base URL is the relative path `/api` (nginx in Docker, Vite proxy in dev).
- Types in `src/types/parcel.ts` mirror the contract exactly
  (`ParcelStatus` as a string-literal union, `Parcel`, `ParcelPage`,
  `ApiError`).

## Business logic stays on the server
- Never hard-code the transition table. Status buttons are rendered only from
  `parcel.allowed_transitions`; final statuses therefore show no buttons.
- Client validation (trim + required + max length) is only for fast feedback.
  The server response is the authority; show its message on failure.

## UX rules
- Table: Vuetify `v-data-table-server`; page, page_size and status filter are
  sent to the API. Changing the filter resets to page 1.
- Loading: table `loading` while fetching; submit button `loading` and
  disabled while creating; the clicked status button `loading` and that row's
  buttons disabled while patching. Prevent double submits.
- Notifications: one global `v-snackbar` via `useNotify()`; green for
  success, red for error. Error text = `error.message` from the envelope, or a
  generic "Network error, please try again" when the request failed outright.
- 422 on create: map `details[].field` to the matching form field's
  error-messages.
- Create form: 4 fields (`tracking_number`, `sender_name`, `receiver_name`,
  `destination`) with persistent above-field `<label>` elements and
  placeholders. After create success: notify (including `tracking_number`),
  reset the form, reload page 1.
- Status actions: clicking a transition or Cancel button opens a confirmation
  dialog (`v-dialog`) showing context (e.g. `tracking_number`, current status,
  target status) before calling `PATCH /parcels/{id}/status`; disable/show
  loading while the request is in flight.
- After status change success: notify, refresh the current page.
- After a 409 on status change: notify, then refresh the current page so the
  UI shows the real current status (another user may have changed it).
- Empty list shows a clear "No parcels" state, not a blank table.

## Style
- Components stay small (< ~150 lines). Props/emits are typed with
  `defineProps<...>()` / `defineEmits<...>()`.
- Status colours come from one `statusColor` map in a single file.
