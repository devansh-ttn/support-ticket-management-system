import { render, screen } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'

import { App } from '@/app/App'
import { server } from '@/test/server'

test('shell reports API healthy', async () => {
  render(<App />)
  expect(screen.getByRole('heading', { name: /support ticket/i })).toBeInTheDocument()
  expect(await screen.findByText('API ok')).toBeInTheDocument()
})

test('shell reports API unreachable on failure', async () => {
  server.use(http.get('*/api/v1/health', () => HttpResponse.error()))
  render(<App />)
  expect(await screen.findByText('API unreachable')).toBeInTheDocument()
})
