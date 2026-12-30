import { Link, useSearchParams } from 'react-router-dom'

import { Button } from '@/components/ui/button'
import { paramsFromUrl, paramsToUrl } from '@/features/tickets/list-params'
import { useExportTickets, useTickets } from '@/features/tickets/hooks'
import {
  PRIORITIES,
  PRIORITY_LABELS,
  STATUSES,
  STATUS_LABELS,
  type Ticket,
  type TicketListParams,
} from '@/features/tickets/types'
import { cn } from '@/lib/utils'

function formatDate(iso: string) {
  return new Date(iso).toLocaleDateString()
}

function commentLabel(count: number) {
  return `${count} ${count === 1 ? 'comment' : 'comments'}`
}

function toggle<T>(values: T[], value: T): T[] {
  return values.includes(value) ? values.filter((v) => v !== value) : [...values, value]
}

type ChipGroupProps<T extends string> = {
  label: string
  options: readonly T[]
  labels: Record<T, string>
  selected: T[]
  onToggle: (value: T) => void
}

function ChipGroup<T extends string>({
  label,
  options,
  labels,
  selected,
  onToggle,
}: ChipGroupProps<T>) {
  return (
    <div role="group" aria-label={label} className="flex flex-wrap items-center gap-1.5">
      <span className="text-sm text-muted-foreground">{label}</span>
      {options.map((option) => (
        <Button
          key={option}
          size="sm"
          variant={selected.includes(option) ? 'default' : 'outline'}
          aria-pressed={selected.includes(option)}
          onClick={() => onToggle(option)}
        >
          {labels[option]}
        </Button>
      ))}
    </div>
  )
}

function Skeleton() {
  return (
    <div role="status" aria-busy="true" aria-label="Loading tickets" className="space-y-2">
      {Array.from({ length: 5 }, (_, i) => (
        <div key={i} className="h-10 animate-pulse rounded-md bg-muted" />
      ))}
    </div>
  )
}

function TicketTable({ tickets }: { tickets: Ticket[] }) {
  return (
    <table className="hidden w-full text-left text-sm md:table">
      <thead className="text-muted-foreground">
        <tr>
          <th className="py-2 pr-3 font-medium">Title</th>
          <th className="px-3 py-2 font-medium">Status</th>
          <th className="px-3 py-2 font-medium">Priority</th>
          <th className="px-3 py-2 font-medium">Comments</th>
          <th className="px-3 py-2 font-medium">Created</th>
        </tr>
      </thead>
      <tbody>
        {tickets.map((ticket) => (
          <tr key={ticket.id} className="border-t">
            <td className="py-2 pr-3">
              <Link to={`/tickets/${ticket.id}`} className="font-medium text-primary underline">
                {ticket.title}
              </Link>
            </td>
            <td className="px-3 py-2">{STATUS_LABELS[ticket.status]}</td>
            <td className="px-3 py-2">{PRIORITY_LABELS[ticket.priority]}</td>
            <td className="px-3 py-2">{ticket.commentCount}</td>
            <td className="px-3 py-2">{formatDate(ticket.createdAt)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function TicketCards({ tickets }: { tickets: Ticket[] }) {
  return (
    <ul aria-label="Tickets" className="space-y-2 md:hidden">
      {tickets.map((ticket) => (
        <li key={ticket.id} className="rounded-lg border p-3">
          <Link to={`/tickets/${ticket.id}`} className="font-medium text-primary underline">
            {ticket.title}
          </Link>
          <p className="mt-1 text-sm text-muted-foreground">
            {STATUS_LABELS[ticket.status]} · {PRIORITY_LABELS[ticket.priority]} ·{' '}
            {formatDate(ticket.createdAt)} · {commentLabel(ticket.commentCount)}
          </p>
        </li>
      ))}
    </ul>
  )
}

export function TicketList() {
  const [searchParams, setSearchParams] = useSearchParams()
  const params = paramsFromUrl(searchParams)
  const { data, isPending, isError, isPlaceholderData, refetch } = useTickets(params)

  // Filters and paging are history entries (back/forward works); a filter change resets to page 1.
  function update(changes: Partial<TicketListParams>) {
    const resetPage = Object.keys(changes).some((key) => key !== 'page')
    setSearchParams(paramsToUrl({ ...params, ...(resetPage ? { page: 1 } : {}), ...changes }))
  }

  const exportCsv = useExportTickets()

  const filtered = Boolean(params.search || params.status.length || params.priority.length)

  return (
    <section aria-label="Tickets" className="space-y-4">
      <div className="flex flex-col gap-2">
        <div className="flex items-center justify-end gap-2">
          <Button
            size="sm"
            variant="outline"
            disabled={exportCsv.isPending}
            onClick={() => exportCsv.mutate(params)}
          >
            {exportCsv.isPending ? 'Exporting…' : 'Export CSV'}
          </Button>
        </div>
        {exportCsv.isError && (
          <p role="alert" className="text-sm text-destructive">
            Could not export tickets. Please try again.
          </p>
        )}
        <ChipGroup
          label="Status"
          options={STATUSES}
          labels={STATUS_LABELS}
          selected={params.status}
          onToggle={(value) => update({ status: toggle(params.status, value) })}
        />
        <ChipGroup
          label="Priority"
          options={PRIORITIES}
          labels={PRIORITY_LABELS}
          selected={params.priority}
          onToggle={(value) => update({ priority: toggle(params.priority, value) })}
        />
      </div>

      {isPending && <Skeleton />}
      {isError && (
        <div role="alert" className="space-y-2 rounded-lg border border-destructive p-4 text-sm">
          <p>Could not load tickets. Please try again.</p>
          <Button size="sm" variant="outline" onClick={() => void refetch()}>
            Retry
          </Button>
        </div>
      )}
      {data && data.items.length === 0 && (
        <div className="rounded-lg border p-6 text-center text-sm text-muted-foreground">
          <p>{filtered ? 'No tickets match your search or filters.' : 'No tickets yet.'}</p>
          {filtered && (
            <Button
              size="sm"
              variant="outline"
              className="mt-3"
              onClick={() => setSearchParams(new URLSearchParams())}
            >
              Clear filters
            </Button>
          )}
        </div>
      )}
      {data && data.items.length > 0 && (
        <div className={cn(isPlaceholderData && 'opacity-60')} aria-busy={isPlaceholderData}>
          <TicketTable tickets={data.items} />
          <TicketCards tickets={data.items} />
        </div>
      )}
      {data && data.meta.totalPages > 0 && (
        <nav aria-label="Pagination" className="flex items-center justify-between text-sm">
          <Button
            size="sm"
            variant="outline"
            disabled={data.meta.page <= 1}
            onClick={() => update({ page: params.page - 1 })}
          >
            Previous
          </Button>
          <span>
            Page {data.meta.page} of {data.meta.totalPages} ({data.meta.total} tickets)
          </span>
          <Button
            size="sm"
            variant="outline"
            disabled={data.meta.page >= data.meta.totalPages}
            onClick={() => update({ page: params.page + 1 })}
          >
            Next
          </Button>
        </nav>
      )}
    </section>
  )
}
