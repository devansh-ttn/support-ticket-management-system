import {
  DndContext,
  KeyboardSensor,
  MouseSensor,
  TouchSensor,
  useDraggable,
  useDroppable,
  useSensor,
  useSensors,
  type Announcements,
  type DragEndEvent,
} from '@dnd-kit/core'
import { useState } from 'react'
import { Link } from 'react-router-dom'

import { buttonVariants } from '@/components/ui/button'
import { decideMove } from '@/features/kanban/moves'
import { useKanbanColumns, useMoveTicket } from '@/features/kanban/hooks'
import {
  PRIORITY_LABELS,
  STATUSES,
  STATUS_LABELS,
  type Ticket,
  type TicketStatus,
} from '@/features/tickets/types'
import { ApiError } from '@/lib/api'
import { cn } from '@/lib/utils'

const isStatus = (value: unknown): value is TicketStatus =>
  (STATUSES as readonly unknown[]).includes(value)

function moveErrorMessage(error: unknown): string {
  if (error instanceof ApiError && error.status === 400) {
    return 'That status change is not allowed. The board has been refreshed.'
  }
  if (error instanceof ApiError && error.status === 403) {
    return 'You do not have permission to move this ticket.'
  }
  return 'Could not move the ticket. It was put back.'
}

type CardProps = { ticket: Ticket; onMove: (ticket: Ticket, target: TicketStatus) => void }

function Card({ ticket, onMove }: CardProps) {
  // Terminal tickets (and anything with no allowed move) are not draggable.
  const draggable = ticket.allowedTransitions.length > 0
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({
    id: ticket.id,
    data: { ticket },
    disabled: !draggable,
  })
  return (
    <li
      ref={setNodeRef}
      className={cn(
        'space-y-2 rounded-lg border bg-card p-3 text-card-foreground',
        draggable && 'cursor-grab touch-manipulation',
        isDragging && 'opacity-50',
      )}
    >
      <div className="flex items-start gap-2">
        {draggable && (
          <button
            type="button"
            aria-label={`Drag ${ticket.title}`}
            className={cn(
              'mt-0.5 shrink-0 cursor-grab touch-none rounded px-1 text-muted-foreground',
              'outline-none focus-visible:ring-3 focus-visible:ring-ring/50',
            )}
            {...attributes}
            {...listeners}
          >
            ⠿
          </button>
        )}
        <Link
          to={`/tickets/${ticket.id}`}
          className={cn(
            'font-medium text-primary underline',
            'focus-visible:ring-3 focus-visible:ring-ring/50',
          )}
        >
          {ticket.title}
        </Link>
      </div>
      <p className="text-xs text-muted-foreground">{PRIORITY_LABELS[ticket.priority]} priority</p>
      {draggable && (
        <select
          aria-label={`Move ${ticket.title}`}
          className={cn(
            'h-7 w-full rounded-md border border-input bg-transparent px-1.5 text-xs',
            'dark:bg-input/30',
          )}
          value=""
          onChange={(event) => {
            if (isStatus(event.target.value)) onMove(ticket, event.target.value)
          }}
        >
          <option value="" disabled>
            Move to…
          </option>
          {ticket.allowedTransitions.map((next) => (
            <option key={next} value={next}>
              {STATUS_LABELS[next]}
            </option>
          ))}
        </select>
      )}
    </li>
  )
}

type ColumnProps = {
  status: TicketStatus
  tickets: Ticket[] | undefined
  total: number | undefined
  isError: boolean
  onMove: CardProps['onMove']
}

function Column({ status, tickets, total, isError, onMove }: ColumnProps) {
  const { setNodeRef, isOver } = useDroppable({ id: status })
  const headingId = `column-${status}`
  return (
    <section
      ref={setNodeRef}
      aria-labelledby={headingId}
      className={cn(
        'w-72 shrink-0 snap-start space-y-2 rounded-lg border bg-muted/40 p-3',
        isOver && 'ring-2 ring-ring',
      )}
    >
      <h2 id={headingId} className="text-sm font-medium">
        {STATUS_LABELS[status]} <span className="text-muted-foreground">({total ?? 0})</span>
      </h2>
      {isError && <p className="text-sm text-destructive">Could not load this column.</p>}
      <ul aria-labelledby={headingId} className="min-h-12 space-y-2">
        {tickets?.map((ticket) => <Card key={ticket.id} ticket={ticket} onMove={onMove} />)}
      </ul>
      {tickets && total !== undefined && total > tickets.length && (
        <p className="text-xs text-muted-foreground">
          Showing {tickets.length} of {total}. Use the list to see the rest.
        </p>
      )}
    </section>
  )
}

const announcements: Announcements = {
  onDragStart: ({ active }) =>
    `Picked up ticket ${String(active.data.current?.ticket?.title)}.`,
  onDragOver: ({ over }) =>
    isStatus(over?.id) ? `Over column ${STATUS_LABELS[over.id]}.` : 'Not over a column.',
  onDragEnd: ({ over }) =>
    isStatus(over?.id)
      ? `Dropped on column ${STATUS_LABELS[over.id]}.`
      : 'Dropped outside a column.',
  onDragCancel: () => 'Move cancelled.',
}

export function KanbanPage() {
  const { columns } = useKanbanColumns()
  const move = useMoveTicket()
  const [notice, setNotice] = useState<string | null>(null)
  // Touch needs a press delay so a swipe still scrolls the board (phase doc risk note).
  const sensors = useSensors(
    useSensor(MouseSensor, { activationConstraint: { distance: 5 } }),
    useSensor(TouchSensor, { activationConstraint: { delay: 250, tolerance: 8 } }),
    useSensor(KeyboardSensor),
  )

  function onMove(ticket: Ticket, target: TicketStatus) {
    setNotice(null)
    move.mutate({ ticket, target }, { onError: (error) => setNotice(moveErrorMessage(error)) })
  }

  function onDragEnd({ active, over }: DragEndEvent) {
    const ticket = active.data.current?.ticket as Ticket | undefined
    if (!ticket) return
    const decision = decideMove(ticket, isStatus(over?.id) ? over.id : null)
    if (decision.kind === 'move') onMove(ticket, decision.target)
    if (decision.kind === 'rejected') setNotice(decision.reason)
  }

  return (
    <main className="mx-auto flex w-full max-w-screen-2xl flex-col gap-4 p-4 md:p-6">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">Board</h1>
        <Link to="/tickets/new" className={buttonVariants()}>
          New ticket
        </Link>
      </div>
      {notice && (
        <div
          role="alert"
          className={cn(
            'flex items-start justify-between gap-3 rounded-lg border border-destructive',
            'p-3 text-sm',
          )}
        >
          <span>{notice}</span>
          <button type="button" className="underline" onClick={() => setNotice(null)}>
            Dismiss
          </button>
        </div>
      )}
      <DndContext sensors={sensors} accessibility={{ announcements }} onDragEnd={onDragEnd}>
        <div className="flex snap-x snap-mandatory gap-3 overflow-x-auto pb-3">
          {columns.map(({ status, query }) => (
            <Column
              key={status}
              status={status}
              tickets={query.data?.items}
              total={query.data?.meta.total}
              isError={query.isError}
              onMove={onMove}
            />
          ))}
        </div>
      </DndContext>
    </main>
  )
}
