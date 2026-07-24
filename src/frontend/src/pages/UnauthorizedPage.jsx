import { Link } from "react-router-dom";
import { ShieldAlert } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";

/**
 * Shown when an authenticated user lacks the required role.
 */
export default function UnauthorizedPage() {
  const { user, logout } = useAuth();

  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <div className="w-full max-w-md space-y-4 rounded-2xl border border-ink-200 bg-white p-8 text-center shadow-panel">
        <ShieldAlert className="mx-auto text-amber-600" size={36} aria-hidden />
        <h1 className="font-display text-2xl font-semibold text-ink-950">Unauthorized</h1>
        <p className="text-sm text-ink-600">
          {user
            ? `Your role (${user.role}) cannot access this page.`
            : "You do not have permission to view this page."}
        </p>
        <div className="flex flex-wrap justify-center gap-3 pt-2">
          <Link
            to="/tickets"
            className="rounded-lg bg-accent-600 px-4 py-2 text-sm font-semibold text-white hover:bg-accent-700"
          >
            Back to tickets
          </Link>
          <button
            type="button"
            onClick={logout}
            className="rounded-lg border border-ink-200 px-4 py-2 text-sm font-semibold text-ink-700 hover:bg-ink-50"
          >
            Log out
          </button>
        </div>
      </div>
    </div>
  );
}
