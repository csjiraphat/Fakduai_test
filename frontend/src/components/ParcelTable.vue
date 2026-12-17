<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useDisplay } from 'vuetify'
import { ApiError, deleteParcel, listParcels } from '@/api/parcels'
import EditParcelDialog from '@/components/EditParcelDialog.vue'
import ParcelDetailDialog from '@/components/ParcelDetailDialog.vue'
import StatusActions from '@/components/StatusActions.vue'
import { useNotify } from '@/composables/useNotify'
import {
  PARCEL_STATUSES,
  statusColor,
  type Parcel,
  type ParcelStatus,
} from '@/types/parcel'

const emit = defineEmits<{
  create: []
}>()

const { mdAndUp } = useDisplay()
const notify = useNotify()

const items = ref<Parcel[]>([])
const total = ref(0)
const loading = ref(false)
const page = ref(1)
const pageSize = ref(10)
const statusFilter = ref<ParcelStatus | null>(null)
const detailParcelId = ref<number | null>(null)
const editingParcel = ref<Parcel | null>(null)
const deletingParcel = ref<Parcel | null>(null)
const deleting = ref(false)
const headerCreateRef = ref<HTMLElement | null>(null)
const showCreateFab = ref(false)
let rafId: number | null = null

function updateFabVisibility(): void {
  if (!headerCreateRef.value) {
    return
  }
  const rect = headerCreateRef.value.getBoundingClientRect()
  showCreateFab.value = rect.bottom < 64
}

function scheduleFabUpdate(): void {
  if (rafId !== null) {
    return
  }
  rafId = window.requestAnimationFrame(() => {
    rafId = null
    updateFabVisibility()
  })
}
const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize.value)))

const statusOptions: Array<{ title: string; value: ParcelStatus | null }> = [
  { title: 'All', value: null },
  ...PARCEL_STATUSES.map((s) => ({ title: s, value: s })),
]

const headers = [
  { title: '#', key: 'row_number', sortable: false, width: '56px' },
  { title: 'Tracking #', key: 'tracking_number', sortable: false },
  { title: 'Sender', key: 'sender_name', sortable: false },
  { title: 'Receiver', key: 'receiver_name', sortable: false },
  { title: 'Destination', key: 'destination', sortable: false },
  { title: 'Status', key: 'status', sortable: false },
  { title: 'Updated', key: 'updated_at', sortable: false },
  { title: 'Update Status', key: 'status_actions', sortable: false },
  { title: 'Manage', key: 'manage', sortable: false, align: 'end' as const },
]

function formatDate(iso: string): string {
  const date = new Date(iso)
  return Number.isNaN(date.getTime()) ? iso : date.toLocaleString()
}

async function loadParcels(): Promise<void> {
  loading.value = true
  try {
    const data = await listParcels({
      page: page.value,
      pageSize: pageSize.value,
      status: statusFilter.value,
    })
    items.value = data.items
    total.value = data.total
  } catch (err: unknown) {
    const message =
      err instanceof ApiError ? err.message : 'Network error, please try again'
    notify.error(message)
  } finally {
    loading.value = false
  }
}

function onStatusFilterChange(): void {
  page.value = 1
  void loadParcels()
}

function onPageSizeChange(): void {
  page.value = 1
  void loadParcels()
}

function handleStatusFailed(err: unknown): void {
  if (err instanceof ApiError && err.status === 409) {
    void loadParcels()
  }
}

function resetAndReload(): void {
  page.value = 1
  void loadParcels()
}

function canEdit(parcel: Parcel): boolean {
  return parcel.status === 'PENDING' || parcel.status === 'PACKED'
}

function canDelete(parcel: Parcel): boolean {
  return parcel.status === 'PENDING' || parcel.status === 'CANCELLED'
}

async function confirmDelete(): Promise<void> {
  if (!deletingParcel.value || deleting.value) {
    return
  }
  const target = deletingParcel.value
  deleting.value = true
  try {
    await deleteParcel(target.id)
    notify.success(`Parcel deleted (${target.tracking_number})`)
    deletingParcel.value = null
    await loadParcels()
  } catch (err: unknown) {
    const message =
      err instanceof ApiError ? err.message : 'Network error, please try again'
    notify.error(message)
    deletingParcel.value = null
    if (err instanceof ApiError && err.status === 409) {
      await loadParcels()
    }
  } finally {
    deleting.value = false
  }
}

defineExpose({ resetAndReload })

onMounted(() => {
  if (!mdAndUp.value) {
    void loadParcels()
  }
  updateFabVisibility()
  window.addEventListener('scroll', scheduleFabUpdate, { passive: true })
  window.addEventListener('resize', scheduleFabUpdate, { passive: true })
})

onBeforeUnmount(() => {
  window.removeEventListener('scroll', scheduleFabUpdate)
  window.removeEventListener('resize', scheduleFabUpdate)
  if (rafId !== null) {
    window.cancelAnimationFrame(rafId)
  }
})
</script>

<template>
  <v-card rounded="lg" elevation="1" border class="parcel-table-card">
    <div
      class="d-flex flex-wrap align-center justify-space-between ga-3 px-4 px-sm-6 pt-4 pt-sm-5 pb-4"
    >
      <div class="d-flex align-center ga-3">
        <v-avatar color="primary" variant="tonal" rounded="lg" size="42">
          <v-icon icon="mdi-format-list-bulleted-square" />
        </v-avatar>
        <div>
          <div class="d-flex align-center ga-2">
            <span class="text-h6 font-weight-bold lh-tight">Parcels</span>
            <v-chip size="x-small" color="primary" variant="tonal" label>
              {{ total }} total
            </v-chip>
          </div>
          <div class="text-body-2 text-medium-emphasis">
            Track shipment progress, edit details, or update delivery status
          </div>
        </div>
      </div>

      <div class="d-flex flex-wrap align-center ga-2 w-100 w-md-auto justify-end">
        <v-select
          v-model="statusFilter"
          :items="statusOptions"
          label="Filter by status"
          prepend-inner-icon="mdi-filter-variant"
          density="compact"
          variant="outlined"
          rounded="lg"
          bg-color="grey-lighten-5"
          hide-details
          class="flex-grow-1 flex-sm-grow-0"
          style="min-width: 170px"
          @update:model-value="onStatusFilterChange"
        />
        <div ref="headerCreateRef" class="flex-grow-1 flex-sm-grow-0">
          <v-btn
            color="primary"
            variant="flat"
            rounded="lg"
            prepend-icon="mdi-plus"
            block
            @click="emit('create')"
          >
            <span class="d-none d-sm-inline">Create Parcel</span>
            <span class="d-inline d-sm-none">Create</span>
          </v-btn>
        </div>
      </div>
    </div>

    <v-divider />

    <v-data-table-server
      v-if="mdAndUp"
      v-model:page="page"
      v-model:items-per-page="pageSize"
      :headers="headers"
      :items="items"
      :items-length="total"
      :loading="loading"
      hover
      class="parcel-data-table"
      @update:options="loadParcels"
    >
      <template #item.row_number="{ index }">
        <span class="text-body-2 text-medium-emphasis font-weight-medium">
          {{ (page - 1) * pageSize + index + 1 }}
        </span>
      </template>

      <template #item.tracking_number="{ item }">
        <button
          type="button"
          class="tracking-btn tracking-code font-weight-bold text-primary"
          title="View parcel details"
          @click="detailParcelId = item.id"
        >
          {{ item.tracking_number }}
        </button>
      </template>

      <template #item.receiver_name="{ item }">
        <div class="font-weight-medium">{{ item.receiver_name }}</div>
        <div class="text-caption text-medium-emphasis d-flex align-center ga-1">
          <v-icon icon="mdi-phone-outline" size="12" />
          {{ item.receiver_phone }}
        </div>
      </template>

      <template #item.destination="{ item }">
        <div>{{ item.destination }}</div>
        <div
          v-if="item.notes"
          class="text-caption text-medium-emphasis d-flex align-center ga-1 mt-1"
        >
          <v-icon icon="mdi-note-text-outline" size="13" />
          <span>{{ item.notes }}</span>
        </div>
      </template>

      <template #item.status="{ item }">
        <v-chip :color="statusColor[item.status]" size="small" label>
          {{ item.status }}
        </v-chip>
      </template>

      <template #item.updated_at="{ item }">
        {{ formatDate(item.updated_at) }}
      </template>

      <template #item.status_actions="{ item }">
        <StatusActions
          :parcel="item"
          @changed="loadParcels"
          @failed="handleStatusFailed"
        />
      </template>

      <template #item.manage="{ item }">
        <div class="d-inline-flex align-center ga-1 flex-nowrap">
          <v-tooltip text="View details" location="top">
            <template #activator="{ props: tipProps }">
              <span v-bind="tipProps" class="d-inline-block">
                <v-btn
                  icon="mdi-eye-outline"
                  size="small"
                  variant="text"
                  color="secondary"
                  @click="detailParcelId = item.id"
                />
              </span>
            </template>
          </v-tooltip>

          <v-tooltip
            :text="
              canEdit(item)
                ? 'Edit parcel'
                : `Cannot edit in ${item.status} status`
            "
            location="top"
          >
            <template #activator="{ props: tipProps }">
              <span v-bind="tipProps" class="d-inline-block">
                <v-btn
                  icon="mdi-pencil-outline"
                  size="small"
                  variant="text"
                  color="primary"
                  :disabled="!canEdit(item)"
                  @click="editingParcel = item"
                />
              </span>
            </template>
          </v-tooltip>

          <v-tooltip
            :text="
              canDelete(item)
                ? 'Delete parcel'
                : `Cannot delete in ${item.status} status`
            "
            location="top"
          >
            <template #activator="{ props: tipProps }">
              <span v-bind="tipProps" class="d-inline-block">
                <v-btn
                  icon="mdi-delete-outline"
                  size="small"
                  variant="text"
                  color="error"
                  :disabled="!canDelete(item)"
                  @click="deletingParcel = item"
                />
              </span>
            </template>
          </v-tooltip>
        </div>
      </template>

      <template #no-data>
        <div class="py-10 text-center text-medium-emphasis">
          <v-icon
            icon="mdi-package-variant-closed-remove"
            size="36"
            class="mb-2 opacity-60"
          />
          <div class="text-body-1 font-weight-medium">No parcels</div>
          <div class="text-caption">
            Try changing the status filter or create a new parcel above.
          </div>
        </div>
      </template>

      <template #bottom>
        <v-divider />
        <div
          class="d-flex flex-wrap align-center justify-space-between ga-4 px-4 py-3"
        >
          <div class="d-flex align-center ga-2">
            <span class="text-body-2 text-medium-emphasis">Items per page:</span>
            <v-select
              v-model="pageSize"
              :items="[10, 20, 50, 100]"
              density="compact"
              variant="outlined"
              hide-details
              style="width: 88px"
              @update:model-value="onPageSizeChange"
            />
          </div>

          <div class="d-flex flex-wrap align-center ga-3 ml-auto">
            <span class="text-body-2 text-medium-emphasis">
              Page <strong>{{ page }}</strong> of <strong>{{ totalPages }}</strong>
              ({{ total }} items)
            </span>
            <v-pagination
              v-model="page"
              :length="totalPages"
              :total-visible="5"
              density="comfortable"
              rounded="lg"
              active-color="primary"
              @update:model-value="loadParcels"
            />
          </div>
        </div>
      </template>
    </v-data-table-server>

    <div v-else>
      <v-progress-linear v-if="loading" indeterminate color="primary" />

      <div v-if="items.length === 0 && !loading" class="py-10 text-center text-medium-emphasis px-4">
        <v-icon
          icon="mdi-package-variant-closed-remove"
          size="36"
          class="mb-2 opacity-60"
        />
        <div class="text-body-1 font-weight-medium">No parcels</div>
        <div class="text-caption">
          Try changing the status filter or click Create Parcel above.
        </div>
      </div>

      <div v-else class="d-flex flex-column ga-3 pa-3 pa-sm-4 bg-grey-lighten-5">
        <v-sheet
          v-for="(item, index) in items"
          :key="item.id"
          border
          rounded="lg"
          class="pa-3 bg-white"
        >
          <div class="d-flex align-center justify-space-between ga-2 mb-2">
            <div class="d-flex align-center ga-2">
              <span class="text-caption text-medium-emphasis font-weight-bold">
                #{{ (page - 1) * pageSize + index + 1 }}
              </span>
              <button
                type="button"
                class="tracking-btn tracking-code font-weight-bold text-primary"
                @click="detailParcelId = item.id"
              >
                {{ item.tracking_number }}
              </button>
            </div>
            <v-chip :color="statusColor[item.status]" size="x-small" label>
              {{ item.status }}
            </v-chip>
          </div>

          <div class="text-body-2 mb-1">
            <span class="text-medium-emphasis">From:</span>
            <span class="font-weight-medium ml-1">{{ item.sender_name }}</span>
            <span class="mx-1 text-medium-emphasis">→</span>
            <span class="font-weight-medium">{{ item.receiver_name }}</span>
            <span class="text-caption text-medium-emphasis ml-1">
              ({{ item.receiver_phone }})
            </span>
          </div>

          <div class="text-caption text-medium-emphasis mb-1">
            <v-icon icon="mdi-map-marker-outline" size="13" class="mr-1" />
            {{ item.destination }}
          </div>

          <div
            v-if="item.notes"
            class="text-caption text-medium-emphasis mb-2"
          >
            <v-icon icon="mdi-note-text-outline" size="13" class="mr-1" />
            {{ item.notes }}
          </div>

          <v-divider class="my-2" />

          <div class="d-flex flex-wrap align-center justify-space-between ga-2">
            <StatusActions
              :parcel="item"
              @changed="loadParcels"
              @failed="handleStatusFailed"
            />
            <div class="d-inline-flex align-center ga-1 ml-auto">
              <v-btn
                icon="mdi-eye-outline"
                size="small"
                variant="text"
                color="secondary"
                title="View details"
                @click="detailParcelId = item.id"
              />
              <v-btn
                icon="mdi-pencil-outline"
                size="small"
                variant="text"
                color="primary"
                :disabled="!canEdit(item)"
                title="Edit parcel"
                @click="editingParcel = item"
              />
              <v-btn
                icon="mdi-delete-outline"
                size="small"
                variant="text"
                color="error"
                :disabled="!canDelete(item)"
                title="Delete parcel"
                @click="deletingParcel = item"
              />
            </div>
          </div>
        </v-sheet>
      </div>

      <v-divider />
      <div
        class="d-flex flex-wrap align-center justify-space-between ga-3 px-4 py-3"
      >
        <div class="d-flex align-center ga-2">
          <span class="text-body-2 text-medium-emphasis">Per page:</span>
          <v-select
            v-model="pageSize"
            :items="[10, 20, 50, 100]"
            density="compact"
            variant="outlined"
            hide-details
            style="width: 84px"
            @update:model-value="onPageSizeChange"
          />
        </div>

        <div class="d-flex flex-wrap align-center ga-2 ml-auto">
          <span class="text-caption text-medium-emphasis">
            Page <strong>{{ page }}</strong> of <strong>{{ totalPages }}</strong>
            ({{ total }})
          </span>
          <v-pagination
            v-model="page"
            :length="totalPages"
            :total-visible="3"
            density="compact"
            rounded="lg"
            active-color="primary"
            @update:model-value="loadParcels"
          />
        </div>
      </div>
    </div>

    <ParcelDetailDialog
      :parcel-id="detailParcelId"
      @close="detailParcelId = null"
      @updated="loadParcels"
      @edit="
        (p) => {
          detailParcelId = null
          editingParcel = p
        }
      "
    />

    <EditParcelDialog
      :parcel="editingParcel"
      @close="editingParcel = null"
      @saved="loadParcels"
    />

    <v-dialog
      :model-value="deletingParcel !== null"
      max-width="420"
      :persistent="deleting"
      @update:model-value="(v) => !v && !deleting && (deletingParcel = null)"
    >
      <v-card v-if="deletingParcel">
        <v-card-title class="text-error">Confirm Delete</v-card-title>
        <v-card-text>
          Delete parcel <strong>{{ deletingParcel.tracking_number }}</strong>?
          This action cannot be undone.
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn
            variant="text"
            :disabled="deleting"
            @click="deletingParcel = null"
          >
            Cancel
          </v-btn>
          <v-btn
            color="error"
            variant="flat"
            :loading="deleting"
            :disabled="deleting"
            @click="confirmDelete"
          >
            Delete
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-scale-transition>
      <v-btn
        v-if="showCreateFab"
        icon="mdi-plus"
        color="primary"
        size="large"
        elevation="6"
        class="create-fab"
        title="Create Parcel"
        @click="emit('create')"
      />
    </v-scale-transition>
  </v-card>
</template>

<style scoped>
.lh-tight {
  line-height: 1.25;
}

.tracking-code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  letter-spacing: 0.02em;
}

.tracking-btn {
  background: none;
  border: 0;
  padding: 0;
  cursor: pointer;
  text-decoration: underline;
  text-decoration-color: transparent;
  transition: text-decoration-color 0.15s ease;
}

.tracking-btn:hover {
  text-decoration-color: currentColor;
}

.create-fab {
  position: fixed;
  right: 20px;
  bottom: calc(20px + env(safe-area-inset-bottom, 0px));
  z-index: 1000;
}

.parcel-data-table :deep(thead th) {
  background-color: rgb(var(--v-theme-grey-lighten-5), 1);
  background: #fafafa;
  font-size: 0.72rem !important;
  font-weight: 700 !important;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: rgba(var(--v-theme-on-surface), 0.72) !important;
  white-space: nowrap;
}
</style>
