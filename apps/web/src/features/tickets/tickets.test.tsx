import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http } from 'msw'
import { axe } from 'vitest-axe'
import { expect, test } from 'vitest'

import { App } from '@/app/App'
import type { Ticket } from '@/features/tickets/types'
import { fail, mockExistingSession, ok, testUser } from '@/test/auth-mocks'
import { server } from '@/test/server'

const ticket: Ticket = {
  id: '22222222-2222-2222-2222-222222222222',
  title: 'Printer is jammed',
  description: 'The printer on floor two jams on every job.',
  priority: 'high',
  status: 'resolved',
  creatorId: testUser.id,
  assignedToId: '33333333-3333-3333-3333-333333333333',
  commentCount: 2,
  allowedTransitions: [],
  createdAt: '2026-12-29T10:00:00Z',
  updatedAt: '2026-12-29T11:00:00Z',
}

function renderAt(path: string) {
  window.history.pushState({}, '', path)
  return render(<App />)
}

async function fillForm(title: string, description: string) {
  const user = userEvent.setup()
  const titleInput = await screen.findByLabelText('Title')
  if (title) await user.type(titleInput, title)
  if (description) await user.type(screen.getByLabelText('Description'), description)
  return user
}

test('create form validates like the server before calling the API', async () => {
  mockExistingSession()
  let called = false
  server.use(
    http.post('*/api/v1/tickets', () => {
      called = true
      return ok(ticket, 201)
    }),
  )
  renderAt('/tickets/new')
  const user = await fillForm('ab', 'too short')
  await user.click(screen.getByRole('button', { name: 'Create ticket' }))

  expect(await screen.findByText('Title must be at least 3 characters')).toBeInTheDocument()
  expect(screen.getByText('Description must be at least 10 characters')).toBeInTheDocument()
  expect(screen.getByLabelText('Title')).toBeInvalid()
  expect(called).toBe(false)
})

test('create form submits trimmed values and opens the new ticket', async () => {
  mockExistingSession()
  let body: unknown
  server.use(
    http.post('*/api/v1/tickets', async ({ request }) => {
      body = await request.json()
      return ok(ticket, 201)
    }),
    http.get(`*/api/v1/tickets/${ticket.id}`, () => ok(ticket)),
    http.get('*/api/v1/users/team', () =>
      ok([{ id: ticket.assignedToId, name: 'Ada Agent', role: 'agent' }]),
    ),
  )
  renderAt('/tickets/new')
  const user = await fillForm('  Printer is jammed  ', 'The printer on floor two jams on every job.')
  await user.selectOptions(screen.getByLabelText('Priority'), 'high')
  await user.click(screen.getByRole('button', { name: 'Create ticket' }))

  expect(await screen.findByRole('heading', { name: 'Printer is jammed' })).toBeInTheDocument()
  expect(window.location.pathname).toBe(`/tickets/${ticket.id}`)
  expect(body).toEqual({
    title: 'Printer is jammed',
    description: 'The printer on floor two jams on every job.',
    priority: 'high',
  })
  expect(await screen.findByText('Ada Agent')).toBeInTheDocument()
})

test('server 422 details are shown on the matching fields', async () => {
  mockExistingSession()
  server.use(
    http.post('*/api/v1/tickets', () =>
      fail(422, 'VALIDATION_ERROR', 'Request validation failed', [
        { field: 'title', message: 'Title is not allowed' },
      ]),
    ),
  )
  renderAt('/tickets/new')
  const user = await fillForm('Valid title', 'A long enough description.')
  await user.click(screen.getByRole('button', { name: 'Create ticket' }))

  expect(await screen.findByText('Title is not allowed')).toBeInTheDocument()
  expect(screen.getByLabelText('Title')).toBeInvalid()
  expect(window.location.pathname).toBe('/tickets/new')
})

test('an unexpected server failure shows an alert and keeps the input', async () => {
  mockExistingSession()
  server.use(http.post('*/api/v1/tickets', () => fail(500, 'INTERNAL_ERROR', 'Unexpected error')))
  renderAt('/tickets/new')
  const user = await fillForm('Valid title', 'A long enough description.')
  await user.click(screen.getByRole('button', { name: 'Create ticket' }))

  expect(await screen.findByRole('alert')).toHaveTextContent(/could not create the ticket/i)
  expect(screen.getByLabelText('Title')).toHaveValue('Valid title')
})

test('detail page shows the ticket with display labels and the assignee name', async () => {
  mockExistingSession()
  server.use(
    http.get(`*/api/v1/tickets/${ticket.id}`, () => ok(ticket)),
    http.get('*/api/v1/users/team', () =>
      ok([{ id: ticket.assignedToId, name: 'Ada Agent', role: 'agent' }]),
    ),
  )
  const { container } = renderAt(`/tickets/${ticket.id}`)

  expect(await screen.findByRole('heading', { name: 'Printer is jammed' })).toBeInTheDocument()
  expect(screen.getByText(ticket.description)).toBeInTheDocument()
  expect(screen.getByText('Pending')).toBeInTheDocument() // `resolved` is labelled "Pending"
  expect(screen.getByText('High')).toBeInTheDocument()
  expect(await screen.findByText('Ada Agent')).toBeInTheDocument()
  expect(await axe(container)).toHaveNoViolations()
})

test('detail page shows an unassigned ticket', async () => {
  mockExistingSession()
  server.use(
    http.get(`*/api/v1/tickets/${ticket.id}`, () => ok({ ...ticket, assignedToId: null })),
    http.get('*/api/v1/users/team', () => ok([])),
  )
  renderAt(`/tickets/${ticket.id}`)
  expect(await screen.findByText('Unassigned')).toBeInTheDocument()
})

test('a ticket the user cannot see shows a not-found page, not a leak', async () => {
  mockExistingSession()
  server.use(
    http.get(`*/api/v1/tickets/${ticket.id}`, () => fail(404, 'NOT_FOUND', 'Ticket not found')),
    http.get('*/api/v1/users/team', () => ok([])),
  )
  renderAt(`/tickets/${ticket.id}`)
  expect(await screen.findByRole('heading', { name: 'Ticket not found' })).toBeInTheDocument()
  expect(screen.getByRole('alert')).toHaveTextContent(/does not exist or you do not have access/i)
})
