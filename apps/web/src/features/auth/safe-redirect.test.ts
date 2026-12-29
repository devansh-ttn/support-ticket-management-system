import { expect, test } from 'vitest'

import { safeRedirectPath } from '@/features/auth/safe-redirect'

test.each([
  ['/tickets?status=open#top', '/tickets?status=open#top'],
  ['/', '/'],
  ['//evil.example', '/'],
  ['https://evil.example', '/'],
  ['/\\evil.example', '/'],
  ['/login', '/'],
  ['/register', '/'],
  [undefined, '/'],
  [42, '/'],
])('safeRedirectPath(%j) -> %s', (input, expected) => {
  expect(safeRedirectPath(input)).toBe(expected)
})
