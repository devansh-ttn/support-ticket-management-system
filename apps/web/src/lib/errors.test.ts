import { expect, test, vi } from 'vitest'

import { ApiError } from '@/lib/api'
import { applyFieldErrors } from '@/lib/errors'

const validation = (details: unknown) =>
  new ApiError(422, 'VALIDATION_ERROR', 'Request validation failed', details, 'req-1')

test('maps known fields and ignores unknown ones', () => {
  const set = vi.fn()
  const mapped = applyFieldErrors(
    validation([
      { field: 'title', message: 'Too short', type: 'invalid' },
      { field: 'nope', message: 'ignored', type: 'invalid' },
    ]),
    ['title', 'description'] as const,
    set,
  )
  expect(mapped).toBe(true)
  expect(set).toHaveBeenCalledTimes(1)
  expect(set).toHaveBeenCalledWith('title', 'Too short')
})

test('returns false when nothing maps or the error is not a 422', () => {
  const set = vi.fn()
  const unknownField = validation([{ field: 'x', message: 'm' }])
  expect(applyFieldErrors(unknownField, ['title'] as const, set)).toBe(false)
  expect(applyFieldErrors(validation(null), ['title'] as const, set)).toBe(false)
  expect(applyFieldErrors(new ApiError(500, 'X', 'boom'), ['title'] as const, set)).toBe(false)
  expect(applyFieldErrors(new Error('plain'), ['title'] as const, set)).toBe(false)
  expect(set).not.toHaveBeenCalled()
})

test('falls back to a generic message when the server sends none', () => {
  const set = vi.fn()
  applyFieldErrors(validation([{ field: 'title' }]), ['title'] as const, set)
  expect(set).toHaveBeenCalledWith('title', 'Invalid value')
})
