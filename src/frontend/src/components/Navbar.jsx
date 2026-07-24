import { Link, useNavigate } from "react-router-dom";
import { LogOut, Ticket, Users } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";
import ExportCsvButton from "./ExportCsvButton.jsx";

/**
 * Top navigation with authenticated user identity and logout.
 */
export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const isAdmin = user?.role === "ADMIN";

  return (
    <header className="border-b border-ink-200/80 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <div className="flex items-center gap-3">
          <Link
            to="/tickets"
            className="flex items-center gap-2 text-ink-950 transition hover:text-accent-700"
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-accent-600 text-white shadow-panel">
              <Ticket size={18} aria-hidden />
            </span>
            <span>
              <span className="block font-display text-lg font-semibold leading-tight tracking-tight">
                Ticket Desk
              </span>
              <span className="block text-xs text-ink-500">Support ticket management</span>
            </span>
          </Link>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          {user ? (
            <div className="flex items-center gap-2 rounded-lg border border-ink-200 bg-ink-50/60 px-3 py-2">
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-ink-900">{user.name}</p>
                <p className="truncate text-xs text-ink-500">{user.email}</p>
              </div>
              <span className="shrink-0 rounded-md bg-accent-100 px-2 py-0.5 text-xs font-semibold text-accent-800">
                {user.role}
              </span>
            </div>
          ) : null}

          <div className="flex flex-wrap items-center gap-2">
            {isAdmin ? (
              <Link
                to="/admin/users"
                className="inline-flex items-center gap-1.5 rounded-lg border border-ink-200 bg-white px-3 py-2 text-sm font-semibold text-ink-800 hover:bg-ink-50"
              >
                <Users size={16} aria-hidden />
                Users
              </Link>
            ) : null}
            <ExportCsvButton />
            <button
              type="button"
              onClick={() => navigate("/tickets/create")}
              className="rounded-lg bg-accent-600 px-3.5 py-2 text-sm font-semibold text-white shadow-panel transition hover:bg-accent-700"
            >
              New Ticket
            </button>
            <button
              type="button"
              onClick={logout}
              className="inline-flex items-center gap-1.5 rounded-lg border border-ink-200 px-3 py-2 text-sm font-semibold text-ink-700 hover:bg-ink-50"
            >
              <LogOut size={16} aria-hidden />
              Logout
            </button>
          </div>
        </div>
      </div>
    </header>
  );
}
