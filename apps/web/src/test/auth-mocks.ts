import { http, HttpResponse } from 'msw'

import type { TokenResponse, User } from '@/features/auth/types'
import { server } from '@/test/server'

export const testUser: User = {
  id: '11111111-1111-1111-1111-111111111111',
  name: 'Test Person',
  email: 'test.person@example.com',
  role: 'user',
  created_at: '2026-12-29T10:00:00Z',
}

export function tokenResponse(user: User = testUser, token = 'access-1'): TokenResponse {
  return { access_token: token, token_type: 'bearer', expires_in: 900, user }
}

export function ok<T>(data: T, status = 200) {
  return HttpResponse.json({ success: true, data }, { status })
}

export function fail(
  status: number,
  code: string,
  message: string,
  details?: unknown,
  requestId?: string,
) {
  return HttpResponse.json(
    { success: false, error: { code, message, details, requestId } },
    { status },
  )
}

/** The refresh cookie is valid: reloading the SPA restores this user. */
export function mockExistingSession(user: User = testUser) {
  server.use(http.post('*/api/v1/auth/refresh', () => ok(tokenResponse(user))))
}

/** No cookie / expired session. */
export function mockNoSession() {
  server.use(
    http.post('*/api/v1/auth/refresh', () =>
      fail(401, 'UNAUTHENTICATED', 'Authentication required'),
    ),
  )
}
