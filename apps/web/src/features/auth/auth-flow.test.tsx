import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http } from 'msw'
import { axe } from 'vitest-axe'
import { expect, test } from 'vitest'

import { App } from '@/app/App'
import {
  fail,
  mockExistingSession,
  mockNoSession,
  ok,
  testUser,
  tokenResponse,
} from '@/test/auth-mocks'
import { server } from '@/test/server'

function renderAt(path: string) {
  window.history.pushState({}, '', path)
  return render(<App />)
}

async function fillLogin(email = 'test.person@example.com', password = 'Passw0rdOK') {
  const user = userEvent.setup()
  await user.type(await screen.findByLabelText('Email'), email)
  await user.type(screen.getByLabelText('Password'), password)
  await user.click(screen.getByRole('button', { name: 'Log in' }))
}

test('visitors without a session are sent to the login page', async () => {
  mockNoSession()
  renderAt('/')
  expect(await screen.findByRole('heading', { name: 'Log in' })).toBeInTheDocument()
  expect(window.location.pathname).toBe('/login')
})

test('a reload restores the session from the refresh cookie', async () => {
  mockExistingSession()
  renderAt('/')
  expect(await screen.findByText('Test Person')).toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Log out' })).toBeInTheDocument()
})

test('login signs in and returns to the page the visitor was heading to', async () => {
  mockNoSession()
  server.use(
    http.post('*/api/v1/auth/login', async ({ request }) => {
      expect(await request.json()).toEqual({
        email: 'test.person@example.com',
        password: 'Passw0rdOK',
      })
      return ok(tokenResponse())
    }),
  )
  renderAt('/?from=deep-link')
  await fillLogin()
  expect(await screen.findByRole('button', { name: 'Log out' })).toBeInTheDocument()
  expect(window.location.pathname).toBe('/')
  expect(window.location.search).toBe('?from=deep-link')
})

test('a rejected login shows one generic inline error and stays on the page', async () => {
  mockNoSession()
  server.use(
    http.post('*/api/v1/auth/login', () =>
      fail(401, 'INVALID_CREDENTIALS', 'Invalid email or password'),
    ),
  )
  renderAt('/login')
  await fillLogin()
  expect(await screen.findByRole('alert')).toHaveTextContent('Invalid email or password')
  expect(screen.getByRole('heading', { name: 'Log in' })).toBeInTheDocument()
})

test('login shows a rate-limit message on 429', async () => {
  mockNoSession()
  server.use(http.post('*/api/v1/auth/login', () => fail(429, 'RATE_LIMITED', 'Too many requests')))
  renderAt('/login')
  await fillLogin()
  expect(await screen.findByRole('alert')).toHaveTextContent(/too many attempts/i)
})

test('login validates fields before calling the API', async () => {
  mockNoSession()
  let called = false
  server.use(
    http.post('*/api/v1/auth/login', () => {
      called = true
      return ok(tokenResponse())
    }),
  )
  renderAt('/login')
  const user = userEvent.setup()
  await user.type(await screen.findByLabelText('Email'), 'not-an-email')
  await user.click(screen.getByRole('button', { name: 'Log in' }))
  expect(await screen.findByText('Enter a valid email address')).toBeInTheDocument()
  expect(screen.getByText('Password is required')).toBeInTheDocument()
  expect(screen.getByLabelText('Email')).toBeInvalid()
  expect(called).toBe(false)
})

test('register creates the account, signs in and lands in the app', async () => {
  mockNoSession()
  let registered: unknown
  server.use(
    http.post('*/api/v1/auth/register', async ({ request }) => {
      registered = await request.json()
      return ok(testUser, 201)
    }),
    http.post('*/api/v1/auth/login', () => ok(tokenResponse())),
  )
  renderAt('/register')
  const user = userEvent.setup()
  await user.type(await screen.findByLabelText('Name'), 'Test Person')
  await user.type(screen.getByLabelText('Email'), 'test.person@example.com')
  await user.type(screen.getByLabelText('Password'), 'Passw0rdOK')
  await user.click(screen.getByRole('button', { name: 'Create account' }))

  expect(await screen.findByRole('button', { name: 'Log out' })).toBeInTheDocument()
  expect(registered).toEqual({
    name: 'Test Person',
    email: 'test.person@example.com',
    password: 'Passw0rdOK',
  })
})

test('register shows a duplicate email on the email field', async () => {
  mockNoSession()
  server.use(
    http.post('*/api/v1/auth/register', () =>
      fail(409, 'EMAIL_ALREADY_REGISTERED', 'An account with this email already exists'),
    ),
  )
  renderAt('/register')
  const user = userEvent.setup()
  await user.type(await screen.findByLabelText('Name'), 'Test Person')
  await user.type(screen.getByLabelText('Email'), 'taken@example.com')
  await user.type(screen.getByLabelText('Password'), 'Passw0rdOK')
  await user.click(screen.getByRole('button', { name: 'Create account' }))

  expect(await screen.findByText('An account with this email already exists')).toBeInTheDocument()
  expect(screen.getByLabelText('Email')).toBeInvalid()
})

test('register maps server validation errors onto fields', async () => {
  mockNoSession()
  server.use(
    http.post('*/api/v1/auth/register', () =>
      fail(422, 'VALIDATION_ERROR', 'Request validation failed', [
        { field: 'password', message: 'Password is too weak' },
      ]),
    ),
  )
  renderAt('/register')
  const user = userEvent.setup()
  await user.type(await screen.findByLabelText('Name'), 'Test Person')
  await user.type(screen.getByLabelText('Email'), 'test.person@example.com')
  await user.type(screen.getByLabelText('Password'), 'Passw0rdOK')
  await user.click(screen.getByRole('button', { name: 'Create account' }))
  expect(await screen.findByText('Password is too weak')).toBeInTheDocument()
})

test.each([
  ['name', 'A', 'Name must be at least 2 characters'],
  ['password', 'short1', 'Password must be at least 8 characters'],
  ['password', 'onlyletters', 'Password must contain at least one letter and one digit'],
  ['password', '12345678', 'Password must contain at least one letter and one digit'],
])('register validates %s=%j client-side', async (field, value, message) => {
  mockNoSession()
  renderAt('/register')
  const user = userEvent.setup()
  const values = { name: 'Test Person', email: 'a@example.com', password: 'Passw0rdOK' }
  Object.assign(values, { [field]: value })
  await user.type(await screen.findByLabelText('Name'), values.name)
  await user.type(screen.getByLabelText('Email'), values.email)
  await user.type(screen.getByLabelText('Password'), values.password)
  await user.click(screen.getByRole('button', { name: 'Create account' }))
  expect(await screen.findByText(message)).toBeInTheDocument()
})

test('logout calls the API, clears the session and returns to login', async () => {
  mockExistingSession()
  let loggedOut = false
  server.use(
    http.post('*/api/v1/auth/logout', ({ request }) => {
      loggedOut = request.headers.get('X-Requested-With') !== null
      return ok({ message: 'Logged out' })
    }),
  )
  renderAt('/')
  const user = userEvent.setup()
  await user.click(await screen.findByRole('button', { name: 'Log out' }))
  expect(await screen.findByRole('heading', { name: 'Log in' })).toBeInTheDocument()
  expect(loggedOut).toBe(true)
})

test('logout still ends the local session when the API call fails', async () => {
  mockExistingSession()
  server.use(http.post('*/api/v1/auth/logout', () => fail(500, 'INTERNAL_ERROR', 'boom')))
  renderAt('/')
  const user = userEvent.setup()
  await user.click(await screen.findByRole('button', { name: 'Log out' }))
  expect(await screen.findByRole('heading', { name: 'Log in' })).toBeInTheDocument()
})

test('an expired session mid-use sends the user back to login', async () => {
  // The cookie works once (session restore), then expires: the refresh after a 401 fails.
  let refreshCalls = 0
  server.use(
    http.post('*/api/v1/auth/refresh', () => {
      refreshCalls += 1
      return refreshCalls === 1
        ? ok(tokenResponse())
        : fail(401, 'UNAUTHENTICATED', 'Authentication required')
    }),
    http.get('*/api/v1/health', () => fail(401, 'UNAUTHENTICATED', 'Authentication required')),
  )
  renderAt('/')
  expect(await screen.findByRole('heading', { name: 'Log in' })).toBeInTheDocument()
  expect(window.location.pathname).toBe('/login')
  expect(refreshCalls).toBe(2)
})

test('signed-in users visiting /login are redirected into the app', async () => {
  mockExistingSession()
  renderAt('/login')
  expect(await screen.findByRole('button', { name: 'Log out' })).toBeInTheDocument()
  expect(window.location.pathname).toBe('/')
})

test.each(['/login', '/register'])('%s has no detectable accessibility violations', async (path) => {
  mockNoSession()
  const { container } = renderAt(path)
  await screen.findByRole('button')
  expect(await axe(container)).toHaveNoViolations()
})
