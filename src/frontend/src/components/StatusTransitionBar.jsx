import { useState } from "react";
import { getValidTransitions, STATUS_ACTIONS } from "../constants/tickets.js";
import { getApiErrorMessage, updateTicketStatus } from "../services/api.js";
import ErrorBanner from "./ErrorBanner.jsx";

/**
 * Action buttons for only valid status transitions.
 * @param {{
 *   ticketId: string,
 *   currentStatus: string,
 *   onTransitioned: (ticket: Record<string, any>) => void,
 *   onRejected?: () => Promise<void> | void,
 * }} props
 */
export default function StatusTransitionBar({
  ticketId,
  currentStatus,
  onTransitioned,
  onRejected,
}) {
  const targets = getValidTransitions(currentStatus);
  const [busyStatus, setBusyStatus] = useState("");
  const [error, setError] = useState("");

  async function handleTransition(nextStatus) {
    if (!targets.includes(nextStatus)) {
      setError(`"${nextStatus}" is not allowed from ${currentStatus}.`);
      return;
    }

    setBusyStatus(nextStatus);
    setError("");
    try {
      const updated = await updateTicketStatus(ticketId, nextStatus);
      onTransitioned(updated);
    } catch (err) {
      setError(getApiErrorMessage(err));
      if (onRejected) await onRejected();
    } finally {
      setBusyStatus("");
    }
  }

  if (!targets.length) {
    return (
      <section className="rounded-xl border border-ink-200 bg-ink-50/60 p-4">
        <h3 className="text-sm font-semibold text-ink-800">Status actions</h3>
        <p className="mt-1 text-sm text-ink-500">
          This ticket is in a terminal state ({currentStatus.replaceAll("_", " ")}). No further
          transitions are available.
        </p>
      </section>
    );
  }

  return (
    <section className="space-y-3 rounded-xl border border-ink-200 bg-white p-4 shadow-panel">
      <div>
        <h3 className="text-sm font-semibold text-ink-800">Status actions</h3>
        <p className="mt-0.5 text-sm text-ink-500">
          Only valid next states from <span className="font-medium">{currentStatus}</span> are shown.
        </p>
      </div>

      {error ? (
        <ErrorBanner
          message={error}
          title="Status change rejected"
          onDismiss={() => setError("")}
        />
      ) : null}

      <div className="flex flex-wrap gap-2">
        {targets.map((status) => {
          const action = STATUS_ACTIONS[status] ?? { label: status, tone: "neutral" };
          return (
            <button
              key={status}
              type="button"
              disabled={Boolean(busyStatus)}
              onClick={() => handleTransition(status)}
              className={buttonClass(action.tone)}
            >
              {busyStatus === status ? "Updating…" : action.label}
            </button>
          );
        })}
      </div>
    </section>
  );
}

/** @param {string} tone */
function buttonClass(tone) {
  const base =
    "rounded-lg px-3.5 py-2 text-sm font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2";
  if (tone === "primary") {
    return `${base} bg-blue-600 text-white hover:bg-blue-700 focus-visible:outline-blue-600`;
  }
  if (tone === "success") {
    return `${base} bg-green-600 text-white hover:bg-green-700 focus-visible:outline-green-600`;
  }
  if (tone === "danger") {
    return `${base} bg-red-600 text-white hover:bg-red-700 focus-visible:outline-red-600`;
  }
  return `${base} bg-ink-700 text-white hover:bg-ink-800 focus-visible:outline-ink-700`;
}
