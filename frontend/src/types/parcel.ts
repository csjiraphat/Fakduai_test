export type ParcelStatus =
  | 'PENDING'
  | 'PACKED'
  | 'SHIPPED'
  | 'DELIVERED'
  | 'CANCELLED'

export const PARCEL_STATUSES: readonly ParcelStatus[] = [
  'PENDING',
  'PACKED',
  'SHIPPED',
  'DELIVERED',
  'CANCELLED',
]

export interface Parcel {
  id: number
  tracking_number: string
  sender_name: string
  receiver_name: string
  receiver_phone: string
  address_line: string
  subdistrict: string
  district: string
  province: string
  postal_code: string
  destination: string
  notes: string | null
  status: ParcelStatus
  allowed_transitions: ParcelStatus[]
  created_at: string
  updated_at: string
}

export interface ParcelPage {
  items: Parcel[]
  total: number
  page: number
  page_size: number
}

export interface ParcelCreate {
  tracking_number: string
  sender_name: string
  receiver_name: string
  receiver_phone: string
  address_line: string
  subdistrict: string
  district: string
  province: string
  postal_code: string
  notes?: string | null
}

export type ParcelUpdate = ParcelCreate

export interface ValidationFieldError {
  field: string
  message: string
}

export interface ApiErrorBody {
  error: {
    code: string
    message: string
    details?: unknown
  }
}

export const statusColor: Record<ParcelStatus, string> = {
  PENDING: 'blue-grey',
  PACKED: 'info',
  SHIPPED: 'primary',
  DELIVERED: 'success',
  CANCELLED: 'error',
}
