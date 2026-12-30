import { expect, test } from 'vitest'

import { relativeTime } from '@/lib/relative-time'

const now = new Date('2026-12-30T12:00:00Z').getTime()

test.each([
  ['2026-12-30T11:59:40Z', 'just now'],
  ['2026-12-30T11:55:00Z', '5 minutes ago'],
  ['2026-12-30T09:00:00Z', '3 hours ago'],
  ['2026-12-29T12:00:00Z', 'yesterday'],
  ['2026-10-30T12:00:00Z', '2 months ago'],
])('%s is %s', (iso, expected) => {
  expect(relativeTime(iso, now)).toBe(expected)
})
