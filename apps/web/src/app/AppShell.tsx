import { Link } from 'react-router-dom'

import { buttonVariants } from '@/components/ui/button'
import { useHealth } from '@/features/health/useHealth'

export function AppShell() {
  const { data, isPending, isError } = useHealth()

  return (
    <main className="mx-auto flex min-h-screen max-w-xl flex-col justify-center gap-4 p-6">
      <h1 className="text-2xl font-semibold">Support Ticket Management</h1>
      <p role="status" className="text-sm text-neutral-600">
        {isPending && 'Checking API…'}
        {isError && 'API unreachable'}
        {data && `API ${data.status}`}
      </p>
      <Link to="/tickets/new" className={buttonVariants({ className: 'self-start' })}>
        New ticket
      </Link>
    </main>
  )
}
