import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import ErrorBanner from "../components/ErrorBanner.jsx";
import Navbar from "../components/Navbar.jsx";
import { PRIORITIES } from "../constants/tickets.js";
import { useAuth } from "../context/AuthContext.jsx";
import { createTicket, fetchUsers, getApiErrorMessage } from "../services/api.js";

/**
 * Dedicated create-ticket page (`/tickets/create`).
 */
export default function CreateTicketPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const canListUsers = user?.role === "ADMIN" || user?.role === "AGENT";

  const usersQuery = useQuery({
    queryKey: ["users"],
    queryFn: fetchUsers,
    enabled: canListUsers,
  });

  const [form, setForm] = useState({
    title: "",
    description: "",
    priority: "MEDIUM",
    assigned_to_id: "",
  });
  const [fieldErrors, setFieldErrors] = useState({});
  const [apiError, setApiError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const users = usersQuery.data ?? [];

  function update(field, value) {
    setForm((prev) => ({ ...prev, [field]: value }));
    setFieldErrors((prev) => ({ ...prev, [field]: "" }));
  }

  function validate() {
    /** @type {Record<string, string>} */
    const next = {};
    if (!form.title.trim()) next.title = "Title is required.";
    if (!form.description.trim()) next.description = "Description is required.";
    setFieldErrors(next);
    return Object.keys(next).length === 0;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!validate()) return;

    setSubmitting(true);
    setApiError("");
    try {
      const ticket = await createTicket({
        title: form.title.trim(),
        description: form.description.trim(),
        priority: form.priority,
        assigned_to_id: form.assigned_to_id || null,
      });
      navigate(`/tickets/${ticket.id}`);
    } catch (err) {
      setApiError(getApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen">
      <Navbar />
      <main className="mx-auto max-w-xl space-y-5 px-4 py-6 sm:px-6">
        <Link
          to="/tickets"
          className="inline-flex items-center gap-2 text-sm font-semibold text-ink-600 hover:text-accent-700"
        >
          <ArrowLeft size={16} aria-hidden />
          Back to tickets
        </Link>

        <section className="rounded-xl border border-ink-200 bg-white p-5 shadow-panel sm:p-6">
          <h1 className="font-display text-2xl font-semibold text-ink-950">Create ticket</h1>
          <p className="mt-1 text-sm text-ink-500">
            Authored as {user?.name ?? "you"} (JWT principal).
          </p>

          <form className="mt-5 space-y-4" onSubmit={handleSubmit} noValidate>
            {apiError ? <ErrorBanner message={apiError} title="Could not create ticket" /> : null}

            <label className="block space-y-1.5">
              <span className="text-sm font-medium text-ink-700">Title</span>
              <input
                value={form.title}
                onChange={(event) => update("title", event.target.value)}
                maxLength={200}
                className={inputClass(fieldErrors.title)}
              />
              {fieldErrors.title ? (
                <span className="text-xs text-red-700">{fieldErrors.title}</span>
              ) : null}
            </label>

            <label className="block space-y-1.5">
              <span className="text-sm font-medium text-ink-700">Description</span>
              <textarea
                value={form.description}
                onChange={(event) => update("description", event.target.value)}
                rows={5}
                className={inputClass(fieldErrors.description)}
              />
              {fieldErrors.description ? (
                <span className="text-xs text-red-700">{fieldErrors.description}</span>
              ) : null}
            </label>

            <div className="grid gap-4 sm:grid-cols-2">
              <label className="block space-y-1.5">
                <span className="text-sm font-medium text-ink-700">Priority</span>
                <select
                  value={form.priority}
                  onChange={(event) => update("priority", event.target.value)}
                  className={inputClass()}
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
                    value={form.assigned_to_id}
                    onChange={(event) => update("assigned_to_id", event.target.value)}
                    className={inputClass()}
                    disabled={usersQuery.isLoading}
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

            <div className="flex justify-end gap-2 pt-2">
              <Link
                to="/tickets"
                className="rounded-lg border border-ink-200 px-4 py-2 text-sm font-semibold text-ink-700 hover:bg-ink-50"
              >
                Cancel
              </Link>
              <button
                type="submit"
                disabled={submitting}
                className="rounded-lg bg-accent-600 px-4 py-2 text-sm font-semibold text-white hover:bg-accent-700"
              >
                {submitting ? "Creating…" : "Create ticket"}
              </button>
            </div>
          </form>
        </section>
      </main>
    </div>
  );
}

/** @param {string} [error] */
function inputClass(error) {
  return [
    "w-full rounded-lg border bg-white px-3 py-2 text-sm outline-none ring-accent-500 focus:ring-2",
    error ? "border-red-300" : "border-ink-200",
  ].join(" ");
}
