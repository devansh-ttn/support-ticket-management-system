import { Search } from "lucide-react";
import { PRIORITIES, STATUSES } from "../constants/tickets.js";

/**
 * Keyword search plus status/priority filters.
 * @param {{
 *   filters: {search: string, status: string, priority: string},
 *   onChange: (next: {search: string, status: string, priority: string}) => void,
 *   onClear: () => void,
 * }} props
 */
export default function FilterBar({ filters, onChange, onClear }) {
  function update(field, value) {
    onChange({ ...filters, [field]: value });
  }

  return (
    <section className="rounded-xl border border-ink-200/80 bg-white p-4 shadow-panel">
      <div className="grid gap-3 md:grid-cols-[1fr_10rem_10rem_auto]">
        <label className="relative block">
          <span className="sr-only">Search tickets</span>
          <Search
            size={16}
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-400"
            aria-hidden
          />
          <input
            type="search"
            value={filters.search}
            onChange={(event) => update("search", event.target.value)}
            placeholder="Search title or description…"
            className="w-full rounded-lg border border-ink-200 bg-ink-50/40 py-2.5 pl-9 pr-3 text-sm outline-none ring-accent-500 focus:bg-white focus:ring-2"
          />
        </label>

        <label className="block">
          <span className="sr-only">Status</span>
          <select
            value={filters.status}
            onChange={(event) => update("status", event.target.value)}
            className="w-full rounded-lg border border-ink-200 bg-white px-3 py-2.5 text-sm outline-none ring-accent-500 focus:ring-2"
          >
            <option value="">All statuses</option>
            {STATUSES.map((status) => (
              <option key={status} value={status}>
                {status.replaceAll("_", " ")}
              </option>
            ))}
          </select>
        </label>

        <label className="block">
          <span className="sr-only">Priority</span>
          <select
            value={filters.priority}
            onChange={(event) => update("priority", event.target.value)}
            className="w-full rounded-lg border border-ink-200 bg-white px-3 py-2.5 text-sm outline-none ring-accent-500 focus:ring-2"
          >
            <option value="">All priorities</option>
            {PRIORITIES.map((priority) => (
              <option key={priority} value={priority}>
                {priority}
              </option>
            ))}
          </select>
        </label>

        <button
          type="button"
          onClick={onClear}
          className="rounded-lg border border-ink-200 px-4 py-2.5 text-sm font-semibold text-ink-700 transition hover:bg-ink-50"
        >
          Clear
        </button>
      </div>
    </section>
  );
}
