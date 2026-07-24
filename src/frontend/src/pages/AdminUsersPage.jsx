import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import ErrorBanner from "../components/ErrorBanner.jsx";
import Navbar from "../components/Navbar.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { fetchUsers, getApiErrorMessage } from "../services/api.js";

const ROLES = ["ADMIN", "AGENT", "USER"];

const EMPTY_FORM = {
  name: "",
  email: "",
  password: "",
  role: "USER",
  is_active: true,
};

/**
 * Admin-only user directory and registration form.
 */
export default function AdminUsersPage() {
  const { register } = useAuth();
  const queryClient = useQueryClient();
  const [form, setForm] = useState(EMPTY_FORM);
  const [fieldErrors, setFieldErrors] = useState({});
  const [apiError, setApiError] = useState("");
  const [success, setSuccess] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const usersQuery = useQuery({
    queryKey: ["users"],
    queryFn: fetchUsers,
  });

  function update(field, value) {
    setForm((prev) => ({ ...prev, [field]: value }));
    setFieldErrors((prev) => ({ ...prev, [field]: "" }));
  }

  function validate() {
    /** @type {Record<string, string>} */
    const next = {};
    if (!form.name.trim()) next.name = "Name is required.";
    if (!form.email.trim()) next.email = "Email is required.";
    if (!form.password || form.password.length < 8) {
      next.password = "Password must be at least 8 characters.";
    }
    setFieldErrors(next);
    return Object.keys(next).length === 0;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!validate()) return;

    setSubmitting(true);
    setApiError("");
    setSuccess("");
    try {
      const created = await register({
        name: form.name.trim(),
        email: form.email.trim().toLowerCase(),
        password: form.password,
        role: form.role,
        is_active: form.is_active,
      });
      setForm(EMPTY_FORM);
      setSuccess(`Created ${created.name} (${created.email}).`);
      await queryClient.invalidateQueries({ queryKey: ["users"] });
    } catch (err) {
      setApiError(getApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  const users = usersQuery.data ?? [];

  return (
    <div className="min-h-screen">
      <Navbar />
      <main className="mx-auto max-w-4xl space-y-6 px-4 py-6 sm:px-6">
        <div>
          <h1 className="font-display text-2xl font-semibold text-ink-950">User administration</h1>
          <p className="mt-1 text-sm text-ink-500">
            Create accounts (Admin only). Registration calls <code>POST /users</code>.
          </p>
        </div>

        <section className="rounded-xl border border-ink-200 bg-white p-5 shadow-panel">
          <h2 className="text-sm font-semibold text-ink-800">Register user</h2>
          <form className="mt-4 space-y-4" onSubmit={handleSubmit} noValidate>
            {apiError ? (
              <ErrorBanner message={apiError} title="Could not create user" />
            ) : null}
            {success ? (
              <p className="rounded-lg border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-900">
                {success}
              </p>
            ) : null}

            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Name" error={fieldErrors.name}>
                <input
                  value={form.name}
                  onChange={(event) => update("name", event.target.value)}
                  className={inputClass(fieldErrors.name)}
                />
              </Field>
              <Field label="Email" error={fieldErrors.email}>
                <input
                  type="email"
                  value={form.email}
                  onChange={(event) => update("email", event.target.value)}
                  className={inputClass(fieldErrors.email)}
                />
              </Field>
              <Field label="Password" error={fieldErrors.password}>
                <input
                  type="password"
                  value={form.password}
                  onChange={(event) => update("password", event.target.value)}
                  className={inputClass(fieldErrors.password)}
                />
              </Field>
              <Field label="Role">
                <select
                  value={form.role}
                  onChange={(event) => update("role", event.target.value)}
                  className={inputClass()}
                >
                  {ROLES.map((role) => (
                    <option key={role} value={role}>
                      {role}
                    </option>
                  ))}
                </select>
              </Field>
            </div>

            <label className="flex items-center gap-2 text-sm text-ink-700">
              <input
                type="checkbox"
                checked={form.is_active}
                onChange={(event) => update("is_active", event.target.checked)}
              />
              Active account
            </label>

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={submitting}
                className="rounded-lg bg-accent-600 px-4 py-2 text-sm font-semibold text-white hover:bg-accent-700"
              >
                {submitting ? "Creating…" : "Create user"}
              </button>
            </div>
          </form>
        </section>

        <section className="rounded-xl border border-ink-200 bg-white p-5 shadow-panel">
          <h2 className="text-sm font-semibold text-ink-800">Directory</h2>
          {usersQuery.isError ? (
            <div className="mt-3">
              <ErrorBanner message={getApiErrorMessage(usersQuery.error)} />
            </div>
          ) : null}
          {usersQuery.isLoading ? (
            <p className="mt-3 text-sm text-ink-500">Loading users…</p>
          ) : (
            <ul className="mt-3 divide-y divide-ink-100">
              {users.map((item) => (
                <li
                  key={item.id}
                  className="flex flex-wrap items-center justify-between gap-2 py-3 text-sm"
                >
                  <div>
                    <p className="font-semibold text-ink-900">{item.name}</p>
                    <p className="text-ink-500">{item.email}</p>
                  </div>
                  <span className="rounded-md bg-ink-100 px-2 py-0.5 text-xs font-semibold text-ink-700">
                    {item.role}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </main>
    </div>
  );
}

/**
 * @param {{label: string, error?: string, children: import('react').ReactNode}} props
 */
function Field({ label, error, children }) {
  return (
    <label className="block space-y-1.5">
      <span className="text-sm font-medium text-ink-700">{label}</span>
      {children}
      {error ? <span className="block text-xs text-red-700">{error}</span> : null}
    </label>
  );
}

/** @param {string} [error] */
function inputClass(error) {
  return [
    "w-full rounded-lg border bg-white px-3 py-2 text-sm outline-none ring-accent-500 focus:ring-2",
    error ? "border-red-300" : "border-ink-200",
  ].join(" ");
}
