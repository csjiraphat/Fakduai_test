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

const FLOW_STEPS: readonly ParcelStatus[] = [
  'PENDING',
  'PACKED',
  'SHIPPED',
  'DELIVERED',
]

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
const currentStepIndex = computed(() => FLOW_STEPS.indexOf(props.parcel.status))
const targetStepIndex = computed(() =>
  confirmTarget.value ? FLOW_STEPS.indexOf(confirmTarget.value) : -1,
)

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
      max-width="540"
      :persistent="pendingStatus !== null"
    >
      <v-card
        v-if="confirmTarget !== null"
        rounded="lg"
        class="status-update-card overflow-hidden"
        :style="{
          borderTop: `4px solid rgb(var(--v-theme-${
            isCancelling ? 'error' : statusColor[confirmTarget]
          }))`,
        }"
      >
        <div
          class="d-flex align-center justify-space-between px-6 pt-5 pb-4 ga-3 bg-grey-lighten-5"
        >
          <div class="d-flex align-center ga-3">
            <v-avatar
              :color="isCancelling ? 'error' : statusColor[confirmTarget]"
              variant="flat"
              rounded="lg"
              size="42"
            >
              <v-icon :icon="STATUS_ACTION_META[confirmTarget].icon" />
            </v-avatar>
            <div>
              <div class="text-h6 font-weight-bold lh-tight">
                {{
                  isCancelling
                    ? 'Cancel Parcel'
                    : `Update Status to ${confirmTarget}`
                }}
              </div>
              <div class="text-caption text-medium-emphasis">
                <span class="tracking-code font-weight-bold text-primary">
                  {{ parcel.tracking_number }}
                </span>
                · {{ parcel.receiver_name }}
              </div>
            </div>
          </div>

          <v-btn
            icon="mdi-close"
            variant="text"
            size="small"
            :disabled="pendingStatus !== null"
            @click="closeConfirm"
          />
        </div>

        <v-divider />

        <div class="px-6 py-3 bg-grey-lighten-5 border-b">
          <div
            v-if="isCancelling"
            class="d-flex align-center ga-2 text-error text-body-2 font-weight-medium"
          >
            <v-icon icon="mdi-alert-circle-outline" size="18" />
            <span>Cancelling a parcel is final and cannot be undone.</span>
          </div>
          <div v-else class="d-flex align-center justify-space-between flex-nowrap ga-1">
            <template v-for="(step, idx) in FLOW_STEPS" :key="step">
              <div class="d-flex align-center ga-1 flex-shrink-0">
                <v-icon
                  :icon="
                    idx === targetStepIndex
                      ? 'mdi-arrow-right-circle'
                      : idx <= currentStepIndex
                        ? 'mdi-check-circle'
                        : 'mdi-circle-outline'
                  "
                  :color="
                    idx === targetStepIndex
                      ? statusColor[confirmTarget]
                      : idx <= currentStepIndex
                        ? statusColor[parcel.status]
                        : 'grey'
                  "
                  size="16"
                />
                <span
                  class="stepper-label font-weight-bold"
                  :class="
                    idx <= targetStepIndex
                      ? 'text-high-emphasis'
                      : 'text-medium-emphasis'
                  "
                >
                  {{ step }}
                </span>
              </div>
              <v-divider
                v-if="idx < FLOW_STEPS.length - 1"
                class="flex-grow-1 mx-1 stepper-line"
                :color="idx < targetStepIndex ? statusColor[confirmTarget] : undefined"
              />
            </template>
          </div>
        </div>

        <v-card-text class="px-6 py-5">
          <div class="d-flex flex-column flex-sm-row align-stretch align-sm-center justify-space-between ga-3">
            <v-sheet border rounded="lg" class="pa-3 bg-grey-lighten-5 flex-grow-1">
              <div class="step-label mb-1">Current Status</div>
              <v-chip :color="statusColor[parcel.status]" size="small" label>
                {{ parcel.status }}
              </v-chip>
            </v-sheet>

            <v-icon
              icon="mdi-arrow-right"
              color="medium-emphasis"
              class="d-none d-sm-flex"
            />
            <v-icon
              icon="mdi-arrow-down"
              color="medium-emphasis"
              class="d-flex d-sm-none align-self-center"
            />

            <v-sheet border rounded="lg" class="pa-3 bg-grey-lighten-5 flex-grow-1">
              <div class="step-label mb-1">New Status</div>
              <v-chip
                :color="isCancelling ? 'error' : statusColor[confirmTarget]"
                size="small"
                variant="flat"
                label
              >
                {{ confirmTarget }}
              </v-chip>
            </v-sheet>
          </div>
        </v-card-text>

        <v-divider />

        <v-card-actions class="px-6 py-3 bg-grey-lighten-5">
          <v-spacer />
          <v-btn
            variant="text"
            rounded="lg"
            :disabled="pendingStatus !== null"
            @click="closeConfirm"
          >
            Back
          </v-btn>
          <v-btn
            :color="isCancelling ? 'error' : statusColor[confirmTarget]"
            variant="flat"
            rounded="lg"
            :prepend-icon="STATUS_ACTION_META[confirmTarget].icon"
            :loading="pendingStatus !== null"
            :disabled="pendingStatus !== null"
            @click="confirmTransition"
          >
            Confirm {{ STATUS_ACTION_META[confirmTarget].label }}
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

<style scoped>
.lh-tight {
  line-height: 1.25;
}

.tracking-code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  letter-spacing: 0.02em;
}

.step-label {
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: rgba(var(--v-theme-on-surface), 0.62);
}

.stepper-label {
  font-size: 0.65rem;
  letter-spacing: 0.01em;
  white-space: nowrap;
}

.stepper-line {
  min-width: 8px;
}

@media (min-width: 600px) {
  .stepper-label {
    font-size: 0.75rem;
  }
}
</style>
