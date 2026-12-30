import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { expect, test, vi } from 'vitest'

import { App } from '@/app/App'
import { ErrorBoundary } from '@/app/ErrorBoundary'
import { fail, mockExistingSession, mockNoSession, testUser } from '@/test/auth-mocks'
import { server } from '@/test/server'

function renderSignedIn(path = '/') {
  mockExistingSession(testUser)
  window.history.pushState({}, '', path)
  render(<App />)
}

test('a 500 on a page load toasts a friendly message with the request id', async () => {
  server.use(
    http.get('*/api/v1/tickets', () =>
      fail(500, 'INTERNAL_ERROR', 'Unexpected error', null, 'req-abc-123'),
    ),
  )
  renderSignedIn()
  expect(await screen.findByText('Something went wrong on our side')).toBeInTheDocument()
  expect(screen.getByText('Reference: req-abc-123')).toBeInTheDocument()
})

test('the request id falls back to the X-Request-ID header', async () => {
  server.use(
    http.get('*/api/v1/tickets', () =>
      HttpResponse.json(
        { success: false, error: { code: 'INTERNAL_ERROR', message: 'Unexpected error' } },
        { status: 500, headers: { 'X-Request-ID': 'req-from-header' } },
      ),
    ),
  )
  renderSignedIn()
  expect(await screen.findByText('Reference: req-from-header')).toBeInTheDocument()
})

test('a network failure toasts that the server could not be reached', async () => {
  server.use(http.get('*/api/v1/tickets', () => HttpResponse.error()))
  renderSignedIn()
  expect(await screen.findByText('Could not reach the server')).toBeInTheDocument()
})

test('a 403 on a page load toasts a permission message', async () => {
  server.use(
    http.get('*/api/v1/tickets', () => fail(403, 'FORBIDDEN', 'You do not have permission')),
  )
  renderSignedIn()
  expect(await screen.findByText('You do not have permission to do that')).toBeInTheDocument()
})

test('an unknown URL renders the 404 page', async () => {
  renderSignedIn('/no/such/page')
  expect(await screen.findByRole('heading', { name: 'Page not found' })).toBeInTheDocument()
  expect(screen.getByRole('link', { name: 'Back to home' })).toBeInTheDocument()
})

test('a user opening the board sees the 403 page, not a blank screen', async () => {
  renderSignedIn('/kanban')
  expect(await screen.findByRole('heading', { name: 'Access denied' })).toBeInTheDocument()
})

test('an expired session sends the visitor to login (401 flow)', async () => {
  mockNoSession()
  window.history.pushState({}, '', '/')
  render(<App />)
  expect(await screen.findByRole('heading', { name: /log in/i })).toBeInTheDocument()
})

test('the offline banner appears when the browser loses its connection', async () => {
  renderSignedIn()
  await screen.findByRole('heading', { name: /support ticket/i })
  expect(screen.queryByText(/you are offline/i)).not.toBeInTheDocument()
  vi.spyOn(navigator, 'onLine', 'get').mockReturnValue(false)
  window.dispatchEvent(new Event('offline'))
  expect(await screen.findByText(/you are offline/i)).toBeInTheDocument()
  vi.spyOn(navigator, 'onLine', 'get').mockReturnValue(true)
  window.dispatchEvent(new Event('online'))
  await waitFor(() => expect(screen.queryByText(/you are offline/i)).not.toBeInTheDocument())
})

test('the error boundary shows a recovery action instead of a blank screen', async () => {
  let shouldThrow = true
  function Flaky() {
    if (shouldThrow) throw new Error('render exploded')
    return <p>recovered content</p>
  }
  // React logs caught render errors; keep the test output clean.
  vi.spyOn(console, 'error').mockImplementation(() => undefined)
  render(
    <ErrorBoundary>
      <Flaky />
    </ErrorBoundary>,
  )
  expect(screen.getByRole('heading', { name: 'Something went wrong' })).toBeInTheDocument()
  expect(screen.getByRole('alert')).toHaveTextContent(/unexpected error/i)
  shouldThrow = false
  await userEvent.setup().click(screen.getByRole('button', { name: 'Try again' }))
  expect(screen.getByText('recovered content')).toBeInTheDocument()
})
