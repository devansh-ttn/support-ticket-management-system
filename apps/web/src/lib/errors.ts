import { toast } from 'sonner'

import { ApiError } from '@/lib/api'

type FieldDetail = { field?: unknown; message?: unknown }

/**
 * Copy server-side validation details (`[{field, message, type}]`) onto form fields.
 * Returns false when nothing matched, so the caller can show a form-level message instead.
 */
export function applyFieldErrors<F extends string>(
  error: unknown,
  fields: readonly F[],
  setFieldError: (field: F, message: string) => void,
): boolean {
  if (!(error instanceof ApiError) || error.status !== 422 || !Array.isArray(error.details)) {
    return false
  }
  let mapped = false
  for (const item of error.details as FieldDetail[]) {
    const field = fields.find((name) => name === item.field)
    if (field) {
      setFieldError(field, typeof item.message === 'string' ? item.message : 'Invalid value')
      mapped = true
    }
  }
  return mapped
}

/** True for failures the user can't fix by editing input: network loss and server errors. */
export function isServerFailure(error: ApiError): boolean {
  return error.status === 0 || error.status >= 500
}

/**
 * Global fallback for failures no screen handles itself: network and 5xx always, 403 when asked
 * (page loads). The request id lets support find the server-side log line.
 */
export function notifyApiError(error: unknown, { forbidden = false } = {}): void {
  if (!(error instanceof ApiError)) return
  if (isServerFailure(error)) {
    const offline = error.status === 0
    toast.error(offline ? 'Could not reach the server' : 'Something went wrong on our side', {
      description: error.requestId ? `Reference: ${error.requestId}` : undefined,
      id: offline ? 'network-error' : (error.requestId ?? undefined),
    })
  } else if (forbidden && error.status === 403) {
    toast.error('You do not have permission to do that')
  }
}
