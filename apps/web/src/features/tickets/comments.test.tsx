import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { axe } from 'vitest-axe'
import { expect, test } from 'vitest'

import { App } from '@/app/App'
import type { Comment, Ticket } from '@/features/tickets/types'
import { fail, mockExistingSession, ok, testUser } from '@/test/auth-mocks'
import { server } from '@/test/server'

const ticket: Ticket = {
  id: '22222222-2222-2222-2222-222222222222',
  title: 'Printer is jammed',
  description: 'The printer on floor two jams on every job.',
  priority: 'high',
  status: 'closed',
  creatorId: testUser.id,
  assignedToId: null,
  commentCount: 1,
  allowedTransitions: [],
  createdAt: '2026-12-29T10:00:00Z',
  updatedAt: '2026-12-29T11:00:00Z',
}

function comment(n: number, overrides: Partial<Comment> = {}): Comment {
  return {
    id: `c${n}`,
    ticketId: ticket.id,
    authorId: '44444444-4444-4444-4444-444444444444',
    authorName: 'Ada Agent',
    authorRole: 'agent',
    body: `Comment ${n}`,
    createdAt: '2026-12-29T12:00:00Z',
    ...overrides,
  }
}

function page(items: Comment[], pageNumber: number, totalPages: number) {
  return HttpResponse.json({
    success: true,
    data: items,
    meta: { page: pageNumber, pageSize: 2, total: 3, totalPages },
  })
}

function setup(comments: Comment[] = []) {
  mockExistingSession()
  server.use(
    http.get(`*/api/v1/tickets/${ticket.id}`, () => ok(ticket)),
    http.get('*/api/v1/users/team', () => ok([])),
    http.get(`*/api/v1/tickets/${ticket.id}/comments`, () => page(comments, 1, 1)),
  )
  window.history.pushState({}, '', `/tickets/${ticket.id}`)
  return render(<App />)
}

test('shows the empty state and the comment count', async () => {
  const { container } = setup()
  expect(await screen.findByText(/no comments yet/i)).toBeInTheDocument()
  expect(screen.getByText('Comments', { selector: 'dt' }).nextSibling).toHaveTextContent('1')
  expect(await axe(container)).toHaveNoViolations()
})

test('renders author, role badge and plain-text body on a closed ticket', async () => {
  setup([comment(1, { body: '<img src=x onerror=alert(1)> hello' })])
  const item = (await screen.findByText('Ada Agent')).closest('li')!
  expect(within(item).getByText('Agent')).toBeInTheDocument()
  expect(within(item).getByText('<img src=x onerror=alert(1)> hello')).toBeInTheDocument()
  expect(item.querySelector('img')).toBeNull()
  // The ticket is closed, yet the composer is available.
  expect(screen.getByLabelText('Add a comment')).toBeEnabled()
})

test('submitting appends the comment immediately and clears the box', async () => {
  setup()
  let sent: unknown
  let release: () => void = () => undefined
  const gate = new Promise<void>((resolve) => (release = resolve))
  server.use(
    http.post(`*/api/v1/tickets/${ticket.id}/comments`, async ({ request }) => {
      sent = await request.json()
      await gate
      return ok(
        comment(9, {
          authorName: testUser.name,
          authorRole: 'user',
          body: 'Thanks',
        }),
        201,
      )
    }),
  )
  const user = userEvent.setup()
  await user.type(await screen.findByLabelText('Add a comment'), '  Thanks  ')
  await user.click(screen.getByRole('button', { name: 'Post comment' }))

  // Optimistic: visible before the server answered.
  expect(await screen.findByText('Thanks')).toBeInTheDocument()
  expect(screen.getByLabelText('Add a comment')).toHaveValue('')
  release()
  await waitFor(() => expect(sent).toEqual({ body: 'Thanks' }))
})

test('a failed submit rolls the comment back and restores the text', async () => {
  setup()
  server.use(
    http.post(`*/api/v1/tickets/${ticket.id}/comments`, () =>
      fail(500, 'INTERNAL_ERROR', 'Unexpected error'),
    ),
  )
  const user = userEvent.setup()
  await user.type(await screen.findByLabelText('Add a comment'), 'Will fail')
  await user.click(screen.getByRole('button', { name: 'Post comment' }))

  expect(await screen.findByRole('alert')).toHaveTextContent(/could not post your comment/i)
  expect(screen.getByLabelText('Add a comment')).toHaveValue('Will fail')
  // The thread, not the global error toast (also a list item), must hold no comment.
  const thread = screen.getByRole('region', { name: /comments/i })
  expect(within(thread).queryByRole('listitem')).not.toBeInTheDocument()
  expect(screen.getByText(/no comments yet/i)).toBeInTheDocument()
})

test('whitespace-only input cannot be submitted', async () => {
  setup()
  const user = userEvent.setup()
  await user.type(await screen.findByLabelText('Add a comment'), '   ')
  expect(screen.getByRole('button', { name: 'Post comment' })).toBeDisabled()
})

test('long threads load more on demand', async () => {
  mockExistingSession()
  server.use(
    http.get(`*/api/v1/tickets/${ticket.id}`, () => ok(ticket)),
    http.get('*/api/v1/users/team', () => ok([])),
    http.get(`*/api/v1/tickets/${ticket.id}/comments`, ({ request }) => {
      const requested = Number(new URL(request.url).searchParams.get('page') ?? '1')
      return requested === 1 ? page([comment(1), comment(2)], 1, 2) : page([comment(3)], 2, 2)
    }),
  )
  window.history.pushState({}, '', `/tickets/${ticket.id}`)
  render(<App />)

  expect(await screen.findByText('Comment 2')).toBeInTheDocument()
  expect(screen.queryByText('Comment 3')).not.toBeInTheDocument()
  await userEvent.setup().click(screen.getByRole('button', { name: 'Load more comments' }))
  expect(await screen.findByText('Comment 3')).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Load more comments' })).not.toBeInTheDocument()
})

test('a comment-load failure shows a retry', async () => {
  setup()
  server.use(
    http.get(`*/api/v1/tickets/${ticket.id}/comments`, () =>
      fail(500, 'INTERNAL_ERROR', 'Unexpected error'),
    ),
  )
  expect(await screen.findByText('Could not load comments.')).toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Retry' })).toBeInTheDocument()
})
