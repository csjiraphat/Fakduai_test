<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { ApiError, getParcel } from '@/api/parcels'
import StatusActions from '@/components/StatusActions.vue'
import { useNotify } from '@/composables/useNotify'
import { statusColor, type Parcel, type ParcelStatus } from '@/types/parcel'

const props = defineProps<{
  parcelId: number | null
}>()

const emit = defineEmits<{
  close: []
  edit: [parcel: Parcel]
  updated: []
}>()

const FLOW_STEPS: readonly ParcelStatus[] = [
  'PENDING',
  'PACKED',
  'SHIPPED',
  'DELIVERED',
]

const notify = useNotify()
const loading = ref(false)
const parcel = ref<Parcel | null>(null)

const dialogOpen = computed({
  get: () => props.parcelId !== null,
  set: (value: boolean) => {
    if (!value) {
      emit('close')
    }
  },
})

const canEdit = computed(
  () =>
    parcel.value?.status === 'PENDING' || parcel.value?.status === 'PACKED',
)

const currentStepIndex = computed(() => {
  if (!parcel.value) {
    return -1
  }
  return FLOW_STEPS.indexOf(parcel.value.status)
})

function formatDate(iso: string): string {
  const date = new Date(iso)
  return Number.isNaN(date.getTime()) ? iso : date.toLocaleString()
}

async function reloadDetail(id: number): Promise<void> {
  loading.value = true
  try {
    parcel.value = await getParcel(id)
  } catch (err: unknown) {
    const message =
      err instanceof ApiError ? err.message : 'Network error, please try again'
    notify.error(message)
    emit('close')
  } finally {
    loading.value = false
  }
}

function handleStatusChanged(updated: Parcel): void {
  parcel.value = updated
  emit('updated')
}

function handleStatusFailed(err: unknown): void {
  if (err instanceof ApiError && err.status === 409 && props.parcelId !== null) {
    void reloadDetail(props.parcelId)
    emit('updated')
  }
}

watch(
  () => props.parcelId,
  async (id) => {
    if (id === null) {
      parcel.value = null
      return
    }
    parcel.value = null
    await reloadDetail(id)
  },
)
</script>

<template>
  <v-dialog v-model="dialogOpen" max-width="640" scrollable>
    <v-card rounded="lg" class="parcel-detail-card overflow-hidden">
      <v-progress-linear v-if="loading" indeterminate color="primary" />

      <template v-if="parcel">
        <div
          class="d-flex align-center justify-space-between px-5 pt-4 pb-3 ga-3 bg-grey-lighten-5"
        >
          <div class="d-flex align-center ga-3">
            <v-avatar color="primary" variant="flat" rounded="lg" size="40">
              <v-icon icon="mdi-package-variant-closed" size="20" />
            </v-avatar>
            <div>
              <div class="d-flex align-center flex-wrap ga-2">
                <span class="tracking-code text-subtitle-1 font-weight-bold text-primary">
                  {{ parcel.tracking_number }}
                </span>
                <v-chip
                  :color="statusColor[parcel.status]"
                  size="x-small"
                  variant="flat"
                  label
                >
                  {{ parcel.status }}
                </v-chip>
              </div>
              <div class="text-caption text-medium-emphasis">
                Parcel ID #{{ parcel.id }}
              </div>
            </div>
          </div>

          <v-btn
            icon="mdi-close"
            variant="text"
            size="small"
            @click="emit('close')"
          />
        </div>

        <v-divider />

        <div class="px-5 py-2 bg-grey-lighten-5 border-b">
          <div
            v-if="parcel.status === 'CANCELLED'"
            class="d-flex align-center ga-2 text-error text-body-2 font-weight-medium"
          >
            <v-icon icon="mdi-close-circle-outline" size="18" />
            <span>This parcel has been cancelled and closed.</span>
          </div>
          <div v-else class="d-flex align-center justify-space-between flex-nowrap ga-1">
            <template v-for="(step, idx) in FLOW_STEPS" :key="step">
              <div class="d-flex align-center ga-1 flex-shrink-0">
                <v-icon
                  :icon="
                    idx <= currentStepIndex
                      ? 'mdi-check-circle'
                      : 'mdi-circle-outline'
                  "
                  :color="idx <= currentStepIndex ? statusColor[parcel.status] : 'grey'"
                  size="16"
                />
                <span
                  class="stepper-label font-weight-bold"
                  :class="
                    idx <= currentStepIndex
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
                :color="idx < currentStepIndex ? statusColor[parcel.status] : undefined"
              />
            </template>
          </div>
        </div>

        <v-card-text class="px-5 py-4">
          <v-row dense>
            <v-col cols="12" sm="6">
              <v-sheet border rounded="lg" class="pa-3 bg-grey-lighten-5 h-100">
                <div class="detail-label d-flex align-center ga-1 mb-1">
                  <v-icon icon="mdi-account-arrow-up-outline" size="14" />
                  Sender
                </div>
                <div class="text-body-2 font-weight-bold">
                  {{ parcel.sender_name }}
                </div>
              </v-sheet>
            </v-col>

            <v-col cols="12" sm="6">
              <v-sheet border rounded="lg" class="pa-3 bg-grey-lighten-5 h-100">
                <div class="detail-label d-flex align-center ga-1 mb-1">
                  <v-icon icon="mdi-account-arrow-down-outline" size="14" />
                  Receiver
                </div>
                <div class="text-body-2 font-weight-bold">
                  {{ parcel.receiver_name }}
                </div>
                <div
                  class="text-caption text-medium-emphasis d-flex align-center ga-1 mt-1"
                >
                  <v-icon icon="mdi-phone-outline" size="13" />
                  {{ parcel.receiver_phone }}
                </div>
              </v-sheet>
            </v-col>
          </v-row>

          <v-sheet border rounded="lg" class="pa-3 mt-3">
            <div class="detail-label d-flex align-center ga-1 mb-1">
              <v-icon icon="mdi-map-marker-outline" size="14" color="primary" />
              Delivery Address
            </div>
            <div class="text-body-2 font-weight-medium mb-2">
              {{ parcel.destination }}
            </div>

            <v-divider class="mb-2" />

            <v-row dense>
              <v-col cols="12" sm="6">
                <div class="detail-label">House No. / Street</div>
                <div class="text-body-2">{{ parcel.address_line }}</div>
              </v-col>
              <v-col cols="6" sm="3">
                <div class="detail-label">Subdistrict</div>
                <div class="text-body-2">{{ parcel.subdistrict }}</div>
              </v-col>
              <v-col cols="6" sm="3">
                <div class="detail-label">District</div>
                <div class="text-body-2">{{ parcel.district }}</div>
              </v-col>
              <v-col cols="6" sm="6" class="mt-1">
                <div class="detail-label">Province</div>
                <div class="text-body-2">{{ parcel.province }}</div>
              </v-col>
              <v-col cols="6" sm="6" class="mt-1">
                <div class="detail-label">Postal Code</div>
                <div class="text-body-2 font-weight-bold text-primary">
                  {{ parcel.postal_code }}
                </div>
              </v-col>
            </v-row>
          </v-sheet>

          <v-sheet
            v-if="parcel.notes"
            border
            rounded="lg"
            color="amber-lighten-5"
            class="pa-3 mt-3"
          >
            <div class="detail-label d-flex align-center ga-1 mb-1">
              <v-icon icon="mdi-note-text-outline" size="14" />
              Notes
            </div>
            <div class="text-body-2 font-weight-medium">{{ parcel.notes }}</div>
          </v-sheet>

          <v-row dense class="mt-3">
            <v-col cols="12" sm="6">
              <div
                class="text-caption text-medium-emphasis d-flex align-center ga-1"
              >
                <v-icon icon="mdi-clock-plus-outline" size="14" />
                <span>Created: {{ formatDate(parcel.created_at) }}</span>
              </div>
            </v-col>
            <v-col cols="12" sm="6">
              <div
                class="text-caption text-medium-emphasis d-flex align-center ga-1"
              >
                <v-icon icon="mdi-clock-edit-outline" size="14" />
                <span>Updated: {{ formatDate(parcel.updated_at) }}</span>
              </div>
            </v-col>
          </v-row>
        </v-card-text>

        <v-divider />

        <v-card-actions class="px-5 py-3 bg-grey-lighten-5 flex-wrap ga-2">
          <StatusActions
            v-if="parcel.allowed_transitions.length > 0"
            :parcel="parcel"
            @changed="handleStatusChanged"
            @failed="handleStatusFailed"
          />
          <v-btn
            v-if="canEdit"
            size="small"
            variant="tonal"
            color="primary"
            rounded="lg"
            prepend-icon="mdi-pencil-outline"
            @click="emit('edit', parcel)"
          >
            Edit Parcel
          </v-btn>
          <v-spacer />
          <v-btn size="small" variant="outlined" rounded="lg" @click="emit('close')">
            Close
          </v-btn>
        </v-card-actions>
      </template>

      <v-card-text v-else-if="loading" class="py-10 text-center text-medium-emphasis">
        Loading parcel details...
      </v-card-text>
    </v-card>
  </v-dialog>
</template>

<style scoped>
.parcel-detail-card {
  border-top: 4px solid rgb(var(--v-theme-primary));
}

.tracking-code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  letter-spacing: 0.02em;
}

.detail-label {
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
