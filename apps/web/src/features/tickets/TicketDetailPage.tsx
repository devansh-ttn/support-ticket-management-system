import { Link, useParams } from 'react-router-dom'

import { CommentThread } from '@/features/tickets/CommentThread'
import { TicketControls } from '@/features/tickets/TicketControls'
import { useTeam, useTicket } from '@/features/tickets/hooks'
import { PRIORITY_LABELS, STATUS_LABELS } from '@/features/tickets/types'
import { ApiError } from '@/lib/api'

function formatDate(iso: string) {
  return new Date(iso).toLocaleString()
}

export function TicketDetailPage() {
  const { id = '' } = useParams()
  const { data: ticket, isPending, error } = useTicket(id)
  // Only needed to turn the assignee id into a name; the page works without it.
  const { data: team } = useTeam()

  if (isPending) {
    return (
      <p role="status" className="p-6 text-sm text-muted-foreground">
        Loading ticket…
      </p>
    )
  }
  if (error) {
    // 404 covers both missing and not-visible tickets, on purpose.
    const notFound = error instanceof ApiError && (error.status === 404 || error.status === 422)
    return (
      <main className="mx-auto w-full max-w-2xl space-y-3 p-6">
        <h1 className="text-2xl font-semibold">
          {notFound ? 'Ticket not found' : 'Something went wrong'}
        </h1>
        <p role="alert" className="text-sm text-muted-foreground">
          {notFound
            ? 'This ticket does not exist or you do not have access to it.'
            : 'Could not load the ticket. Please try again.'}
        </p>
        <Link to="/" className="text-sm text-primary underline">
          Back to home
        </Link>
      </main>
    )
  }

  const assignee = ticket.assignedToId
    ? (team?.find((member) => member.id === ticket.assignedToId)?.name ?? 'Assigned')
    : 'Unassigned'

  return (
    <main className="mx-auto w-full max-w-2xl space-y-6 p-6">
      <header className="space-y-1">
        <h1 className="text-2xl font-semibold">{ticket.title}</h1>
        <p className="text-sm text-muted-foreground">Created {formatDate(ticket.createdAt)}</p>
      </header>
      <dl className="grid grid-cols-2 gap-4 text-sm sm:grid-cols-3">
        <div>
          <dt className="text-muted-foreground">Status</dt>
          <dd>{STATUS_LABELS[ticket.status]}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Priority</dt>
          <dd>{PRIORITY_LABELS[ticket.priority]}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Assignee</dt>
          <dd>{assignee}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Comments</dt>
          <dd>{ticket.commentCount}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Last updated</dt>
          <dd>{formatDate(ticket.updatedAt)}</dd>
        </div>
      </dl>
      <section aria-labelledby="description-heading" className="space-y-1">
        <h2 id="description-heading" className="text-sm font-medium text-muted-foreground">
          Description
        </h2>
        <p className="whitespace-pre-wrap">{ticket.description}</p>
      </section>
      <TicketControls ticket={ticket} />
      <CommentThread ticketId={ticket.id} />
    </main>
  )
}
