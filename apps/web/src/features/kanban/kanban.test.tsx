import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { axe } from 'vitest-axe'
import { expect, test } from 'vitest'

import { App } from '@/app/App'
import type { User } from '@/features/auth/types'
import { decideMove } from '@/features/kanban/moves'
import type { Ticket, TicketStatus } from '@/features/tickets/types'
import { fail, mockExistingSession, ok, testUser } from '@/test/auth-mocks'
import { server } from '@/test/server'

const agent: User = { ...testUser, id: '44444444-4444-4444-4444-444444444444', role: 'agent' }

function makeTicket(n: number, status: TicketStatus, transitions: TicketStatus[]): Ticket {
  return {
    id: `00000000-0000-0000-0000-${String(n).padStart(12, '0')}`,
    title: `Ticket ${n}`,
    description: `Description for ticket ${n}`,
    priority: 'medium',
    status,
    creatorId: testUser.id,
    assignedToId: null,
    commentCount: 0,
    allowedTransitions: transitions,
    createdAt: '2026-12-29T10:00:00Z',
    updatedAt: '2026-12-29T10:00:00Z',
  }
}

/** Serves each column from `board`, keyed by the `status` query, and records move requests. */
function setupBoard(user: User, board: Ticket[], movedStatus?: () => Response | Promise<Response>) {
  mockExistingSession(user)
  const moves: { id: string; body: unknown }[] = []
  server.use(
    http.get('*/api/v1/tickets', ({ request }) => {
      const status = new URL(request.url).searchParams.get('status')
      const items = board.filter((t) => t.status === status)
      return HttpResponse.json({
        success: true,
        data: items,
        meta: { page: 1, pageSize: 100, total: items.length, totalPages: 1 },
      })
    }),
    http.patch('*/api/v1/tickets/:id/status', async ({ request, params }) => {
      const body = (await request.json()) as { status: TicketStatus }
      moves.push({ id: String(params.id), body })
      if (movedStatus) return movedStatus()
      // The server is the authority: later refetches must see the ticket in its new column.
      const ticket = board.find((t) => t.id === params.id)
      if (ticket) ticket.status = body.status
      return ok(ticket)
    }),
  )
  window.history.pushState({}, '', '/kanban')
  render(<App />)
  return moves
}

const column = (name: string) => screen.findByRole('region', { name: new RegExp(`^${name}`) })

test('moving a card sends the target status and shows it in the new column', async () => {
  const open = makeTicket(1, 'open', ['in_progress', 'cancelled'])
  const moves = setupBoard(agent, [open])
  const user = userEvent.setup()
  const select = await screen.findByLabelText('Move Ticket 1')
  await user.selectOptions(select, 'in_progress')

  expect(moves).toEqual([{ id: open.id, body: { status: 'in_progress' } }])
  const target = await column('In progress')
  expect(within(target).getByText('Ticket 1')).toBeInTheDocument()
  expect(within(await column('Open')).queryByText('Ticket 1')).not.toBeInTheDocument()
})

test.each([
  [400, 'VALIDATION_ERROR', /not allowed/i],
  [403, 'FORBIDDEN', /permission/i],
])('a %i rejection rolls the card back and shows an error', async (status, code, message) => {
  const open = makeTicket(1, 'open', ['in_progress'])
  setupBoard(agent, [open], () => fail(status, code, 'Rejected'))
  const user = userEvent.setup()
  await user.selectOptions(await screen.findByLabelText('Move Ticket 1'), 'in_progress')

  expect(await screen.findByRole('alert')).toHaveTextContent(message)
  const openColumn = screen.getByRole('region', { name: /^Open/ })
  await waitFor(() => expect(within(openColumn).getByText('Ticket 1')).toBeVisible())
  const inProgress = screen.getByRole('region', { name: /^In progress/ })
  expect(within(inProgress).queryByText('Ticket 1')).toBeNull()
})

test('terminal cards have no drag handle or move control', async () => {
  setupBoard(agent, [makeTicket(1, 'closed', []), makeTicket(2, 'open', ['in_progress'])])
  expect(await screen.findByText('Ticket 1')).toBeInTheDocument()
  expect(screen.queryByLabelText('Drag Ticket 1')).not.toBeInTheDocument()
  expect(screen.queryByLabelText('Move Ticket 1')).not.toBeInTheDocument()
  expect(screen.getByLabelText('Drag Ticket 2')).toBeInTheDocument()
})

test('users cannot reach the board and get no Board link', async () => {
  mockExistingSession(testUser)
  window.history.pushState({}, '', '/kanban')
  render(<App />)
  expect(await screen.findByRole('heading', { name: /support ticket/i })).toBeInTheDocument()
  expect(window.location.pathname).toBe('/')
  expect(screen.queryByRole('link', { name: 'Board' })).not.toBeInTheDocument()
})

test('agents see the Board link', async () => {
  setupBoard(agent, [])
  expect((await screen.findAllByRole('link', { name: 'Board' })).length).toBeGreaterThan(0)
})

test('board has no accessibility violations', async () => {
  setupBoard(agent, [makeTicket(1, 'open', ['in_progress']), makeTicket(2, 'closed', [])])
  await screen.findByText('Ticket 1')
  expect(await axe(document.body)).toHaveNoViolations()
})

test('decideMove only sends allowed targets', () => {
  const t = makeTicket(1, 'open', ['in_progress', 'cancelled'])
  expect(decideMove(t, 'in_progress')).toEqual({ kind: 'move', target: 'in_progress' })
  expect(decideMove(t, 'open')).toEqual({ kind: 'none' })
  expect(decideMove(t, null)).toEqual({ kind: 'none' })
  expect(decideMove(t, 'closed').kind).toBe('rejected')
  expect(decideMove(makeTicket(2, 'closed', []), 'open').kind).toBe('rejected')
})
