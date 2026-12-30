import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useState } from 'react'
import { RouterProvider, createBrowserRouter } from 'react-router-dom'

import { AppLayout } from '@/app/AppLayout'
import { AppShell } from '@/app/AppShell'
import { AuthProvider } from '@/features/auth/AuthProvider'
import { LoginPage } from '@/features/auth/LoginPage'
import { ProtectedRoute, RoleRoute } from '@/features/auth/ProtectedRoute'
import { RegisterPage } from '@/features/auth/RegisterPage'
import { KanbanPage } from '@/features/kanban/KanbanPage'
import { ThemeProvider } from '@/features/theme/ThemeProvider'
import { CreateTicketPage } from '@/features/tickets/CreateTicketPage'
import { TicketDetailPage } from '@/features/tickets/TicketDetailPage'

function createAppRouter() {
  return createBrowserRouter([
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
        defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } },
      }),
  )
  // Built per mount (not at module scope) so tests start from the current URL each time.
  const [router] = useState(createAppRouter)
  return (
    <ThemeProvider>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <RouterProvider router={router} />
        </AuthProvider>
      </QueryClientProvider>
    </ThemeProvider>
  )
}
