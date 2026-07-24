import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useParams } from "react-router-dom";
import ErrorBanner from "../components/ErrorBanner.jsx";
import Navbar from "../components/Navbar.jsx";
import TicketDetailView from "../components/TicketDetailView.jsx";
import { fetchTicket, getApiErrorMessage } from "../services/api.js";

/**
 * Detail page for a single ticket.
 */
export default function TicketDetailPage() {
  const { ticketId } = useParams();
  const queryClient = useQueryClient();

  const ticketQuery = useQuery({
    queryKey: ["ticket", ticketId],
    queryFn: () => fetchTicket(ticketId),
    enabled: Boolean(ticketId),
  });

  function handleTicketChange(ticket) {
    queryClient.setQueryData(["ticket", ticketId], ticket);
    queryClient.invalidateQueries({ queryKey: ["tickets"] });
  }

  async function refreshTicket() {
    await queryClient.invalidateQueries({ queryKey: ["ticket", ticketId] });
  }

  return (
    <div className="min-h-screen">
      <Navbar />
      <main className="mx-auto max-w-3xl px-4 py-6 sm:px-6">
        {ticketQuery.isLoading ? (
          <div className="h-64 animate-pulse rounded-xl border border-ink-100 bg-white/70" />
        ) : null}

        {ticketQuery.isError ? (
          <ErrorBanner
            message={getApiErrorMessage(ticketQuery.error)}
            title="Could not load ticket"
          />
        ) : null}

        {ticketQuery.data ? (
          <TicketDetailView
            ticket={ticketQuery.data}
            onTicketChange={handleTicketChange}
            onRefresh={refreshTicket}
          />
        ) : null}
      </main>
    </div>
  );
}
