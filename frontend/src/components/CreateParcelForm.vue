<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import type { VForm } from 'vuetify/components'
import { ApiError, createParcel } from '@/api/parcels'
import { useNotify } from '@/composables/useNotify'
import {
  THAI_PROVINCES,
  findPostalCode,
  getDistricts,
  getSubdistricts,
} from '@/data/thaiAddress'
import type { ParcelCreate, ValidationFieldError } from '@/types/parcel'

const props = defineProps<{
  modelValue: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  created: []
}>()

const notify = useNotify()
const formRef = ref<InstanceType<typeof VForm> | null>(null)
const submitting = ref(false)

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

const fieldErrors = ref<Record<string, string[]>>({})

const districtOptions = computed(() =>
  form.province ? getDistricts(form.province) : [],
)
const subdistrictOptions = computed(() =>
  form.province && form.district
    ? getSubdistricts(form.province, form.district).map((s) => s.name)
    : [],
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

function clearFieldError(field: keyof ParcelCreate): void {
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
  clearFieldError('district')
  clearFieldError('subdistrict')
  clearFieldError('postal_code')
}

function onDistrictChange(value: string | null): void {
  form.district = value ?? ''
  form.subdistrict = ''
  form.postal_code = ''
  clearFieldError('district')
  clearFieldError('subdistrict')
  clearFieldError('postal_code')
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

function resetForm(): void {
  Object.assign(form, {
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
    const trimmedNotes = form.notes.trim()
    const created = await createParcel({
      tracking_number: form.tracking_number.trim(),
      sender_name: form.sender_name.trim(),
      receiver_name: form.receiver_name.trim(),
      receiver_phone: form.receiver_phone.trim(),
      address_line: form.address_line.trim(),
      province: form.province.trim(),
      district: form.district.trim(),
      subdistrict: form.subdistrict.trim(),
      postal_code: form.postal_code.trim(),
      notes: trimmedNotes || null,
    })
    notify.success(`Parcel created (${created.tracking_number})`)
    resetForm()
    emit('update:modelValue', false)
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
  <v-dialog
    :model-value="props.modelValue"
    max-width="860"
    scrollable
    :persistent="submitting"
    @update:model-value="
      (v) => !v && !submitting && emit('update:modelValue', false)
    "
  >
    <v-card rounded="lg" elevation="2" class="create-parcel-card overflow-hidden">
      <div class="d-flex align-center justify-space-between px-5 pt-4 pb-3 ga-3 bg-grey-lighten-5">
        <div class="d-flex align-center ga-3">
          <v-avatar color="primary" variant="tonal" rounded="lg" size="40">
            <v-icon icon="mdi-package-variant-plus" />
          </v-avatar>
          <div>
            <div class="text-subtitle-1 font-weight-bold lh-tight">Create Parcel</div>
            <div class="text-caption text-medium-emphasis">
              Register a new shipment with receiver contact &amp; Thai delivery address
            </div>
          </div>
        </div>

        <div class="d-flex align-center ga-2">
          <v-chip
            class="d-none d-sm-flex"
            size="small"
            color="primary"
            variant="tonal"
            prepend-icon="mdi-clock-outline"
          >
            Starts as PENDING
          </v-chip>
          <v-btn
            icon="mdi-close"
            variant="text"
            size="small"
            :disabled="submitting"
            @click="emit('update:modelValue', false)"
          />
        </div>
      </div>

      <v-divider />

      <v-card-text class="px-5 py-4">
      <v-form ref="formRef" @submit.prevent="onSubmit">
        <div class="section-title mb-3">Parcel &amp; Contact</div>
        <v-row>
          <v-col cols="12" sm="6" md="3">
            <label for="parcel-tracking-number" class="field-label d-block mb-1">
              Tracking Number
            </label>
            <v-text-field
              id="parcel-tracking-number"
              v-model="form.tracking_number"
              placeholder="e.g. TH123456789"
              prepend-inner-icon="mdi-barcode-scan"
              variant="outlined"
              density="comfortable"
              rounded="lg"
              bg-color="grey-lighten-5"
              color="primary"
              hide-details="auto"
              :rules="[requiredRule, maxLenRule(50)]"
              :error-messages="fieldErrors.tracking_number"
              @update:model-value="clearFieldError('tracking_number')"
            />
          </v-col>

          <v-col cols="12" sm="6" md="3">
            <label for="parcel-sender-name" class="field-label d-block mb-1">
              Sender Name
            </label>
            <v-text-field
              id="parcel-sender-name"
              v-model="form.sender_name"
              placeholder="e.g. สมชาย ใจดี"
              prepend-inner-icon="mdi-account-arrow-up-outline"
              variant="outlined"
              density="comfortable"
              rounded="lg"
              bg-color="grey-lighten-5"
              color="primary"
              hide-details="auto"
              :rules="[requiredRule, maxLenRule(100)]"
              :error-messages="fieldErrors.sender_name"
              @update:model-value="clearFieldError('sender_name')"
            />
          </v-col>

          <v-col cols="12" sm="6" md="3">
            <label for="parcel-receiver-name" class="field-label d-block mb-1">
              Receiver Name
            </label>
            <v-text-field
              id="parcel-receiver-name"
              v-model="form.receiver_name"
              placeholder="e.g. สมหญิง รักดี"
              prepend-inner-icon="mdi-account-arrow-down-outline"
              variant="outlined"
              density="comfortable"
              rounded="lg"
              bg-color="grey-lighten-5"
              color="primary"
              hide-details="auto"
              :rules="[requiredRule, maxLenRule(100)]"
              :error-messages="fieldErrors.receiver_name"
              @update:model-value="clearFieldError('receiver_name')"
            />
          </v-col>

          <v-col cols="12" sm="6" md="3">
            <label for="parcel-receiver-phone" class="field-label d-block mb-1">
              Receiver Phone
            </label>
            <v-text-field
              id="parcel-receiver-phone"
              v-model="form.receiver_phone"
              placeholder="e.g. 0812345678"
              prepend-inner-icon="mdi-phone-outline"
              variant="outlined"
              density="comfortable"
              rounded="lg"
              bg-color="grey-lighten-5"
              color="primary"
              hide-details="auto"
              :rules="[requiredRule, phoneRule]"
              :error-messages="fieldErrors.receiver_phone"
              @update:model-value="clearFieldError('receiver_phone')"
            />
          </v-col>
        </v-row>

        <div class="section-title mt-5 mb-3">Delivery Address</div>
        <v-row>
          <v-col cols="12" md="4">
            <label for="parcel-address-line" class="field-label d-block mb-1">
              House No. / Street / Soi
            </label>
            <v-text-field
              id="parcel-address-line"
              v-model="form.address_line"
              placeholder="e.g. 99/1 ซ.สุขุมวิท 10 ถ.สุขุมวิท"
              prepend-inner-icon="mdi-home-outline"
              variant="outlined"
              density="comfortable"
              rounded="lg"
              bg-color="grey-lighten-5"
              color="primary"
              hide-details="auto"
              :rules="[requiredRule, maxLenRule(200)]"
              :error-messages="fieldErrors.address_line"
              @update:model-value="clearFieldError('address_line')"
            />
          </v-col>

          <v-col cols="12" sm="6" md="2">
            <label for="parcel-province" class="field-label d-block mb-1">
              Province (จังหวัด)
            </label>
            <v-autocomplete
              id="parcel-province"
              :model-value="form.province || null"
              :items="THAI_PROVINCES"
              placeholder="เลือกจังหวัด"
              prepend-inner-icon="mdi-map-outline"
              variant="outlined"
              density="comfortable"
              rounded="lg"
              bg-color="grey-lighten-5"
              color="primary"
              hide-details="auto"
              clearable
              :rules="[requiredRule]"
              :error-messages="fieldErrors.province"
              @update:model-value="onProvinceChange"
            />
          </v-col>

          <v-col cols="12" sm="6" md="2">
            <label for="parcel-district" class="field-label d-block mb-1">
              District (อำเภอ/เขต)
            </label>
            <v-autocomplete
              id="parcel-district"
              :model-value="form.district || null"
              :items="districtOptions"
              :disabled="!form.province"
              placeholder="เลือกอำเภอ"
              prepend-inner-icon="mdi-city-variant-outline"
              variant="outlined"
              density="comfortable"
              rounded="lg"
              bg-color="grey-lighten-5"
              color="primary"
              hide-details="auto"
              clearable
              :rules="[requiredRule]"
              :error-messages="fieldErrors.district"
              @update:model-value="onDistrictChange"
            />
          </v-col>

          <v-col cols="12" sm="6" md="2">
            <label for="parcel-subdistrict" class="field-label d-block mb-1">
              Subdistrict (ตำบล/แขวง)
            </label>
            <v-autocomplete
              id="parcel-subdistrict"
              :model-value="form.subdistrict || null"
              :items="subdistrictOptions"
              :disabled="!form.district"
              placeholder="เลือกตำบล"
              prepend-inner-icon="mdi-map-marker-outline"
              variant="outlined"
              density="comfortable"
              rounded="lg"
              bg-color="grey-lighten-5"
              color="primary"
              hide-details="auto"
              clearable
              :rules="[requiredRule]"
              :error-messages="fieldErrors.subdistrict"
              @update:model-value="onSubdistrictChange"
            />
          </v-col>

          <v-col cols="12" sm="6" md="2">
            <label for="parcel-postal-code" class="field-label d-block mb-1">
              Postal Code
            </label>
            <v-text-field
              id="parcel-postal-code"
              v-model="form.postal_code"
              placeholder="Auto-filled"
              prepend-inner-icon="mdi-mailbox-outline"
              variant="outlined"
              density="comfortable"
              rounded="lg"
              bg-color="grey-lighten-5"
              color="primary"
              hide-details="auto"
              :rules="[requiredRule, postalRule]"
              :error-messages="fieldErrors.postal_code"
              @update:model-value="clearFieldError('postal_code')"
            />
          </v-col>
        </v-row>

        <v-row class="mt-2">
          <v-col cols="12">
            <label for="parcel-notes" class="field-label d-block mb-1">
              Notes (Optional)
            </label>
            <v-text-field
              id="parcel-notes"
              v-model="form.notes"
              placeholder="e.g. โทรก่อนส่ง / ฝากไว้ที่ป้อมยาม / ระวังแตก"
              prepend-inner-icon="mdi-note-text-outline"
              variant="outlined"
              density="comfortable"
              rounded="lg"
              bg-color="grey-lighten-5"
              color="primary"
              hide-details="auto"
              :rules="[maxLenRule(500)]"
              :error-messages="fieldErrors.notes"
              @update:model-value="clearFieldError('notes')"
            />
          </v-col>
        </v-row>

        <div
          class="d-flex flex-wrap align-center justify-space-between ga-3 mt-5 pt-4 border-t"
        >
          <span class="text-caption text-medium-emphasis d-flex align-center ga-1">
            <v-icon icon="mdi-information-outline" size="16" />
            Postal code fills automatically when selecting subdistrict.
          </span>

          <div class="d-flex flex-wrap align-center justify-end ga-2 ml-auto">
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
              type="button"
              variant="outlined"
              rounded="lg"
              :disabled="submitting"
              @click="emit('update:modelValue', false)"
            >
              Cancel
            </v-btn>
            <v-btn
              type="submit"
              color="primary"
              variant="flat"
              rounded="lg"
              prepend-icon="mdi-plus"
              class="px-3 px-sm-5"
              :loading="submitting"
              :disabled="submitting"
            >
              <span class="d-none d-sm-inline">Create Parcel</span>
              <span class="d-inline d-sm-none">Create</span>
            </v-btn>
          </div>
        </div>
      </v-form>
    </v-card-text>
  </v-card>
  </v-dialog>
</template>

<style scoped>
.create-parcel-card {
  border-top: 3px solid rgb(var(--v-theme-primary)) !important;
}

.lh-tight {
  line-height: 1.25;
}

.section-title {
  font-size: 0.8rem;
  font-weight: 700;
  color: rgb(var(--v-theme-primary));
  letter-spacing: 0.03em;
}

.field-label {
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: rgba(var(--v-theme-on-surface), 0.72);
}
</style>
