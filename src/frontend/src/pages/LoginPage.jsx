import { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { Ticket } from "lucide-react";
import { useAuth, authErrorMessage } from "../context/AuthContext.jsx";
import ErrorBanner from "../components/ErrorBanner.jsx";

/**
 * Public login page (email + password).
 */
export default function LoginPage() {
  const { login, isAuthenticated, loading } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const [apiError, setApiError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (!loading && isAuthenticated) {
    return <Navigate to="/tickets" replace />;
  }

  function validate() {
    /** @type {Record<string, string>} */
    const next = {};
    if (!email.trim()) next.email = "Email is required.";
    if (!password) next.password = "Password is required.";
    setFieldErrors(next);
    return Object.keys(next).length === 0;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!validate()) return;

    setSubmitting(true);
    setApiError("");
    try {
      await login(email.trim(), password);
      const dest = location.state?.from && location.state.from !== "/login"
        ? location.state.from
        : "/tickets";
      navigate(dest, { replace: true });
    } catch (err) {
      setApiError(authErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-4 py-12">
      <div className="w-full max-w-md space-y-6 rounded-2xl border border-ink-200 bg-white p-6 shadow-panel sm:p-8">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-accent-600 text-white">
            <Ticket size={20} aria-hidden />
          </span>
          <div>
            <h1 className="font-display text-2xl font-semibold text-ink-950">Sign in</h1>
            <p className="text-sm text-ink-500">Ticket Desk — use your seeded account</p>
          </div>
        </div>

        {apiError ? (
          <ErrorBanner message={apiError} title="Login failed" onDismiss={() => setApiError("")} />
        ) : null}

        <form className="space-y-4" onSubmit={handleSubmit} noValidate>
          <label className="block space-y-1.5">
            <span className="text-sm font-medium text-ink-700">Email</span>
            <input
              type="email"
              autoComplete="username"
              value={email}
              onChange={(event) => {
                setEmail(event.target.value);
                setFieldErrors((prev) => ({ ...prev, email: "" }));
              }}
              className={[
                "w-full rounded-lg border px-3 py-2 text-sm outline-none ring-accent-500 focus:ring-2",
                fieldErrors.email ? "border-red-300" : "border-ink-200",
              ].join(" ")}
              required
            />
            {fieldErrors.email ? (
              <span className="block text-xs text-red-700">{fieldErrors.email}</span>
            ) : null}
          </label>

          <label className="block space-y-1.5">
            <span className="text-sm font-medium text-ink-700">Password</span>
            <input
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => {
                setPassword(event.target.value);
                setFieldErrors((prev) => ({ ...prev, password: "" }));
              }}
              className={[
                "w-full rounded-lg border px-3 py-2 text-sm outline-none ring-accent-500 focus:ring-2",
                fieldErrors.password ? "border-red-300" : "border-ink-200",
              ].join(" ")}
              required
            />
            {fieldErrors.password ? (
              <span className="block text-xs text-red-700">{fieldErrors.password}</span>
            ) : null}
          </label>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-accent-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-accent-700"
          >
            {submitting ? "Signing in…" : "Sign in"}
          </button>
        </form>

        <p className="text-center text-xs text-ink-400">
          Demo: <code className="text-ink-600">admin@example.com</code> /{" "}
          <code className="text-ink-600">AdminPass123!</code>
        </p>
      </div>
    </div>
  );
}
