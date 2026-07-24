import { PRIORITY_BADGE_CLASS, STATUS_BADGE_CLASS } from "../constants/tickets.js";

/**
 * @param {{status: string}} props
 */
export function StatusBadge({ status }) {
  const classes = STATUS_BADGE_CLASS[status] ?? "bg-gray-100 text-gray-700 ring-gray-200";
  return (
    <span
      className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-semibold tracking-wide ring-1 ring-inset ${classes}`}
    >
      {status.replaceAll("_", " ")}
    </span>
  );
}

/**
 * @param {{priority: string}} props
 */
export function PriorityBadge({ priority }) {
  const classes = PRIORITY_BADGE_CLASS[priority] ?? "bg-slate-100 text-slate-700 ring-slate-200";
  return (
    <span
      className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-semibold tracking-wide ring-1 ring-inset ${classes}`}
    >
      {priority}
    </span>
  );
}
