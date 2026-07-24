import { AlertCircle } from "lucide-react";

/**
 * @param {{message: string, onDismiss?: () => void, title?: string}} props
 */
export default function ErrorBanner({ message, onDismiss, title = "Something went wrong" }) {
  if (!message) return null;

  return (
    <div
      role="alert"
      className="flex items-start gap-3 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-red-900"
    >
      <AlertCircle className="mt-0.5 shrink-0" size={18} aria-hidden />
      <div className="min-w-0 flex-1">
        <p className="text-sm font-semibold">{title}</p>
        <p className="mt-0.5 text-sm leading-relaxed">{message}</p>
      </div>
      {onDismiss ? (
        <button
          type="button"
          onClick={onDismiss}
          className="shrink-0 text-sm font-medium text-red-800 underline-offset-2 hover:underline"
        >
          Dismiss
        </button>
      ) : null}
    </div>
  );
}
