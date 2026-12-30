import { render, screen } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'

import { App } from '@/app/App'
import { fail, mockExistingSession, testUser } from '@/test/auth-mocks'
import { server } from '@/test/server'

// Own file: toasts live in module state, so another test's toast would leak into this one.
test('a 404 on a ticket shows the not-found page and no error toast', async () => {
  mockExistingSession(testUser)
  server.use(
    http.get('*/api/v1/tickets/:id', () => fail(404, 'NOT_FOUND', 'Ticket not found')),
    http.get('*/api/v1/users/team', () => HttpResponse.json({ success: true, data: [] })),
  )
  window.history.pushState({}, '', '/tickets/00000000-0000-0000-0000-000000000001')
  render(<App />)
  expect(await screen.findByRole('heading', { name: 'Ticket not found' })).toBeInTheDocument()
  expect(screen.queryByText('Something went wrong on our side')).not.toBeInTheDocument()
  expect(screen.queryByText('You do not have permission to do that')).not.toBeInTheDocument()
})
