<script setup lang="ts">
import { ref } from 'vue'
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

const notify = useNotify()
const pendingStatus = ref<ParcelStatus | null>(null)

async function onTransition(targetStatus: ParcelStatus): Promise<void> {
  if (pendingStatus.value !== null) {
    return
  }
  pendingStatus.value = targetStatus
  try {
    const updated = await updateStatus(props.parcel.id, targetStatus)
    notify.success(`Status updated to ${updated.status}`)
    emit('changed', updated)
  } catch (err: unknown) {
    const message =
      err instanceof ApiError ? err.message : 'Network error, please try again'
    notify.error(message)
    emit('failed', err)
  } finally {
    pendingStatus.value = null
  }
}
</script>

<template>
  <div v-if="parcel.allowed_transitions.length > 0" class="d-flex flex-wrap ga-1 py-1">
    <v-btn
      v-for="nextStatus in parcel.allowed_transitions"
      :key="nextStatus"
      size="x-small"
      :color="nextStatus === 'CANCELLED' ? 'error' : statusColor[nextStatus]"
      :variant="nextStatus === 'CANCELLED' ? 'outlined' : 'tonal'"
      :loading="pendingStatus === nextStatus"
      :disabled="pendingStatus !== null"
      @click="onTransition(nextStatus)"
    >
      {{ nextStatus }}
    </v-btn>
  </div>
  <span v-else class="text-medium-emphasis">-</span>
</template>
