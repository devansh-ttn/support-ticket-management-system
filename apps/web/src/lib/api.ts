import type { TokenResponse } from '@/features/auth/types'

export type PageMeta = {
  page: number
  pageSize: number
  total: number
  totalPages: number
}

export type ApiSuccess<T> = { success: true; data: T; meta?: PageMeta }

type ErrorEnvelope = {
  success: false
  error: { code: string; message: string; details?: unknown; requestId?: string }
}

export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details: unknown
  /** Server request id (`X-Request-ID`), to quote when reporting a problem. */
  readonly requestId: string | null

  constructor(
    status: number,
    code: string,
    message: string,
    details?: unknown,
    requestId?: string | null,
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
    this.requestId = requestId ?? null
  }
}

function errorFrom(response: Response, payload: ErrorEnvelope | null): ApiError {
  const error = payload?.error
  return new ApiError(
    response.status,
    error?.code ?? 'UNKNOWN_ERROR',
    error?.message ?? `Request failed with status ${response.status}`,
    error?.details,
    error?.requestId ?? response.headers.get('X-Request-ID'),
  )
}

const BASE = '/api/v1'
export const CSRF_HEADER = { 'X-Requested-With': 'XMLHttpRequest' }

// The access token lives in memory only (never localStorage): a page reload restores the
// session through the httpOnly refresh cookie instead.
let accessToken: string | null = null
let sessionLostHandler: (() => void) | null = null

export function setAccessToken(token: string | null) {
  accessToken = token
}

/** Called once when a request fails with 401 and the session cannot be refreshed. */
export function setSessionLostHandler(handler: (() => void) | null) {
  sessionLostHandler = handler
}

async function send<T>(path: string, options: RequestOptions): Promise<T> {
  return (await sendEnvelope<T>(path, options)).data
}

async function sendEnvelope<T>(
  path: string,
  { method = 'GET', body, headers = {}, authenticated = true }: RequestOptions,
): Promise<ApiSuccess<T>> {
  const finalHeaders: Record<string, string> = { ...headers }
  if (body !== undefined) finalHeaders['Content-Type'] = 'application/json'
  if (authenticated && accessToken) finalHeaders.Authorization = `Bearer ${accessToken}`

  let response: Response
  try {
    response = await fetch(`${BASE}${path}`, {
      method,
      headers: finalHeaders,
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR', 'Could not reach the server')
  }

  const payload: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    throw errorFrom(response, payload as ErrorEnvelope | null)
  }
  // 204 No Content (DELETE) has no envelope to read.
  if (response.status === 204) return { success: true, data: undefined as T }
  return payload as ApiSuccess<T>
}

type RequestOptions = {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  headers?: Record<string, string>
  /** Attach the access token and, on 401, refresh and retry once. */
  authenticated?: boolean
}

let refreshInFlight: Promise<TokenResponse> | null = null

/**
 * Rotate the refresh cookie for a new access token. Concurrent callers share one request:
 * refresh tokens are single-use, so a second parallel call would look like token theft and
 * revoke the whole session.
 */
export function refreshSession(): Promise<TokenResponse> {
  refreshInFlight ??= send<TokenResponse>('/auth/refresh', {
    method: 'POST',
    headers: CSRF_HEADER,
    authenticated: false,
  })
    .then((tokens) => {
      accessToken = tokens.access_token
      return tokens
    })
    .finally(() => {
      refreshInFlight = null
    })
  return refreshInFlight
}

/** Like `apiRequest`, but keeps the envelope so callers can read `meta` (pagination). */
export async function apiRequestEnvelope<T>(
  path: string,
  options: RequestOptions = {},
): Promise<ApiSuccess<T>> {
  const authenticated = options.authenticated ?? true
  try {
    return await sendEnvelope<T>(path, options)
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401 || !authenticated) throw error
    try {
      await refreshSession()
    } catch {
      accessToken = null
      sessionLostHandler?.()
      throw error
    }
    return sendEnvelope<T>(path, options)
  }
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  return (await apiRequestEnvelope<T>(path, options)).data
}

export function apiGetEnvelope<T>(path: string): Promise<ApiSuccess<T>> {
  return apiRequestEnvelope<T>(path)
}

export function apiGet<T>(path: string): Promise<T> {
  return apiRequest<T>(path)
}

export function apiPost<T>(path: string, body?: unknown, options: RequestOptions = {}): Promise<T> {
  return apiRequest<T>(path, { ...options, method: 'POST', body })
}

export function apiPatch<T>(path: string, body: unknown): Promise<T> {
  return apiRequest<T>(path, { method: 'PATCH', body })
}

export function apiPut<T>(path: string, body: unknown): Promise<T> {
  return apiRequest<T>(path, { method: 'PUT', body })
}

export function apiDelete(path: string): Promise<void> {
  return apiRequest<void>(path, { method: 'DELETE' })
}

function filenameFrom(response: Response): string {
  const match = /filename="([^"]+)"/.exec(response.headers.get('Content-Disposition') ?? '')
  return match?.[1] ?? 'download.csv'
}

async function fetchBlob(path: string): Promise<Response> {
  let response: Response
  try {
    response = await fetch(`${BASE}${path}`, {
      headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {},
    })
  } catch {
    throw new ApiError(0, 'NETWORK_ERROR', 'Could not reach the server')
  }
  if (!response.ok) {
    throw errorFrom(response, (await response.json().catch(() => null)) as ErrorEnvelope | null)
  }
  return response
}

/** Authenticated file download: a plain link can't carry the in-memory access token. */
export async function apiDownload(path: string): Promise<{ blob: Blob; filename: string }> {
  let response: Response
  try {
    response = await fetchBlob(path)
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) throw error
    try {
      await refreshSession()
    } catch {
      accessToken = null
      sessionLostHandler?.()
      throw error
    }
    response = await fetchBlob(path)
  }
  return { blob: await response.blob(), filename: filenameFrom(response) }
}
