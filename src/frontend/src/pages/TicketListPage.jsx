import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import ErrorBanner from "../components/ErrorBanner.jsx";
import FilterBar from "../components/FilterBar.jsx";
import Navbar from "../components/Navbar.jsx";
import TicketList from "../components/TicketList.jsx";
import { fetchTickets, getApiErrorMessage } from "../services/api.js";

const EMPTY_FILTERS = { search: "", status: "", priority: "" };
const PAGE_LIMIT = 50;
const SEARCH_DEBOUNCE_MS = 300;

/**
 * List page: filters + ticket results.
 */
export default function TicketListPage() {
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [debouncedSearch, setDebouncedSearch] = useState("");

  useEffect(() => {
    const handle = window.setTimeout(() => {
      setDebouncedSearch(filters.search.trim());
    }, SEARCH_DEBOUNCE_MS);
    return () => window.clearTimeout(handle);
  }, [filters.search]);

  const queryParams = useMemo(
    () => ({
      search: debouncedSearch || undefined,
      status: filters.status || undefined,
      priority: filters.priority || undefined,
      limit: PAGE_LIMIT,
    }),
    [debouncedSearch, filters.status, filters.priority],
  );

  const ticketsQuery = useQuery({
    queryKey: ["tickets", queryParams],
    queryFn: () => fetchTickets(queryParams),
  });

  const tickets = ticketsQuery.data?.items ?? [];
  const total = ticketsQuery.data?.total ?? 0;
  const shownLabel =
    total <= tickets.length
      ? `${total} ticket${total === 1 ? "" : "s"}`
      : `Showing ${tickets.length} of ${total} tickets`;

  return (
    <div className="min-h-screen">
      <Navbar />
      <main className="mx-auto max-w-6xl space-y-5 px-4 py-6 sm:px-6">
        <div className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <h1 className="font-display text-2xl font-semibold tracking-tight text-ink-950">
              Tickets
            </h1>
            <p className="mt-1 text-sm text-ink-500">
              {ticketsQuery.isLoading ? "Loading…" : shownLabel}
            </p>
          </div>
        </div>

        <FilterBar
          filters={filters}
          onChange={setFilters}
          onClear={() => setFilters(EMPTY_FILTERS)}
        />

        {ticketsQuery.isError ? (
          <ErrorBanner
            message={getApiErrorMessage(ticketsQuery.error)}
            title="Could not load tickets"
          />
        ) : (
          <TicketList
            tickets={tickets}
            loading={ticketsQuery.isLoading}
            emptyMessage="No tickets match these filters."
          />
        )}
      </main>
    </div>
  );
}
