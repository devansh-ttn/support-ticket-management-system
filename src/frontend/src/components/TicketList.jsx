import { Link } from "react-router-dom";
import { formatTimestamp } from "../constants/tickets.js";
import { PriorityBadge, StatusBadge } from "./Badges.jsx";

/**
 * Responsive ticket list with status/priority badges.
 * @param {{
 *   tickets: Array<Record<string, any>>,
 *   loading?: boolean,
 *   emptyMessage?: string,
 * }} props
 */
export default function TicketList({ tickets, loading = false, emptyMessage = "No tickets found." }) {
  if (loading) {
    return (
      <div className="space-y-3" aria-busy="true" aria-live="polite">
        {[1, 2, 3].map((key) => (
          <div
            key={key}
            className="h-20 animate-pulse rounded-xl border border-ink-100 bg-white/70"
          />
        ))}
      </div>
    );
  }

  if (!tickets.length) {
    return (
      <div className="rounded-xl border border-dashed border-ink-300 bg-white/60 px-6 py-14 text-center">
        <p className="text-sm font-medium text-ink-600">{emptyMessage}</p>
      </div>
    );
  }

  return (
    <ul className="space-y-3">
      {tickets.map((ticket) => (
        <li key={ticket.id}>
          <Link
            to={`/tickets/${ticket.id}`}
            className="block rounded-xl border border-ink-200/80 bg-white p-4 shadow-panel transition hover:border-accent-300 hover:shadow-md"
          >
            <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
              <div className="min-w-0 space-y-1">
                <h2 className="truncate text-base font-semibold text-ink-950">{ticket.title}</h2>
                <p className="line-clamp-2 text-sm text-ink-500">{ticket.description}</p>
                <p className="text-xs text-ink-400">
                  Assignee: {ticket.assigned_to?.name ?? "Unassigned"} · Updated{" "}
                  {formatTimestamp(ticket.updated_at)}
                </p>
              </div>
              <div className="flex shrink-0 flex-wrap gap-2">
                <StatusBadge status={ticket.status} />
                <PriorityBadge priority={ticket.priority} />
              </div>
            </div>
          </Link>
        </li>
      ))}
    </ul>
  );
}
