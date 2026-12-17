<script setup lang="ts">
import { reactive, ref } from 'vue'
import type { VForm } from 'vuetify/components'
import { ApiError, createParcel } from '@/api/parcels'
import { useNotify } from '@/composables/useNotify'
import type { ParcelCreate, ValidationFieldError } from '@/types/parcel'

interface ParcelFieldConfig {
  key: keyof ParcelCreate
  id: string
  label: string
  placeholder: string
  icon: string
  maxLength: number
}

const FIELDS: ParcelFieldConfig[] = [
  {
    key: 'tracking_number',
    id: 'parcel-tracking-number',
    label: 'Tracking Number',
    placeholder: 'e.g. TH123456789',
    icon: 'mdi-barcode-scan',
    maxLength: 64,
  },
  {
    key: 'sender_name',
    id: 'parcel-sender-name',
    label: 'Sender Name',
    placeholder: 'e.g. Alice',
    icon: 'mdi-account-arrow-up-outline',
    maxLength: 120,
  },
  {
    key: 'receiver_name',
    id: 'parcel-receiver-name',
    label: 'Receiver Name',
    placeholder: 'e.g. Bob',
    icon: 'mdi-account-arrow-down-outline',
    maxLength: 120,
  },
  {
    key: 'destination',
    id: 'parcel-destination',
    label: 'Destination',
    placeholder: 'e.g. Bangkok',
    icon: 'mdi-map-marker-outline',
    maxLength: 200,
  },
]

const emit = defineEmits<{
  created: []
}>()

const notify = useNotify()
const formRef = ref<InstanceType<typeof VForm> | null>(null)
const submitting = ref(false)

const form = reactive<ParcelCreate>({
  tracking_number: '',
  sender_name: '',
  receiver_name: '',
  destination: '',
})

const fieldErrors = ref<Record<string, string[]>>({})

const requiredRule = (v: string): true | string =>
  Boolean(v?.trim()) || 'Required'

const maxLenRule =
  (max: number) =>
  (v: string): true | string =>
    (v?.trim().length ?? 0) <= max || `Max ${max} characters`

function clearFieldError(field: keyof ParcelCreate): void {
  if (fieldErrors.value[field]) {
    const next = { ...fieldErrors.value }
    delete next[field]
    fieldErrors.value = next
  }
}

function resetForm(): void {
  form.tracking_number = ''
  form.sender_name = ''
  form.receiver_name = ''
  form.destination = ''
  fieldErrors.value = {}
  formRef.value?.resetValidation()
}

function isValidationErrorList(
  details: unknown,
): details is ValidationFieldError[] {
  return (
    Array.isArray(details) &&
    details.every(
      (item) =>
        typeof item === 'object' &&
        item !== null &&
        'field' in item &&
        typeof (item as { field: unknown }).field === 'string' &&
        'message' in item &&
        typeof (item as { message: unknown }).message === 'string',
    )
  )
}

async function onSubmit(): Promise<void> {
  if (submitting.value) {
    return
  }
  fieldErrors.value = {}
  const result = await formRef.value?.validate()
  if (!result?.valid) {
    return
  }

  submitting.value = true
  try {
    const created = await createParcel({
      tracking_number: form.tracking_number.trim(),
      sender_name: form.sender_name.trim(),
      receiver_name: form.receiver_name.trim(),
      destination: form.destination.trim(),
    })
    notify.success(`Parcel created (${created.tracking_number})`)
    resetForm()
    emit('created')
  } catch (err: unknown) {
    if (err instanceof ApiError) {
      notify.error(err.message)
      if (err.status === 422 && isValidationErrorList(err.details)) {
        const mapped: Record<string, string[]> = {}
        for (const item of err.details) {
          if (!mapped[item.field]) {
            mapped[item.field] = []
          }
          mapped[item.field].push(item.message)
        }
        fieldErrors.value = mapped
      }
    } else {
      notify.error('Network error, please try again')
    }
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <v-card rounded="lg" elevation="1" border class="create-parcel-card">
    <div class="d-flex align-center justify-space-between px-6 pt-5 pb-4 ga-4">
      <div class="d-flex align-center ga-3">
        <v-avatar color="primary" variant="tonal" rounded="lg" size="42">
          <v-icon icon="mdi-package-variant-plus" />
        </v-avatar>
        <div>
          <div class="text-h6 font-weight-bold lh-tight">Create Parcel</div>
          <div class="text-body-2 text-medium-emphasis">
            Register a new shipment to start tracking its delivery status
          </div>
        </div>
      </div>

      <v-chip
        class="d-none d-sm-flex"
        size="small"
        color="primary"
        variant="tonal"
        prepend-icon="mdi-clock-outline"
      >
        Starts as PENDING
      </v-chip>
    </div>

    <v-divider />

    <v-card-text class="px-6 pt-5 pb-5">
      <v-form ref="formRef" @submit.prevent="onSubmit">
        <v-row>
          <v-col
            v-for="field in FIELDS"
            :key="field.key"
            cols="12"
            sm="6"
            md="3"
          >
            <label :for="field.id" class="field-label d-block mb-1">
              {{ field.label }}
            </label>
            <v-text-field
              :id="field.id"
              v-model="form[field.key]"
              :placeholder="field.placeholder"
              :prepend-inner-icon="field.icon"
              variant="outlined"
              density="comfortable"
              rounded="lg"
              bg-color="grey-lighten-5"
              color="primary"
              hide-details="auto"
              :rules="[requiredRule, maxLenRule(field.maxLength)]"
              :error-messages="fieldErrors[field.key]"
              @update:model-value="clearFieldError(field.key)"
            />
          </v-col>
        </v-row>

        <div
          class="d-flex flex-wrap align-center justify-space-between ga-3 mt-5 pt-4 border-t"
        >
          <span class="text-caption text-medium-emphasis d-flex align-center ga-1">
            <v-icon icon="mdi-information-outline" size="16" />
            All fields are required and trimmed on submit.
          </span>

          <div class="d-flex align-center ga-2 ml-auto">
            <v-btn
              type="button"
              variant="text"
              color="secondary"
              rounded="lg"
              :disabled="submitting"
              @click="resetForm"
            >
              Reset
            </v-btn>
            <v-btn
              type="submit"
              color="primary"
              variant="flat"
              rounded="lg"
              prepend-icon="mdi-plus"
              class="px-5"
              :loading="submitting"
              :disabled="submitting"
            >
              Create Parcel
            </v-btn>
          </div>
        </div>
      </v-form>
    </v-card-text>
  </v-card>
</template>

<style scoped>
.create-parcel-card {
  border-top: 3px solid rgb(var(--v-theme-primary)) !important;
}

.lh-tight {
  line-height: 1.25;
}

.field-label {
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: rgba(var(--v-theme-on-surface), 0.72);
}
</style>
