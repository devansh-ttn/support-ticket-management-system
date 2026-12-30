import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { expect, test } from 'vitest'

import { AuthContext, type AuthContextValue } from '@/features/auth/auth-context'
import { ProtectedRoute, RoleRoute } from '@/features/auth/ProtectedRoute'
import type { Role } from '@/features/auth/types'
import { testUser } from '@/test/auth-mocks'

function renderAt(path: string, value: Partial<AuthContextValue>) {
  const context: AuthContextValue = {
    status: 'unauthenticated',
    user: null,
    login: async () => {},
    register: async () => {},
    logout: async () => {},
    ...value,
  }
  return render(
    <AuthContext.Provider value={context}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/login" element={<p>login page</p>} />
          <Route element={<ProtectedRoute />}>
            <Route path="/" element={<p>home</p>} />
            <Route element={<RoleRoute roles={['agent', 'admin']} />}>
              <Route path="/staff" element={<p>staff area</p>} />
            </Route>
          </Route>
        </Routes>
      </MemoryRouter>
    </AuthContext.Provider>,
  )
}

const signedIn = (role: Role): Partial<AuthContextValue> => ({
  status: 'authenticated',
  user: { ...testUser, role },
})

test('shows a loading state while the session is being restored', () => {
  renderAt('/', { status: 'loading' })
  expect(screen.getByRole('status')).toHaveTextContent(/loading/i)
  expect(screen.queryByText('login page')).not.toBeInTheDocument()
})

test('redirects visitors without a session to the login page', () => {
  renderAt('/', {})
  expect(screen.getByText('login page')).toBeInTheDocument()
})

test('renders the page for signed-in users', () => {
  renderAt('/', signedIn('user'))
  expect(screen.getByText('home')).toBeInTheDocument()
})

test.each([
  ['agent', true],
  ['admin', true],
  ['user', false],
] as const)('RoleRoute for %s allowed=%s', (role, allowed) => {
  renderAt('/staff', signedIn(role))
  if (allowed) expect(screen.getByText('staff area')).toBeInTheDocument()
  else expect(screen.getByRole('heading', { name: 'Access denied' })).toBeInTheDocument()
})
