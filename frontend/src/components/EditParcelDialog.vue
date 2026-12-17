<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import type { VForm } from 'vuetify/components'
import { ApiError, updateParcel } from '@/api/parcels'
import { useNotify } from '@/composables/useNotify'
import {
  THAI_PROVINCES,
  findPostalCode,
  getDistricts,
  getSubdistricts,
} from '@/data/thaiAddress'
import type { Parcel, ParcelUpdate, ValidationFieldError } from '@/types/parcel'

const props = defineProps<{
  parcel: Parcel | null
}>()

const emit = defineEmits<{
  close: []
  saved: [parcel: Parcel]
}>()

const notify = useNotify()
const formRef = ref<InstanceType<typeof VForm> | null>(null)
const saving = ref(false)
const fieldErrors = ref<Record<string, string[]>>({})

const form = reactive({
  tracking_number: '',
  sender_name: '',
  receiver_name: '',
  receiver_phone: '',
  address_line: '',
  province: '',
  district: '',
  subdistrict: '',
  postal_code: '',
  notes: '',
})

const dialogOpen = computed({
  get: () => props.parcel !== null,
  set: (value: boolean) => {
    if (!value && !saving.value) {
      emit('close')
    }
  },
})

const districtOptions = computed(() =>
  form.province ? getDistricts(form.province) : [],
)
const subdistrictOptions = computed(() =>
  form.province && form.district
    ? getSubdistricts(form.province, form.district).map((s) => s.name)
    : [],
)

watch(
  () => props.parcel,
  (parcel) => {
    if (!parcel) {
      return
    }
    Object.assign(form, {
      tracking_number: parcel.tracking_number,
      sender_name: parcel.sender_name,
      receiver_name: parcel.receiver_name,
      receiver_phone: parcel.receiver_phone,
      address_line: parcel.address_line,
      province: parcel.province,
      district: parcel.district,
      subdistrict: parcel.subdistrict,
      postal_code: parcel.postal_code,
      notes: parcel.notes ?? '',
    })
    fieldErrors.value = {}
  },
)

const requiredRule = (v: string | null): true | string =>
  Boolean(v?.trim()) || 'Required'
const maxLenRule =
  (max: number) =>
  (v: string | null): true | string =>
    (v?.trim().length ?? 0) <= max || `Max ${max} characters`
const phoneRule = (v: string): true | string =>
  /^0[0-9]{8,9}$/.test(v?.trim() ?? '') || 'Must be 9-10 digits starting with 0'
const postalRule = (v: string): true | string =>
  /^[0-9]{5}$/.test(v?.trim() ?? '') || 'Must be 5 digits'

function clearFieldError(field: keyof ParcelUpdate): void {
  if (fieldErrors.value[field]) {
    const next = { ...fieldErrors.value }
    delete next[field]
    fieldErrors.value = next
  }
}

function onProvinceChange(value: string | null): void {
  form.province = value ?? ''
  form.district = ''
  form.subdistrict = ''
  form.postal_code = ''
  clearFieldError('province')
}

function onDistrictChange(value: string | null): void {
  form.district = value ?? ''
  form.subdistrict = ''
  form.postal_code = ''
  clearFieldError('district')
}

function onSubdistrictChange(value: string | null): void {
  form.subdistrict = value ?? ''
  clearFieldError('subdistrict')
  if (form.province && form.district && form.subdistrict) {
    const zip = findPostalCode(form.province, form.district, form.subdistrict)
    if (zip) {
      form.postal_code = zip
      clearFieldError('postal_code')
    }
  } else {
    form.postal_code = ''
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

async function onSave(): Promise<void> {
  if (!props.parcel || saving.value) {
    return
  }
  fieldErrors.value = {}
  const result = await formRef.value?.validate()
  if (!result?.valid) {
    return
  }

  saving.value = true
  try {
    const updated = await updateParcel(props.parcel.id, {
      tracking_number: form.tracking_number.trim(),
      sender_name: form.sender_name.trim(),
      receiver_name: form.receiver_name.trim(),
      receiver_phone: form.receiver_phone.trim(),
      address_line: form.address_line.trim(),
      province: form.province.trim(),
      district: form.district.trim(),
      subdistrict: form.subdistrict.trim(),
      postal_code: form.postal_code.trim(),
      notes: form.notes.trim() || null,
    })
    notify.success(`Parcel updated (${updated.tracking_number})`)
    emit('saved', updated)
    emit('close')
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
    saving.value = false
  }
}
</script>

<template>
  <v-dialog v-model="dialogOpen" max-width="760" :persistent="saving">
    <v-card v-if="parcel" rounded="lg">
      <v-card-title class="d-flex align-center ga-2 pt-5 px-6">
        <v-icon icon="mdi-pencil-outline" color="primary" />
        <span>Edit Parcel ({{ parcel.tracking_number }})</span>
      </v-card-title>
      <v-divider />
      <v-card-text class="px-6 pt-5 pb-2">
        <v-form ref="formRef" @submit.prevent="onSave">
          <v-row>
            <v-col cols="12" sm="6" md="3">
              <v-text-field
                v-model="form.tracking_number"
                label="Tracking Number"
                variant="outlined"
                density="compact"
                :rules="[requiredRule, maxLenRule(50)]"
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
                :rules="[requiredRule, maxLenRule(100)]"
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
                :rules="[requiredRule, maxLenRule(100)]"
                :error-messages="fieldErrors.receiver_name"
                @update:model-value="clearFieldError('receiver_name')"
              />
            </v-col>
            <v-col cols="12" sm="6" md="3">
              <v-text-field
                v-model="form.receiver_phone"
                label="Receiver Phone"
                variant="outlined"
                density="compact"
                :rules="[requiredRule, phoneRule]"
                :error-messages="fieldErrors.receiver_phone"
                @update:model-value="clearFieldError('receiver_phone')"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                v-model="form.address_line"
                label="House No. / Street / Soi"
                variant="outlined"
                density="compact"
                :rules="[requiredRule, maxLenRule(200)]"
                :error-messages="fieldErrors.address_line"
                @update:model-value="clearFieldError('address_line')"
              />
            </v-col>
            <v-col cols="12" sm="6" md="6">
              <v-autocomplete
                :model-value="form.province || null"
                :items="THAI_PROVINCES"
                label="Province (จังหวัด)"
                variant="outlined"
                density="compact"
                clearable
                :rules="[requiredRule]"
                :error-messages="fieldErrors.province"
                @update:model-value="onProvinceChange"
              />
            </v-col>
            <v-col cols="12" sm="4">
              <v-autocomplete
                :model-value="form.district || null"
                :items="districtOptions"
                :disabled="!form.province"
                label="District (อำเภอ/เขต)"
                variant="outlined"
                density="compact"
                clearable
                :rules="[requiredRule]"
                :error-messages="fieldErrors.district"
                @update:model-value="onDistrictChange"
              />
            </v-col>
            <v-col cols="12" sm="4">
              <v-autocomplete
                :model-value="form.subdistrict || null"
                :items="subdistrictOptions"
                :disabled="!form.district"
                label="Subdistrict (ตำบล/แขวง)"
                variant="outlined"
                density="compact"
                clearable
                :rules="[requiredRule]"
                :error-messages="fieldErrors.subdistrict"
                @update:model-value="onSubdistrictChange"
              />
            </v-col>
            <v-col cols="12" sm="4">
              <v-text-field
                v-model="form.postal_code"
                label="Postal Code"
                variant="outlined"
                density="compact"
                :rules="[requiredRule, postalRule]"
                :error-messages="fieldErrors.postal_code"
                @update:model-value="clearFieldError('postal_code')"
              />
            </v-col>
            <v-col cols="12">
              <v-text-field
                v-model="form.notes"
                label="Notes (Optional)"
                variant="outlined"
                density="compact"
                :rules="[maxLenRule(500)]"
                :error-messages="fieldErrors.notes"
                @update:model-value="clearFieldError('notes')"
              />
            </v-col>
          </v-row>
        </v-form>
      </v-card-text>
      <v-divider />
      <v-card-actions class="px-6 py-3">
        <v-spacer />
        <v-btn variant="text" :disabled="saving" @click="emit('close')">
          Cancel
        </v-btn>
        <v-btn
          color="primary"
          variant="flat"
          :loading="saving"
          :disabled="saving"
          @click="onSave"
        >
          Save Changes
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
