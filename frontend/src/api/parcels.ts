import type {
  ApiErrorBody,
  Parcel,
  ParcelCreate,
  ParcelPage,
  ParcelStatus,
  ParcelUpdate,
} from '@/types/parcel'

export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details?: unknown

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

function isApiErrorBody(value: unknown): value is ApiErrorBody {
  if (typeof value !== 'object' || value === null || !('error' in value)) {
    return false
  }
  const err = (value as { error: unknown }).error
  return (
    typeof err === 'object' &&
    err !== null &&
    'code' in err &&
    typeof (err as { code: unknown }).code === 'string' &&
    'message' in err &&
    typeof (err as { message: unknown }).message === 'string'
  )
}

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/+$/, '')

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: {
        ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
        ...init?.headers,
      },
    })
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR', 'Network error, please try again')
  }

  let parsed: unknown = null
  const contentType = response.headers.get('content-type') ?? ''
  if (contentType.includes('application/json')) {
    try {
      parsed = await response.json()
    } catch {
      parsed = null
    }
  }

  if (!response.ok) {
    if (isApiErrorBody(parsed)) {
      throw new ApiError(
        response.status,
        parsed.error.code,
        parsed.error.message,
        parsed.error.details,
      )
    }
    throw new ApiError(
      response.status,
      `HTTP_${response.status}`,
      response.statusText || 'Request failed',
    )
  }

  return parsed as T
}

export interface ListParcelsParams {
  page: number
  pageSize: number
  status?: ParcelStatus | null
}

export function listParcels(params: ListParcelsParams): Promise<ParcelPage> {
  const query = new URLSearchParams({
    page: String(params.page),
    page_size: String(params.pageSize),
  })
  if (params.status) {
    query.set('status', params.status)
  }
  return request<ParcelPage>(`/parcels?${query.toString()}`)
}

export function getParcel(id: number): Promise<Parcel> {
  return request<Parcel>(`/parcels/${id}`)
}

export function createParcel(body: ParcelCreate): Promise<Parcel> {
  return request<Parcel>('/parcels', {
    method: 'POST',
    body: JSON.stringify(body),
  })
}

export function updateStatus(id: number, status: ParcelStatus): Promise<Parcel> {
  return request<Parcel>(`/parcels/${id}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status }),
  })
}

export function updateParcel(id: number, body: ParcelUpdate): Promise<Parcel> {
  return request<Parcel>(`/parcels/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(body),
  })
}

export function deleteParcel(id: number): Promise<void> {
  return request<void>(`/parcels/${id}`, {
    method: 'DELETE',
  })
}
