import { MutationCache, QueryCache, QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useState } from 'react'
import { RouterProvider, createBrowserRouter } from 'react-router-dom'

import { AppLayout } from '@/app/AppLayout'
import { AppShell } from '@/app/AppShell'
import { ErrorBoundary, RouteErrorFallback } from '@/app/ErrorBoundary'
import { OfflineBanner } from '@/app/OfflineBanner'
import { NotFoundPage } from '@/app/StatusPages'
import { AuthProvider } from '@/features/auth/AuthProvider'
import { LoginPage } from '@/features/auth/LoginPage'
import { ProtectedRoute, RoleRoute } from '@/features/auth/ProtectedRoute'
import { RegisterPage } from '@/features/auth/RegisterPage'
import { KanbanPage } from '@/features/kanban/KanbanPage'
import { Toaster } from '@/components/ui/sonner'
import { ThemeProvider } from '@/features/theme/ThemeProvider'
import { CreateTicketPage } from '@/features/tickets/CreateTicketPage'
import { TicketDetailPage } from '@/features/tickets/TicketDetailPage'
import { notifyApiError } from '@/lib/errors'

function createAppRouter() {
  return createBrowserRouter([
    {
      errorElement: <RouteErrorFallback />,
      children: [
        { path: '/login', element: <LoginPage /> },
        { path: '/register', element: <RegisterPage /> },
        {
          element: <ProtectedRoute />,
          children: [
            {
              element: <AppLayout />,
              children: [
                { path: '/', element: <AppShell /> },
                {
                  element: <RoleRoute roles={['agent', 'admin']} />,
                  children: [{ path: '/kanban', element: <KanbanPage /> }],
                },
                { path: '/tickets/new', element: <CreateTicketPage /> },
                { path: '/tickets/:id', element: <TicketDetailPage /> },
                { path: '*', element: <NotFoundPage /> },
              ],
            },
          ],
        },
      ],
    },
  ])
}

export function App() {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        // Global fallback toast for network/5xx failures (and 403 on loads); screens still
        // show their own inline messages for errors they can explain.
        queryCache: new QueryCache({
          onError: (error) => notifyApiError(error, { forbidden: true }),
        }),
        mutationCache: new MutationCache({ onError: (error) => notifyApiError(error) }),
        defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } },
      }),
  )
  // Built per mount (not at module scope) so tests start from the current URL each time.
  const [router] = useState(createAppRouter)
  return (
    <ThemeProvider>
      <ErrorBoundary>
        <QueryClientProvider client={queryClient}>
          <AuthProvider>
            <OfflineBanner />
            <RouterProvider router={router} />
            <Toaster />
          </AuthProvider>
        </QueryClientProvider>
      </ErrorBoundary>
    </ThemeProvider>
  )
}
