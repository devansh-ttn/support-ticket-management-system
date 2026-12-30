import { Navigate, Outlet, useLocation } from 'react-router-dom'

import { ForbiddenPage } from '@/app/StatusPages'
import { useAuth } from '@/features/auth/auth-context'
import type { Role } from '@/features/auth/types'

/** Gate for signed-in users. Remembers where the visitor was heading so login can return there. */
export function ProtectedRoute() {
  const { status } = useAuth()
  const location = useLocation()

  if (status === 'loading') {
    return (
      <p role="status" className="p-6 text-sm text-muted-foreground">
        Loading…
      </p>
    )
  }
  if (status === 'unauthenticated') {
    const from = `${location.pathname}${location.search}${location.hash}`
    return <Navigate to="/login" replace state={{ from }} />
  }
  return <Outlet />
}

/** Nest inside `ProtectedRoute`. UI convenience only: the API enforces roles itself. */
export function RoleRoute({ roles }: { roles: readonly Role[] }) {
  const { user } = useAuth()
  if (!user || !roles.includes(user.role)) return <ForbiddenPage />
  return <Outlet />
}
