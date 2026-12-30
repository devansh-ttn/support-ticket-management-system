import { describe, expect, it } from 'vitest'

import html from '../index.html?raw'
import nginx from '../nginx.conf?raw'

describe('production CSP', () => {
  it('allows exactly the inline theme script in index.html', async () => {
    const inline = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)]
    expect(inline).toHaveLength(1)
    const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(inline[0][1]))
    const hash = btoa(String.fromCharCode(...new Uint8Array(digest)))
    expect(nginx).toContain(`'sha256-${hash}'`)
  })
})
