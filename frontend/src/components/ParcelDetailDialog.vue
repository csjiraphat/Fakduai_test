<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { ApiError, getParcel } from '@/api/parcels'
import { useNotify } from '@/composables/useNotify'
import { statusColor, type Parcel } from '@/types/parcel'

const props = defineProps<{
  parcelId: number | null
}>()

const emit = defineEmits<{
  close: []
  edit: [parcel: Parcel]
}>()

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

function formatDate(iso: string): string {
  const date = new Date(iso)
  return Number.isNaN(date.getTime()) ? iso : date.toLocaleString()
}

watch(
  () => props.parcelId,
  async (id) => {
    if (id === null) {
      parcel.value = null
      return
    }
    loading.value = true
    parcel.value = null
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
  },
)
</script>

<template>
  <v-dialog v-model="dialogOpen" max-width="620">
    <v-card rounded="lg" class="overflow-hidden">
      <v-progress-linear v-if="loading" indeterminate color="primary" />

      <template v-if="parcel">
        <div class="d-flex align-center justify-space-between px-6 pt-5 pb-4 ga-3">
          <div class="d-flex align-center ga-3">
            <v-avatar color="primary" variant="tonal" rounded="lg" size="42">
              <v-icon icon="mdi-package-variant-closed" />
            </v-avatar>
            <div>
              <div class="d-flex align-center ga-2">
                <span class="tracking-code text-h6 font-weight-bold text-primary">
                  {{ parcel.tracking_number }}
                </span>
                <v-chip :color="statusColor[parcel.status]" size="small" label>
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

        <v-card-text class="px-6 py-5">
          <v-row dense>
            <v-col cols="12" sm="4">
              <div class="detail-label">Sender</div>
              <div class="text-body-2 font-weight-medium">
                {{ parcel.sender_name }}
              </div>
            </v-col>
            <v-col cols="12" sm="4">
              <div class="detail-label">Receiver</div>
              <div class="text-body-2 font-weight-medium">
                {{ parcel.receiver_name }}
              </div>
            </v-col>
            <v-col cols="12" sm="4">
              <div class="detail-label">Receiver Phone</div>
              <div class="text-body-2 font-weight-medium">
                {{ parcel.receiver_phone }}
              </div>
            </v-col>
          </v-row>

          <v-divider class="my-4" />

          <div class="detail-label mb-1">Delivery Address</div>
          <div class="text-body-2 font-weight-medium mb-3">
            {{ parcel.destination }}
          </div>
          <v-row dense class="bg-grey-lighten-5 rounded-lg pa-3">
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
            <v-col cols="6" sm="6" class="mt-2">
              <div class="detail-label">Province</div>
              <div class="text-body-2">{{ parcel.province }}</div>
            </v-col>
            <v-col cols="6" sm="6" class="mt-2">
              <div class="detail-label">Postal Code</div>
              <div class="text-body-2 font-weight-medium">
                {{ parcel.postal_code }}
              </div>
            </v-col>
          </v-row>

          <v-divider class="my-4" />

          <v-row dense>
            <v-col cols="12" class="mb-2">
              <div class="detail-label">Notes</div>
              <div class="text-body-2">
                {{ parcel.notes || '—' }}
              </div>
            </v-col>
            <v-col cols="12" sm="6">
              <div class="detail-label">Created At</div>
              <div class="text-caption text-medium-emphasis">
                {{ formatDate(parcel.created_at) }}
              </div>
            </v-col>
            <v-col cols="12" sm="6">
              <div class="detail-label">Updated At</div>
              <div class="text-caption text-medium-emphasis">
                {{ formatDate(parcel.updated_at) }}
              </div>
            </v-col>
          </v-row>
        </v-card-text>

        <v-divider />

        <v-card-actions class="px-6 py-3">
          <v-btn
            v-if="canEdit"
            variant="tonal"
            color="primary"
            prepend-icon="mdi-pencil-outline"
            @click="emit('edit', parcel)"
          >
            Edit Parcel
          </v-btn>
          <v-spacer />
          <v-btn variant="text" @click="emit('close')">Close</v-btn>
        </v-card-actions>
      </template>

      <v-card-text v-else-if="loading" class="py-10 text-center text-medium-emphasis">
        Loading parcel details...
      </v-card-text>
    </v-card>
  </v-dialog>
</template>

<style scoped>
.tracking-code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  letter-spacing: 0.02em;
}

.detail-label {
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: rgba(var(--v-theme-on-surface), 0.6);
}
</style>
