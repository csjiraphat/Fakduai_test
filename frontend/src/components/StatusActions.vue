<script setup lang="ts">
import { computed, ref } from 'vue'
import { ApiError, updateStatus } from '@/api/parcels'
import { useNotify } from '@/composables/useNotify'
import { statusColor, type Parcel, type ParcelStatus } from '@/types/parcel'

const props = defineProps<{
  parcel: Parcel
}>()

const emit = defineEmits<{
  changed: [parcel: Parcel]
  failed: [error: unknown]
}>()

const STATUS_ACTION_META: Record<
  ParcelStatus,
  { label: string; icon: string }
> = {
  PENDING: { label: 'Reset Pending', icon: 'mdi-clock-outline' },
  PACKED: { label: 'Pack', icon: 'mdi-package-variant-closed' },
  SHIPPED: { label: 'Ship', icon: 'mdi-truck-delivery-outline' },
  DELIVERED: { label: 'Deliver', icon: 'mdi-check-circle-outline' },
  CANCELLED: { label: 'Cancel', icon: 'mdi-close-circle-outline' },
}

const notify = useNotify()
const pendingStatus = ref<ParcelStatus | null>(null)
const confirmTarget = ref<ParcelStatus | null>(null)

const dialogOpen = computed({
  get: () => confirmTarget.value !== null,
  set: (value: boolean) => {
    if (!value && pendingStatus.value === null) {
      confirmTarget.value = null
    }
  },
})

const isCancelling = computed(() => confirmTarget.value === 'CANCELLED')

function openConfirm(targetStatus: ParcelStatus): void {
  if (pendingStatus.value !== null) {
    return
  }
  confirmTarget.value = targetStatus
}

function closeConfirm(): void {
  if (pendingStatus.value !== null) {
    return
  }
  confirmTarget.value = null
}

async function confirmTransition(): Promise<void> {
  if (confirmTarget.value === null || pendingStatus.value !== null) {
    return
  }
  const targetStatus = confirmTarget.value
  pendingStatus.value = targetStatus
  try {
    const updated = await updateStatus(props.parcel.id, targetStatus)
    notify.success(`Status updated to ${updated.status}`)
    confirmTarget.value = null
    emit('changed', updated)
  } catch (err: unknown) {
    const message =
      err instanceof ApiError ? err.message : 'Network error, please try again'
    notify.error(message)
    confirmTarget.value = null
    emit('failed', err)
  } finally {
    pendingStatus.value = null
  }
}
</script>

<template>
  <div v-if="parcel.allowed_transitions.length > 0" class="d-flex flex-wrap ga-2 py-1">
    <v-btn
      v-for="nextStatus in parcel.allowed_transitions"
      :key="nextStatus"
      size="small"
      rounded="lg"
      :prepend-icon="STATUS_ACTION_META[nextStatus].icon"
      :color="nextStatus === 'CANCELLED' ? 'error' : statusColor[nextStatus]"
      :variant="nextStatus === 'CANCELLED' ? 'outlined' : 'flat'"
      :loading="pendingStatus === nextStatus"
      :disabled="pendingStatus !== null"
      @click="openConfirm(nextStatus)"
    >
      {{ STATUS_ACTION_META[nextStatus].label }}
    </v-btn>

    <v-dialog
      v-model="dialogOpen"
      max-width="440"
      :persistent="pendingStatus !== null"
    >
      <v-card v-if="confirmTarget !== null">
        <v-card-title :class="isCancelling ? 'text-error' : undefined">
          {{ isCancelling ? 'Confirm Cancellation' : 'Confirm Status Change' }}
        </v-card-title>
        <v-card-text>
          <p class="mb-2">
            Parcel <strong>{{ parcel.tracking_number }}</strong>:
            change status from
            <v-chip :color="statusColor[parcel.status]" size="x-small" label class="mx-1">
              {{ parcel.status }}
            </v-chip>
            to
            <v-chip :color="statusColor[confirmTarget]" size="x-small" label class="mx-1">
              {{ confirmTarget }}
            </v-chip>
            ?
          </p>
          <p v-if="isCancelling" class="text-body-2 text-error mb-0">
            Cancelling a parcel is final and cannot be undone.
          </p>
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn
            variant="text"
            :disabled="pendingStatus !== null"
            @click="closeConfirm"
          >
            Cancel
          </v-btn>
          <v-btn
            :color="isCancelling ? 'error' : statusColor[confirmTarget]"
            variant="flat"
            :loading="pendingStatus !== null"
            :disabled="pendingStatus !== null"
            @click="confirmTransition"
          >
            Confirm
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </div>

  <span
    v-else-if="parcel.status === 'DELIVERED'"
    class="text-caption text-success font-weight-medium d-inline-flex align-center ga-1"
  >
    <v-icon icon="mdi-check-all" size="16" />
    Completed
  </span>

  <span
    v-else
    class="text-caption text-medium-emphasis d-inline-flex align-center ga-1"
  >
    <v-icon icon="mdi-lock-outline" size="15" />
    Closed
  </span>
</template>
