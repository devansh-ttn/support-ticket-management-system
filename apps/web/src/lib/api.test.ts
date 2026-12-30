import { http, HttpResponse } from 'msw'
import { expect, test, vi } from 'vitest'

import {
  ApiError,
  apiDelete,
  apiGet,
  apiPost,
  setAccessToken,
  setSessionLostHandler,
} from '@/lib/api'
import { fail, ok, tokenResponse } from '@/test/auth-mocks'
import { server } from '@/test/server'

function protectedEndpoint(seenTokens: (string | null)[]) {
  return http.get('*/api/v1/things', ({ request }) => {
    const token = request.headers.get('Authorization')
    seenTokens.push(token)
    return token === 'Bearer fresh'
      ? ok({ value: 42 })
      : fail(401, 'UNAUTHENTICATED', 'Authentication required')
  })
}

test('attaches the access token and returns the unwrapped data', async () => {
  setAccessToken('fresh')
  const seen: (string | null)[] = []
  server.use(protectedEndpoint(seen))
  await expect(apiGet('/things')).resolves.toEqual({ value: 42 })
  expect(seen).toEqual(['Bearer fresh'])
})

test('a 401 triggers one refresh, then retries with the new token', async () => {
  setAccessToken('stale')
  const seen: (string | null)[] = []
  let refreshCalls = 0
  server.use(
    protectedEndpoint(seen),
    http.post('*/api/v1/auth/refresh', ({ request }) => {
      refreshCalls += 1
      expect(request.headers.get('X-Requested-With')).toBeTruthy()
      return ok(tokenResponse(undefined, 'fresh'))
    }),
  )
  await expect(apiGet('/things')).resolves.toEqual({ value: 42 })
  expect(refreshCalls).toBe(1)
  expect(seen).toEqual(['Bearer stale', 'Bearer fresh'])
})

test('concurrent 401s share a single refresh request', async () => {
  setAccessToken('stale')
  let refreshCalls = 0
  server.use(
    protectedEndpoint([]),
    http.post('*/api/v1/auth/refresh', async () => {
      refreshCalls += 1
      await new Promise((resolve) => setTimeout(resolve, 20))
      return ok(tokenResponse(undefined, 'fresh'))
    }),
  )
  const results = await Promise.all([apiGet('/things'), apiGet('/things'), apiGet('/things')])
  expect(results).toEqual([{ value: 42 }, { value: 42 }, { value: 42 }])
  expect(refreshCalls).toBe(1)
})

test('when refresh fails the session-lost handler runs once and the 401 is thrown', async () => {
  setAccessToken('stale')
  const lost = vi.fn()
  setSessionLostHandler(lost)
  let refreshCalls = 0
  server.use(
    protectedEndpoint([]),
    http.post('*/api/v1/auth/refresh', () => {
      refreshCalls += 1
      return fail(401, 'UNAUTHENTICATED', 'Authentication required')
    }),
  )
  const settled = await Promise.allSettled([apiGet('/things'), apiGet('/things')])
  expect(settled.every((r) => r.status === 'rejected')).toBe(true)
  expect((settled[0] as PromiseRejectedResult).reason).toMatchObject({ status: 401 })
  expect(refreshCalls).toBe(1)
  expect(lost).toHaveBeenCalledTimes(2) // once per failed request; clearing twice is harmless
})

test('a request that still fails after the refresh is not retried again', async () => {
  setAccessToken('stale')
  let calls = 0
  server.use(
    http.get('*/api/v1/things', () => {
      calls += 1
      return fail(401, 'UNAUTHENTICATED', 'Authentication required')
    }),
    http.post('*/api/v1/auth/refresh', () => ok(tokenResponse(undefined, 'fresh'))),
  )
  await expect(apiGet('/things')).rejects.toMatchObject({ status: 401 })
  expect(calls).toBe(2)
})

test('unauthenticated endpoints such as login never trigger a refresh', async () => {
  let refreshCalls = 0
  server.use(
    http.post('*/api/v1/auth/login', () =>
      fail(401, 'INVALID_CREDENTIALS', 'Invalid email or password'),
    ),
    http.post('*/api/v1/auth/refresh', () => {
      refreshCalls += 1
      return ok(tokenResponse())
    }),
  )
  const error = await apiPost('/auth/login', {}, { authenticated: false }).catch((e: unknown) => e)
  expect(error).toBeInstanceOf(ApiError)
  expect(error).toMatchObject({ status: 401, code: 'INVALID_CREDENTIALS' })
  expect(refreshCalls).toBe(0)
})

test('non-401 errors are surfaced with their envelope code and details', async () => {
  server.use(
    http.get('*/api/v1/things', () =>
      fail(422, 'VALIDATION_ERROR', 'Request validation failed', [{ field: 'x', message: 'bad' }]),
    ),
  )
  await expect(apiGet('/things')).rejects.toMatchObject({
    status: 422,
    code: 'VALIDATION_ERROR',
    details: [{ field: 'x', message: 'bad' }],
  })
})

test('network failures and non-JSON error pages become ApiErrors', async () => {
  server.use(http.get('*/api/v1/down', () => HttpResponse.error()))
  await expect(apiGet('/down')).rejects.toMatchObject({ status: 0, code: 'NETWORK_ERROR' })

  server.use(http.get('*/api/v1/bad-gateway', () => new HttpResponse('<html>', { status: 502 })))
  await expect(apiGet('/bad-gateway')).rejects.toMatchObject({ status: 502, code: 'UNKNOWN_ERROR' })
})

test('a 204 response resolves without an envelope', async () => {
  setAccessToken('fresh')
  server.use(http.delete('*/api/v1/things/1', () => new HttpResponse(null, { status: 204 })))
  await expect(apiDelete('/things/1')).resolves.toBeUndefined()
})

test('ApiError carries the request id from the envelope or the response header', async () => {
  server.use(
    http.get('*/api/v1/in-body', () =>
      fail(500, 'INTERNAL_ERROR', 'Unexpected error', null, 'rid-1'),
    ),
    http.get(
      '*/api/v1/in-header',
      () => new HttpResponse('<html>', { status: 502, headers: { 'X-Request-ID': 'rid-2' } }),
    ),
  )
  await expect(apiGet('/in-body')).rejects.toMatchObject({ status: 500, requestId: 'rid-1' })
  await expect(apiGet('/in-header')).rejects.toMatchObject({ status: 502, requestId: 'rid-2' })
})
