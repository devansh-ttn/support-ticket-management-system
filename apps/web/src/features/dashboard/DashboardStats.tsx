import { useTicketStats } from '@/features/tickets/hooks'
import {
  PRIORITIES,
  PRIORITY_LABELS,
  STATUSES,
  STATUS_LABELS,
  type TicketStats,
} from '@/features/tickets/types'

type BreakdownProps<T extends string> = {
  title: string
  keys: readonly T[]
  labels: Record<T, string>
  counts: Record<T, number>
  total: number
}

/** Bars are decorative (aria-hidden); the label and count are real text, so nothing is lost
 * for screen readers or in forced-colors mode. */
function Breakdown<T extends string>({ title, keys, labels, counts, total }: BreakdownProps<T>) {
  return (
    <section aria-label={title} className="rounded-lg border bg-card p-4 text-card-foreground">
      <h3 className="mb-3 text-sm font-medium">{title}</h3>
      <ul className="space-y-2">
        {keys.map((key) => (
          <li key={key} className="space-y-1">
            <div className="flex justify-between text-sm">
              <span>{labels[key]}</span>
              <span>
                {counts[key]} {counts[key] === 1 ? 'ticket' : 'tickets'}
              </span>
            </div>
            <div aria-hidden className="h-2 overflow-hidden rounded-full bg-muted">
              <div
                className="h-full rounded-full bg-primary"
                style={{ width: `${total ? (counts[key] / total) * 100 : 0}%` }}
              />
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}

function StatCards({ stats }: { stats: TicketStats }) {
  const cards = [
    { label: 'Total', value: stats.total },
    ...STATUSES.map((status) => ({ label: STATUS_LABELS[status], value: stats.byStatus[status] })),
  ]
  return (
    <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
      {cards.map(({ label, value }) => (
        <div key={label} className="rounded-lg border bg-card p-3 text-card-foreground">
          <dt className="text-sm text-muted-foreground">{label}</dt>
          <dd className="text-2xl font-semibold">{value}</dd>
        </div>
      ))}
    </dl>
  )
}

export function DashboardStats() {
  const { data, isPending, isError, refetch } = useTicketStats()

  return (
    <section aria-labelledby="stats-heading" className="space-y-3">
      <h2 id="stats-heading" className="text-lg font-medium">
        Overview
      </h2>
      {isPending && (
        <div role="status" aria-busy="true" aria-label="Loading statistics">
          <div className="h-20 animate-pulse rounded-lg bg-muted" />
        </div>
      )}
      {isError && (
        <div role="alert" className="space-y-2 rounded-lg border border-destructive p-4 text-sm">
          <p>Could not load statistics.</p>
          <button type="button" className="underline" onClick={() => void refetch()}>
            Retry
          </button>
        </div>
      )}
      {data && (
        <>
          <StatCards stats={data} />
          <div className="grid gap-3 md:grid-cols-2">
            <Breakdown
              title="By status"
              keys={STATUSES}
              labels={STATUS_LABELS}
              counts={data.byStatus}
              total={data.total}
            />
            <Breakdown
              title="By priority"
              keys={PRIORITIES}
              labels={PRIORITY_LABELS}
              counts={data.byPriority}
              total={data.total}
            />
          </div>
        </>
      )}
    </section>
  )
}
