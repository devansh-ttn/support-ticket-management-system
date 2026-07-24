import { Download } from "lucide-react";
import { useState } from "react";
import { useAuth } from "../context/AuthContext.jsx";
import { exportTicketsCsv, getBlobApiErrorMessage } from "../services/api.js";
import ErrorBanner from "./ErrorBanner.jsx";

/**
 * Triggers browser download of self-generated tickets CSV (JWT-scoped).
 */
export default function ExportCsvButton() {
  const { user, isAuthenticated } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleExport() {
    if (!isAuthenticated) {
      setError("Sign in before exporting.");
      return;
    }

    setBusy(true);
    setError("");
    try {
      await exportTicketsCsv();
    } catch (err) {
      setError(await getBlobApiErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="relative">
      <button
        type="button"
        onClick={handleExport}
        disabled={busy || !isAuthenticated}
        title={
          user
            ? `Export tickets created by ${user.name}`
            : "Sign in to export"
        }
        className="inline-flex items-center gap-2 rounded-lg border border-ink-200 bg-white px-3.5 py-2 text-sm font-semibold text-ink-800 transition hover:bg-ink-50"
      >
        <Download size={16} aria-hidden />
        {busy ? "Exporting…" : "Export CSV"}
      </button>
      {error ? (
        <div className="absolute right-0 z-20 mt-2 w-72 sm:w-80">
          <ErrorBanner message={error} onDismiss={() => setError("")} title="Export failed" />
        </div>
      ) : null}
    </div>
  );
}
