<script setup lang="ts">
import { ref } from 'vue'
import { ApiError, listParcels } from '@/api/parcels'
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
        <StatusActions
          :parcel="item"
          @changed="loadParcels"
          @failed="handleStatusFailed"
        />
      </template>

      <template #no-data>
        <div class="py-6 text-medium-emphasis">No parcels</div>
      </template>
    </v-data-table-server>
  </v-card>
</template>
