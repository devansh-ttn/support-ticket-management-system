import { useNavigate } from 'react-router-dom'

import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { useAuth } from '@/features/auth/auth-context'
import {
  useAssignTicket,
  useChangeStatus,
  useDeleteTicket,
  useTeam,
} from '@/features/tickets/hooks'
import {
  STATUS_LABELS,
  TERMINAL_STATUSES,
  type Ticket,
  type TicketStatus,
} from '@/features/tickets/types'
import { ApiError } from '@/lib/api'

const SELECT_CLASS =
  'h-8 w-full rounded-lg border border-input bg-transparent px-2.5 text-sm dark:bg-input/30'

function errorMessage(error: unknown, fallback: string): string {
  if (error instanceof ApiError && error.status === 400) {
    return 'That status change is not allowed. The ticket has been refreshed.'
  }
  if (error instanceof ApiError && error.status === 403) {
    return 'You do not have permission to do that.'
  }
  if (error instanceof ApiError && error.status === 409) {
    return 'This ticket is closed or cancelled and can no longer be changed.'
  }
  return fallback
}

/** Status, assignee and delete controls. The server enforces every rule; this only hides what
 * the caller cannot do. Users see nothing here. */
export function TicketControls({ ticket }: { ticket: Ticket }) {
  const { user } = useAuth()
  const navigate = useNavigate()
  const { data: team } = useTeam()
  const status = useChangeStatus(ticket.id)
  const assign = useAssignTicket(ticket.id)
  const remove = useDeleteTicket(ticket.id)

  if (!user || user.role === 'user') return null
  const terminal = TERMINAL_STATUSES.includes(ticket.status)
  const failure = status.error ?? assign.error ?? remove.error

  function onDelete() {
    if (!window.confirm('Delete this ticket and all its comments? This cannot be undone.')) return
    // The hook drops the cached ticket on success, which unmounts this component, so a
    // per-call `onSuccess` would never run. The promise still resolves; navigate from it.
    // Failures are surfaced through `remove.error`.
    remove.mutateAsync().then(
      () => void navigate('/'),
      () => undefined,
    )
  }

  return (
    <section aria-labelledby="controls-heading" className="space-y-4">
      <h2 id="controls-heading" className="text-lg font-medium">
        Manage ticket
      </h2>
      {terminal && (
        <p className="text-sm text-muted-foreground">
          This ticket is {STATUS_LABELS[ticket.status].toLowerCase()} and can no longer be edited.
        </p>
      )}
      <div className="grid gap-4 sm:grid-cols-2">
        {!terminal && (
          <div className="space-y-1.5">
            <Label htmlFor="ticket-status">Change status</Label>
            <select
              id="ticket-status"
              className={SELECT_CLASS}
              value=""
              disabled={status.isPending || ticket.allowedTransitions.length === 0}
              onChange={(event) => status.mutate(event.target.value as TicketStatus)}
            >
              <option value="" disabled>
                {STATUS_LABELS[ticket.status]} (current)
              </option>
              {ticket.allowedTransitions.map((next) => (
                <option key={next} value={next}>
                  {STATUS_LABELS[next]}
                </option>
              ))}
            </select>
          </div>
        )}
        {!terminal && (
          <div className="space-y-1.5">
            <Label htmlFor="ticket-assignee">Assignee</Label>
            <select
              id="ticket-assignee"
              className={SELECT_CLASS}
              value={ticket.assignedToId ?? ''}
              disabled={assign.isPending}
              onChange={(event) => assign.mutate(event.target.value || null)}
            >
              <option value="">Unassigned</option>
              {team?.map((member) => (
                <option key={member.id} value={member.id}>
                  {member.name}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>
      {failure && (
        <p role="alert" className="text-sm text-destructive">
          {errorMessage(failure, 'Something went wrong. Please try again.')}
        </p>
      )}
      {user.role === 'admin' && (
        <Button variant="destructive" onClick={onDelete} disabled={remove.isPending}>
          Delete ticket
        </Button>
      )}
    </section>
  )
}
