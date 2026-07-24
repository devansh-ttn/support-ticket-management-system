import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, MessageSquare } from "lucide-react";
import { formatTimestamp, PRIORITIES } from "../constants/tickets.js";
import { useAuth } from "../context/AuthContext.jsx";
import {
  createComment,
  fetchUsers,
  getApiErrorMessage,
  updateTicket,
} from "../services/api.js";
import { PriorityBadge, StatusBadge } from "./Badges.jsx";
import ErrorBanner from "./ErrorBanner.jsx";
import StatusTransitionBar from "./StatusTransitionBar.jsx";

/**
 * Detailed ticket view with comments and status controls.
 * @param {{
 *   ticket: Record<string, any>,
 *   onTicketChange: (ticket: Record<string, any>) => void,
 *   onRefresh?: () => Promise<void> | void,
 * }} props
 */
export default function TicketDetailView({ ticket, onTicketChange, onRefresh }) {
  const { user, isAuthenticated } = useAuth();
  const canListUsers = user?.role === "ADMIN" || user?.role === "AGENT";

  const usersQuery = useQuery({
    queryKey: ["users"],
    queryFn: fetchUsers,
    enabled: canListUsers,
  });
  const users = usersQuery.data ?? [];

  const [editForm, setEditForm] = useState(() => formFromTicket(ticket));
  const [comment, setComment] = useState("");
  const [saving, setSaving] = useState(false);
  const [commenting, setCommenting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    setEditForm(formFromTicket(ticket));
  }, [ticket]);

  async function handleSave(event) {
    event.preventDefault();
    if (!editForm.title.trim() || !editForm.description.trim()) {
      setError("Title and description are required.");
      return;
    }

    setSaving(true);
    setError("");
    setSuccess("");
    try {
      const updated = await updateTicket(ticket.id, {
        title: editForm.title.trim(),
        description: editForm.description.trim(),
        priority: editForm.priority,
        assigned_to_id: editForm.assigned_to_id || null,
      });
      onTicketChange(updated);
      setSuccess("Ticket details saved.");
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  async function handleComment(event) {
    event.preventDefault();
    if (!comment.trim()) {
      setError("Comment message is required.");
      return;
    }
    if (!isAuthenticated) {
      setError("Sign in before commenting.");
      return;
    }

    setCommenting(true);
    setError("");
    setSuccess("");
    try {
      await createComment(ticket.id, { message: comment.trim() });
      setComment("");
      if (onRefresh) {
        await onRefresh();
      }
      setSuccess("Comment added.");
    } catch (err) {
      setError(getApiErrorMessage(err));
    } finally {
      setCommenting(false);
    }
  }

  const comments = ticket.comments ?? [];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/tickets"
          className="inline-flex items-center gap-2 text-sm font-semibold text-ink-600 transition hover:text-accent-700"
        >
          <ArrowLeft size={16} aria-hidden />
          Back to tickets
        </Link>
        <div className="flex flex-wrap gap-2">
          <StatusBadge status={ticket.status} />
          <PriorityBadge priority={ticket.priority} />
        </div>
      </div>

      {error ? <ErrorBanner message={error} onDismiss={() => setError("")} /> : null}
      {success ? (
        <p className="rounded-lg border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-900">
          {success}
        </p>
      ) : null}

      <section className="rounded-xl border border-ink-200 bg-white p-5 shadow-panel">
        <h1 className="font-display text-2xl font-semibold tracking-tight text-ink-950">
          {ticket.title}
        </h1>
        <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
          <MetaItem label="Assignee" value={ticket.assigned_to?.name ?? "Unassigned"} />
          <MetaItem label="Created by" value={ticket.created_by?.name ?? "—"} />
          <MetaItem label="Created" value={formatTimestamp(ticket.created_at)} />
          <MetaItem label="Updated" value={formatTimestamp(ticket.updated_at)} />
        </dl>
        <p className="mt-4 whitespace-pre-wrap text-sm leading-relaxed text-ink-700">
          {ticket.description}
        </p>
      </section>

      <StatusTransitionBar
        ticketId={ticket.id}
        currentStatus={ticket.status}
        onTransitioned={(updated) => {
          onTicketChange(updated);
          setSuccess(`Status updated to ${updated.status}.`);
          setError("");
        }}
        onRejected={async () => {
          if (onRefresh) await onRefresh();
        }}
      />

      <section className="rounded-xl border border-ink-200 bg-white p-5 shadow-panel">
        <h2 className="text-sm font-semibold text-ink-800">Edit details</h2>
        <form className="mt-4 space-y-4" onSubmit={handleSave}>
          <label className="block space-y-1.5">
            <span className="text-sm font-medium text-ink-700">Title</span>
            <input
              value={editForm.title}
              onChange={(event) => setEditForm((prev) => ({ ...prev, title: event.target.value }))}
              className="w-full rounded-lg border border-ink-200 px-3 py-2 text-sm outline-none ring-accent-500 focus:ring-2"
            />
          </label>
          <label className="block space-y-1.5">
            <span className="text-sm font-medium text-ink-700">Description</span>
            <textarea
              value={editForm.description}
              onChange={(event) =>
                setEditForm((prev) => ({ ...prev, description: event.target.value }))
              }
              rows={4}
              className="w-full rounded-lg border border-ink-200 px-3 py-2 text-sm outline-none ring-accent-500 focus:ring-2"
            />
          </label>
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="block space-y-1.5">
              <span className="text-sm font-medium text-ink-700">Priority</span>
              <select
                value={editForm.priority}
                onChange={(event) =>
                  setEditForm((prev) => ({ ...prev, priority: event.target.value }))
                }
                className="w-full rounded-lg border border-ink-200 px-3 py-2 text-sm outline-none ring-accent-500 focus:ring-2"
              >
                {PRIORITIES.map((priority) => (
                  <option key={priority} value={priority}>
                    {priority}
                  </option>
                ))}
              </select>
            </label>
            {canListUsers ? (
              <label className="block space-y-1.5">
                <span className="text-sm font-medium text-ink-700">Assignee</span>
                <select
                  value={editForm.assigned_to_id}
                  onChange={(event) =>
                    setEditForm((prev) => ({ ...prev, assigned_to_id: event.target.value }))
                  }
                  className="w-full rounded-lg border border-ink-200 px-3 py-2 text-sm outline-none ring-accent-500 focus:ring-2"
                >
                  <option value="">Unassigned</option>
                  {users.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.name}
                    </option>
                  ))}
                </select>
              </label>
            ) : null}
          </div>
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-accent-600 px-4 py-2 text-sm font-semibold text-white hover:bg-accent-700"
            >
              {saving ? "Saving…" : "Save changes"}
            </button>
          </div>
        </form>
      </section>

      <section className="rounded-xl border border-ink-200 bg-white p-5 shadow-panel">
        <div className="mb-4 flex items-center gap-2">
          <MessageSquare size={16} className="text-ink-500" aria-hidden />
          <h2 className="text-sm font-semibold text-ink-800">
            Comments ({comments.length})
          </h2>
        </div>

        {comments.length === 0 ? (
          <p className="mb-4 text-sm text-ink-500">No comments yet.</p>
        ) : (
          <ol className="mb-5 space-y-3">
            {comments.map((item) => (
              <li
                key={item.id}
                className="rounded-lg border border-ink-100 bg-ink-50/50 px-3.5 py-3"
              >
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <p className="text-sm font-semibold text-ink-800">
                    {item.created_by?.name ?? "Unknown"}
                  </p>
                  <time className="text-xs text-ink-400">
                    {formatTimestamp(item.created_at)}
                  </time>
                </div>
                <p className="mt-1 whitespace-pre-wrap text-sm text-ink-700">{item.message}</p>
              </li>
            ))}
          </ol>
        )}

        <form className="space-y-3" onSubmit={handleComment}>
          <label className="block space-y-1.5">
            <span className="text-sm font-medium text-ink-700">Add comment</span>
            <textarea
              value={comment}
              onChange={(event) => setComment(event.target.value)}
              rows={3}
              placeholder="Share an update…"
              className="w-full rounded-lg border border-ink-200 px-3 py-2 text-sm outline-none ring-accent-500 focus:ring-2"
            />
          </label>
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={commenting}
              className="rounded-lg border border-ink-200 bg-white px-4 py-2 text-sm font-semibold text-ink-800 hover:bg-ink-50"
            >
              {commenting ? "Posting…" : "Post comment"}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}

/** @param {Record<string, any>} ticket */
function formFromTicket(ticket) {
  return {
    title: ticket.title,
    description: ticket.description,
    priority: ticket.priority,
    assigned_to_id: ticket.assigned_to_id ?? "",
  };
}

/**
 * @param {{label: string, value: string}} props
 */
function MetaItem({ label, value }) {
  return (
    <div>
      <dt className="text-xs font-medium uppercase tracking-wide text-ink-400">{label}</dt>
      <dd className="mt-0.5 font-medium text-ink-800">{value}</dd>
    </div>
  );
}
