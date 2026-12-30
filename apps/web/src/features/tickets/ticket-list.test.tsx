import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { axe } from 'vitest-axe'
import { expect, test, vi } from 'vitest'

import { App } from '@/app/App'
import { SEARCH_DEBOUNCE_MS } from '@/components/HeaderSearch'
import { listQueryString } from '@/features/tickets/api'
import { paramsFromUrl, paramsToUrl } from '@/features/tickets/list-params'
import type { Ticket } from '@/features/tickets/types'
import { fail, mockExistingSession, testUser } from '@/test/auth-mocks'
import { server } from '@/test/server'

function makeTicket(n: number, overrides: Partial<Ticket> = {}): Ticket {
  return {
    id: `00000000-0000-0000-0000-${String(n).padStart(12, '0')}`,
    title: `Ticket ${n}`,
    description: `Description for ticket ${n}`,
    priority: 'medium',
    status: 'open',
    creatorId: testUser.id,
    assignedToId: null,
    commentCount: 0,
    allowedTransitions: [],
    createdAt: '2026-12-29T10:00:00Z',
    updatedAt: '2026-12-29T10:00:00Z',
    ...overrides,
  }
}

/** Serves `items` for every list request and records each request's query string. */
function mockList(
  items: Ticket[],
  meta = { page: 1, pageSize: 50, total: items.length, totalPages: 1 },
) {
  const requests: URLSearchParams[] = []
  server.use(
    http.get('*/api/v1/tickets', ({ request }) => {
      const query = new URL(request.url).searchParams
      requests.push(query)
      const page = Number(query.get('page') ?? 1)
      return HttpResponse.json({
        success: true,
        data: items,
        meta: { ...meta, page },
      })
    }),
  )
  return requests
}

function renderAt(path: string) {
  window.history.pushState({}, '', path)
  return render(<App />)
}

test('url state round-trips and ignores unknown values', () => {
  const params = paramsFromUrl(
    new URLSearchParams('page=3&search= vpn &status=open,bogus&priority=high'),
  )
  expect(params).toEqual({
    page: 3,
    search: 'vpn',
    status: ['open'],
    priority: ['high'],
  })
  expect(paramsToUrl(params).toString()).toBe('search=vpn&status=open&priority=high&page=3')
  expect(paramsFromUrl(new URLSearchParams('page=-4&pageSize=9')).page).toBe(1)
  expect(listQueryString(paramsFromUrl(new URLSearchParams()))).toBe('')
})

test('list shows tickets with display labels, in table and card layouts', async () => {
  mockExistingSession()
  mockList([makeTicket(1, { status: 'resolved', priority: 'high' }), makeTicket(2)])
  const { container } = renderAt('/')

  const table = await screen.findByRole('table')
  expect(within(table).getByRole('link', { name: 'Ticket 1' })).toHaveAttribute(
    'href',
    '/tickets/00000000-0000-0000-0000-000000000001',
  )
  expect(within(table).getByText('Pending')).toBeInTheDocument() // `resolved` is labelled "Pending"
  expect(within(table).getByText('High')).toBeInTheDocument()
  expect(within(screen.getByRole('list', { name: 'Tickets' })).getAllByRole('link')).toHaveLength(2)
  expect(screen.getByText('Page 1 of 1 (2 tickets)')).toBeInTheDocument()
  expect(await axe(container)).toHaveNoViolations()
})

test('the URL query string is restored into the first request on reload', async () => {
  mockExistingSession()
  const requests = mockList([makeTicket(1)], {
    page: 2,
    pageSize: 50,
    total: 120,
    totalPages: 3,
  })
  renderAt('/?search=vpn&status=open,in_progress&priority=urgent&page=2')

  await screen.findByRole('table')
  expect(requests[0].get('search')).toBe('vpn')
  expect(requests[0].get('status')).toBe('open,in_progress')
  expect(requests[0].get('priority')).toBe('urgent')
  expect(requests[0].get('page')).toBe('2')
  expect(screen.getByRole('searchbox', { name: 'Search tickets' })).toHaveValue('vpn')
  expect(screen.getByRole('button', { name: 'Open' })).toHaveAttribute('aria-pressed', 'true')
  expect(screen.getByRole('button', { name: 'Completed' })).toHaveAttribute('aria-pressed', 'false')
})

test('header search is debounced: typing fast sends one request for the final term', async () => {
  mockExistingSession()
  const requests = mockList([makeTicket(1)])
  renderAt('/')
  await screen.findByRole('table')
  const initial = requests.length

  const user = userEvent.setup()
  await user.type(screen.getByRole('searchbox', { name: 'Search tickets' }), 'vpn')
  // Nothing is committed while the user is still typing.
  expect(window.location.search).toBe('')
  expect(requests).toHaveLength(initial)

  await waitFor(() => expect(window.location.search).toBe('?search=vpn'), {
    timeout: SEARCH_DEBOUNCE_MS * 5,
  })
  await waitFor(() => expect(requests).toHaveLength(initial + 1))
  expect(requests.at(-1)?.get('search')).toBe('vpn')
})

test('filters toggle into the URL and reset to page 1', async () => {
  mockExistingSession()
  const requests = mockList([makeTicket(1)], {
    page: 2,
    pageSize: 50,
    total: 120,
    totalPages: 3,
  })
  renderAt('/?page=2')
  await screen.findByRole('table')

  const user = userEvent.setup()
  await user.click(screen.getByRole('button', { name: 'Open' }))
  await user.click(screen.getByRole('button', { name: 'High' }))

  await waitFor(() => expect(window.location.search).toBe('?status=open&priority=high'))
  await waitFor(() => expect(requests.at(-1)?.get('priority')).toBe('high'))
  expect(requests.at(-1)?.get('status')).toBe('open')
  expect(requests.at(-1)?.has('page')).toBe(false)

  await user.click(screen.getByRole('button', { name: 'Open' })) // toggles back off
  await waitFor(() => expect(window.location.search).toBe('?priority=high'))
})

test('pagination moves through pages and back/forward restores them', async () => {
  mockExistingSession()
  const requests = mockList([makeTicket(1)], {
    page: 1,
    pageSize: 50,
    total: 120,
    totalPages: 3,
  })
  renderAt('/')
  expect(await screen.findByText('Page 1 of 3 (120 tickets)')).toBeInTheDocument()
  const user = userEvent.setup()
  expect(screen.getByRole('button', { name: 'Previous' })).toBeDisabled()

  await user.click(screen.getByRole('button', { name: 'Next' }))
  expect(await screen.findByText('Page 2 of 3 (120 tickets)')).toBeInTheDocument()
  expect(window.location.search).toBe('?page=2')
  expect(requests.at(-1)?.get('page')).toBe('2')

  window.history.back()
  expect(await screen.findByText('Page 1 of 3 (120 tickets)')).toBeInTheDocument()
  expect(window.location.search).toBe('')
})

test('empty result shows a message, and clearing filters resets the URL', async () => {
  mockExistingSession()
  mockList([], { page: 1, pageSize: 50, total: 0, totalPages: 0 })
  renderAt('/?status=closed')

  expect(await screen.findByText('No tickets match your search or filters.')).toBeInTheDocument()
  expect(screen.queryByRole('navigation', { name: 'Pagination' })).not.toBeInTheDocument()
  await userEvent.setup().click(screen.getByRole('button', { name: 'Clear filters' }))
  await waitFor(() => expect(window.location.search).toBe(''))
})

test('a failing list shows an alert and Retry recovers', async () => {
  mockExistingSession()
  server.use(http.get('*/api/v1/tickets', () => fail(500, 'INTERNAL_ERROR', 'Unexpected error')))
  renderAt('/')
  expect(await screen.findByRole('alert')).toHaveTextContent(/could not load tickets/i)

  mockList([makeTicket(7)])
  await userEvent.setup().click(screen.getByRole('button', { name: 'Retry' }))
  expect(await screen.findAllByRole('link', { name: 'Ticket 7' })).toHaveLength(2) // table + card
})

test('a skeleton shows while the first page loads', async () => {
  mockExistingSession()
  mockList([makeTicket(1)])
  renderAt('/')
  expect(await screen.findByRole('status', { name: 'Loading tickets' })).toBeInTheDocument()
  expect(await screen.findByRole('table')).toBeInTheDocument()
})

test('export button downloads my tickets as CSV with the current filters', async () => {
  mockExistingSession()
  mockList([makeTicket(1)])
  const requests: URL[] = []
  server.use(
    http.get('*/api/v1/tickets/export', ({ request }) => {
      requests.push(new URL(request.url))
      return new HttpResponse('\ufeffID,Title\r\n', {
        headers: {
          'Content-Type': 'text/csv; charset=utf-8',
          'Content-Disposition': 'attachment; filename="tickets-20261230.csv"',
        },
      })
    }),
  )
  const createObjectURL = vi.fn(() => 'blob:mock')
  const revokeObjectURL = vi.fn()
  Object.assign(URL, { createObjectURL, revokeObjectURL })
  const clicked: string[] = []
  const click = vi
    .spyOn(HTMLAnchorElement.prototype, 'click')
    .mockImplementation(function (this: HTMLAnchorElement) {
      clicked.push(this.download)
    })

  renderAt('/?status=open')
  await userEvent.click(await screen.findByRole('button', { name: 'Export CSV' }))

  await waitFor(() => expect(clicked).toEqual(['tickets-20261230.csv']))
  expect(requests[0]?.searchParams.get('status')).toBe('open')
  expect(requests[0]?.searchParams.has('page')).toBe(false)
  expect(createObjectURL).toHaveBeenCalledOnce()
  expect(revokeObjectURL).toHaveBeenCalledWith('blob:mock')
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  click.mockRestore()
})

test('export failure shows an error and re-enables the button', async () => {
  mockExistingSession()
  mockList([makeTicket(1)])
  server.use(
    http.get('*/api/v1/tickets/export', () =>
      fail(500, 'INTERNAL_ERROR', 'Unexpected error'),
    ),
  )

  renderAt('/')
  await userEvent.click(await screen.findByRole('button', { name: 'Export CSV' }))

  expect(await screen.findByText('Could not export tickets. Please try again.')).toBeVisible()
  expect(screen.getByRole('button', { name: 'Export CSV' })).toBeEnabled()
})
