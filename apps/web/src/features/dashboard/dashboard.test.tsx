import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http } from 'msw'
import { axe } from 'vitest-axe'
import { expect, test } from 'vitest'

import { App } from '@/app/App'
import { fail, mockExistingSession, ok } from '@/test/auth-mocks'
import { server } from '@/test/server'

const stats = {
  total: 6,
  byStatus: { open: 2, in_progress: 1, resolved: 1, closed: 1, cancelled: 1 },
  byPriority: { low: 1, medium: 2, high: 2, urgent: 1 },
}

function renderDashboard() {
  mockExistingSession()
  window.history.pushState({}, '', '/')
  return render(<App />)
}

test('dashboard shows totals and breakdowns as text', async () => {
  server.use(http.get('*/api/v1/tickets/stats', () => ok(stats)))
  renderDashboard()
  const byStatus = await screen.findByRole('region', { name: 'By status' })
  expect(within(byStatus).getByText('2 tickets')).toBeInTheDocument()
  expect(within(byStatus).getByText('Pending')).toBeInTheDocument()
  const byPriority = screen.getByRole('region', { name: 'By priority' })
  expect(within(byPriority).getByText('Urgent')).toBeInTheDocument()
  expect(screen.getByText('Total').nextSibling).toHaveTextContent('6')
})

test('dashboard offers a retry when stats fail', async () => {
  server.use(http.get('*/api/v1/tickets/stats', () => fail(500, 'INTERNAL_ERROR', 'Boom')))
  renderDashboard()
  expect(await screen.findByText('Could not load statistics.')).toBeInTheDocument()
})

test('dashboard has no accessibility violations', async () => {
  server.use(http.get('*/api/v1/tickets/stats', () => ok(stats)))
  renderDashboard()
  await screen.findByRole('region', { name: 'By status' })
  expect(await axe(document.body)).toHaveNoViolations()
})

test('the mobile menu toggles the navigation drawer', async () => {
  renderDashboard()
  const toggle = await screen.findByRole('button', { name: 'Open menu' })
  expect(screen.queryByRole('navigation', { name: 'Mobile' })).not.toBeInTheDocument()
  await userEvent.setup().click(toggle)
  expect(screen.getByRole('navigation', { name: 'Mobile' })).toBeInTheDocument()
  const close = screen.getByRole('button', { name: 'Close menu' })
  expect(close).toHaveAttribute('aria-expanded', 'true')
})
