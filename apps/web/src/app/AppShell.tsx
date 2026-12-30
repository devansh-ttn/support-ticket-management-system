import { Link } from 'react-router-dom'

import { buttonVariants } from '@/components/ui/button'
import { DashboardStats } from '@/features/dashboard/DashboardStats'
import { useHealth } from '@/features/health/useHealth'
import { TicketList } from '@/features/tickets/TicketList'

export function AppShell() {
  const { data, isPending, isError } = useHealth()

  return (
    <main className="mx-auto flex w-full max-w-5xl flex-col gap-4 p-4 md:p-6">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">Support Ticket Management</h1>
        <Link to="/tickets/new" className={buttonVariants()}>
          New ticket
        </Link>
      </div>
      <p role="status" className="text-sm text-muted-foreground">
        {isPending && 'Checking API…'}
        {isError && 'API unreachable'}
        {data && `API ${data.status}`}
      </p>
      <DashboardStats />
      <TicketList />
    </main>
  )
}
