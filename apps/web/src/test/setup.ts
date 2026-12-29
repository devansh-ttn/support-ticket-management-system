import '@testing-library/jest-dom/vitest'
import { cleanup } from '@testing-library/react'
import { afterAll, afterEach, beforeAll, expect } from 'vitest'
import * as axeMatchers from 'vitest-axe/matchers'

import { setAccessToken, setSessionLostHandler } from '@/lib/api'
import { server } from '@/test/server'

expect.extend(axeMatchers)

// Node's fetch rejects relative URLs; resolve them against the jsdom origin like a browser.
const nativeFetch = globalThis.fetch
globalThis.fetch = (input, init) =>
  nativeFetch(typeof input === 'string' ? new URL(input, window.location.href) : input, init)

beforeAll(() => server.listen({ onUnhandledFrame: 'error' }))
afterEach(() => {
  cleanup()
  server.resetHandlers()
  // The API client keeps the access token in module state; don't leak it between tests.
  setAccessToken(null)
  setSessionLostHandler(null)
  window.history.pushState({}, '', '/')
})
afterAll(() => server.close())
