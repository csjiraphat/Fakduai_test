<script setup lang="ts">
import { ref } from 'vue'
import { ApiError, deleteParcel, listParcels } from '@/api/parcels'
import EditParcelDialog from '@/components/EditParcelDialog.vue'
import StatusActions from '@/components/StatusActions.vue'
import { useNotify } from '@/composables/useNotify'
import {
  PARCEL_STATUSES,
  statusColor,
  type Parcel,
  type ParcelStatus,
} from '@/types/parcel'

const notify = useNotify()

const items = ref<Parcel[]>([])
const total = ref(0)
const loading = ref(false)
const page = ref(1)
const pageSize = ref(10)
const statusFilter = ref<ParcelStatus | null>(null)
const editingParcel = ref<Parcel | null>(null)
const deletingParcel = ref<Parcel | null>(null)
const deleting = ref(false)

const statusOptions: Array<{ title: string; value: ParcelStatus | null }> = [
  { title: 'All', value: null },
  ...PARCEL_STATUSES.map((s) => ({ title: s, value: s })),
]

const headers = [
  { title: 'Tracking #', key: 'tracking_number', sortable: false },
  { title: 'Sender', key: 'sender_name', sortable: false },
  { title: 'Receiver', key: 'receiver_name', sortable: false },
  { title: 'Destination', key: 'destination', sortable: false },
  { title: 'Status', key: 'status', sortable: false },
  { title: 'Updated', key: 'updated_at', sortable: false },
  { title: 'Actions', key: 'actions', sortable: false },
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
</script>

<template>
  <v-card>
    <v-card-title class="d-flex flex-wrap align-center justify-space-between ga-3">
      <span>Parcels</span>
      <v-select
        v-model="statusFilter"
        :items="statusOptions"
        label="Filter by status"
        density="compact"
        variant="outlined"
        hide-details
        style="max-width: 220px"
        @update:model-value="onStatusFilterChange"
      />
    </v-card-title>

    <v-data-table-server
      v-model:page="page"
      v-model:items-per-page="pageSize"
      :headers="headers"
      :items="items"
      :items-length="total"
      :loading="loading"
      :items-per-page-options="[10, 20, 50, 100]"
      @update:options="loadParcels"
    >
      <template #item.receiver_name="{ item }">
        <div>{{ item.receiver_name }}</div>
        <div class="text-caption text-medium-emphasis">
          {{ item.receiver_phone }}
        </div>
      </template>

      <template #item.destination="{ item }">
        <div>{{ item.destination }}</div>
        <div v-if="item.notes" class="text-caption text-medium-emphasis">
          Note: {{ item.notes }}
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

      <template #item.actions="{ item }">
        <div class="d-flex align-center flex-wrap ga-1">
          <StatusActions
            :parcel="item"
            @changed="loadParcels"
            @failed="handleStatusFailed"
          />
          <v-btn
            v-if="canEdit(item)"
            icon="mdi-pencil-outline"
            size="x-small"
            variant="text"
            color="primary"
            title="Edit parcel"
            @click="editingParcel = item"
          />
          <v-btn
            v-if="canDelete(item)"
            icon="mdi-delete-outline"
            size="x-small"
            variant="text"
            color="error"
            title="Delete parcel"
            @click="deletingParcel = item"
          />
        </div>
      </template>

      <template #no-data>
        <div class="py-6 text-medium-emphasis">No parcels</div>
      </template>
    </v-data-table-server>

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
  </v-card>
</template>
