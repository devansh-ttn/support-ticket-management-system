import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { afterEach, expect, test, vi } from 'vitest'

import { App } from '@/app/App'
import type { User } from '@/features/auth/types'
import type { Ticket } from '@/features/tickets/types'
import { fail, mockExistingSession, ok, testUser } from '@/test/auth-mocks'
import { server } from '@/test/server'

const agent: User = { ...testUser, id: '44444444-4444-4444-4444-444444444444', role: 'agent' }
const admin: User = { ...testUser, id: '55555555-5555-5555-5555-555555555555', role: 'admin' }

const ticket: Ticket = {
  id: '22222222-2222-2222-2222-222222222222',
  title: 'Printer is jammed',
  description: 'The printer on floor two jams on every job.',
  priority: 'high',
  status: 'in_progress',
  creatorId: testUser.id,
  assignedToId: null,
  commentCount: 0,
  allowedTransitions: ['resolved', 'cancelled'],
  createdAt: '2026-12-29T10:00:00Z',
  updatedAt: '2026-12-29T11:00:00Z',
}

const team = [{ id: agent.id, name: 'Ada Agent', role: 'agent' }]

afterEach(() => vi.restoreAllMocks())

function setup(user: User, current: Ticket = ticket) {
  mockExistingSession(user)
  server.use(
    http.get(`*/api/v1/tickets/${ticket.id}`, () => ok(current)),
    http.get('*/api/v1/users/team', () => ok(team)),
    http.get(`*/api/v1/tickets/${ticket.id}/comments`, () =>
      HttpResponse.json({
        success: true,
        data: [],
        meta: { page: 1, pageSize: 50, total: 0, totalPages: 1 },
      }),
    ),
  )
  window.history.pushState({}, '', `/tickets/${ticket.id}`)
  return render(<App />)
}

test('users get no status, assignee or delete controls', async () => {
  setup(testUser, { ...ticket, allowedTransitions: [] })
  await screen.findByRole('heading', { name: 'Printer is jammed' })
  expect(screen.queryByLabelText('Change status')).not.toBeInTheDocument()
  expect(screen.queryByLabelText('Assignee')).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Delete ticket' })).not.toBeInTheDocument()
})

test('agents see only the allowed next states, with display labels, and no delete', async () => {
  setup(agent)
  const select = await screen.findByLabelText('Change status')
  const options = Array.from(select.querySelectorAll('option')).map((o) => o.textContent)
  expect(options).toEqual(['In progress (current)', 'Pending', 'Cancelled'])
  expect(screen.queryByRole('button', { name: 'Delete ticket' })).not.toBeInTheDocument()
})

test('choosing a status sends the change and refetches the ticket', async () => {
  let current = ticket
  let body: unknown
  setup(agent)
  server.use(
    http.get(`*/api/v1/tickets/${ticket.id}`, () => ok(current)),
    http.patch(`*/api/v1/tickets/${ticket.id}/status`, async ({ request }) => {
      body = await request.json()
      current = { ...ticket, status: 'resolved', allowedTransitions: ['closed', 'cancelled'] }
      return ok(current)
    }),
  )
  const user = userEvent.setup()
  await user.selectOptions(await screen.findByLabelText('Change status'), 'resolved')

  await waitFor(() => expect(body).toEqual({ status: 'resolved' }))
  const select = await screen.findByLabelText('Change status')
  await waitFor(() =>
    expect(Array.from(select.querySelectorAll('option')).map((o) => o.textContent)).toEqual([
      'Pending (current)',
      'Completed',
      'Cancelled',
    ]),
  )
})

test('a rejected transition shows an alert and refetches', async () => {
  let fetches = 0
  setup(agent)
  server.use(
    http.get(`*/api/v1/tickets/${ticket.id}`, () => {
      fetches += 1
      return ok(ticket)
    }),
    http.patch(`*/api/v1/tickets/${ticket.id}/status`, () =>
      fail(400, 'INVALID_STATUS_TRANSITION', 'This status change is not allowed'),
    ),
  )
  const user = userEvent.setup()
  await user.selectOptions(await screen.findByLabelText('Change status'), 'cancelled')

  expect(await screen.findByRole('alert')).toHaveTextContent(/not allowed/i)
  await waitFor(() => expect(fetches).toBeGreaterThanOrEqual(2))
})

test('a forbidden change shows a permission message', async () => {
  setup(agent)
  server.use(
    http.patch(`*/api/v1/tickets/${ticket.id}/status`, () =>
      fail(403, 'FORBIDDEN', 'You do not have permission to do this'),
    ),
  )
  const user = userEvent.setup()
  await user.selectOptions(await screen.findByLabelText('Change status'), 'resolved')
  expect(await screen.findByRole('alert')).toHaveTextContent(/permission/i)
})

test('assignee picker lists the team and assigns', async () => {
  const bodies: unknown[] = []
  setup(agent)
  server.use(
    http.put(`*/api/v1/tickets/${ticket.id}/assignee`, async ({ request }) => {
      bodies.push(await request.json())
      return ok(ticket)
    }),
  )
  const user = userEvent.setup()
  const picker = await screen.findByLabelText('Assignee')
  await screen.findByRole('option', { name: 'Ada Agent' })
  await user.selectOptions(picker, agent.id)
  await waitFor(() => expect(bodies).toEqual([{ assignedToId: agent.id }]))
})

test('unassign sends null', async () => {
  let body: unknown
  setup(agent, { ...ticket, assignedToId: agent.id })
  server.use(
    http.put(`*/api/v1/tickets/${ticket.id}/assignee`, async ({ request }) => {
      body = await request.json()
      return ok({ ...ticket, assignedToId: null })
    }),
  )
  const user = userEvent.setup()
  const picker = await screen.findByLabelText('Assignee')
  await waitFor(() => expect(picker).toHaveValue(agent.id))
  await user.selectOptions(picker, '')
  await waitFor(() => expect(body).toEqual({ assignedToId: null }))
})

test('terminal tickets are read-only for staff', async () => {
  setup(agent, { ...ticket, status: 'closed', allowedTransitions: [] })
  expect(await screen.findByText(/completed and can no longer be edited/i)).toBeInTheDocument()
  expect(screen.queryByLabelText('Change status')).not.toBeInTheDocument()
  expect(screen.queryByLabelText('Assignee')).not.toBeInTheDocument()
})

test('admin can delete after confirming, and cancelling keeps the ticket', async () => {
  let deleted = false
  setup(admin)
  server.use(
    http.delete(`*/api/v1/tickets/${ticket.id}`, () => {
      deleted = true
      return new HttpResponse(null, { status: 204 })
    }),
  )
  const user = userEvent.setup()
  const button = await screen.findByRole('button', { name: 'Delete ticket' })

  vi.spyOn(window, 'confirm').mockReturnValueOnce(false)
  await user.click(button)
  expect(deleted).toBe(false)

  vi.spyOn(window, 'confirm').mockReturnValueOnce(true)
  await user.click(button)
  await waitFor(() => expect(deleted).toBe(true))
  await waitFor(() => expect(window.location.pathname).toBe('/'))
})
