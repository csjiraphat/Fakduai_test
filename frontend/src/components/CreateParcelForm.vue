<script setup lang="ts">
import { reactive, ref } from 'vue'
import type { VForm } from 'vuetify/components'
import { ApiError, createParcel } from '@/api/parcels'
import { useNotify } from '@/composables/useNotify'
import type { ParcelCreate, ValidationFieldError } from '@/types/parcel'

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
    await createParcel({
      tracking_number: form.tracking_number.trim(),
      sender_name: form.sender_name.trim(),
      receiver_name: form.receiver_name.trim(),
      destination: form.destination.trim(),
    })
    notify.success('Parcel created')
    form.tracking_number = ''
    form.sender_name = ''
    form.receiver_name = ''
    form.destination = ''
    formRef.value?.resetValidation()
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
  <v-card>
    <v-card-title>Create Parcel</v-card-title>
    <v-card-text>
      <v-form ref="formRef" @submit.prevent="onSubmit">
        <v-row dense>
          <v-col cols="12" sm="6" md="3">
            <v-text-field
              v-model="form.tracking_number"
              label="Tracking Number"
              variant="outlined"
              density="compact"
              :rules="[requiredRule, maxLenRule(64)]"
              :error-messages="fieldErrors.tracking_number"
              @update:model-value="clearFieldError('tracking_number')"
            />
          </v-col>
          <v-col cols="12" sm="6" md="3">
            <v-text-field
              v-model="form.sender_name"
              label="Sender Name"
              variant="outlined"
              density="compact"
              :rules="[requiredRule, maxLenRule(120)]"
              :error-messages="fieldErrors.sender_name"
              @update:model-value="clearFieldError('sender_name')"
            />
          </v-col>
          <v-col cols="12" sm="6" md="3">
            <v-text-field
              v-model="form.receiver_name"
              label="Receiver Name"
              variant="outlined"
              density="compact"
              :rules="[requiredRule, maxLenRule(120)]"
              :error-messages="fieldErrors.receiver_name"
              @update:model-value="clearFieldError('receiver_name')"
            />
          </v-col>
          <v-col cols="12" sm="6" md="3">
            <v-text-field
              v-model="form.destination"
              label="Destination"
              variant="outlined"
              density="compact"
              :rules="[requiredRule, maxLenRule(200)]"
              :error-messages="fieldErrors.destination"
              @update:model-value="clearFieldError('destination')"
            />
          </v-col>
        </v-row>
        <div class="d-flex justify-end mt-2">
          <v-btn
            type="submit"
            color="primary"
            :loading="submitting"
            :disabled="submitting"
          >
            Create Parcel
          </v-btn>
        </div>
      </v-form>
    </v-card-text>
  </v-card>
</template>
