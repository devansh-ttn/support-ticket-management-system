/** @typedef {'OPEN'|'IN_PROGRESS'|'RESOLVED'|'CLOSED'|'CANCELLED'} TicketStatus */
/** @typedef {'LOW'|'MEDIUM'|'HIGH'|'URGENT'} TicketPriority */

export const STATUSES = /** @type {const} */ ([
  "OPEN",
  "IN_PROGRESS",
  "RESOLVED",
  "CLOSED",
  "CANCELLED",
]);

export const PRIORITIES = /** @type {const} */ (["LOW", "MEDIUM", "HIGH", "URGENT"]);

/** Mirrors backend ALLOWED_TRANSITIONS. */
export const ALLOWED_TRANSITIONS = {
  OPEN: ["IN_PROGRESS", "CANCELLED"],
  IN_PROGRESS: ["RESOLVED", "CANCELLED"],
  RESOLVED: ["CLOSED"],
  CLOSED: [],
  CANCELLED: [],
};

export const STATUS_ACTIONS = {
  IN_PROGRESS: { label: "Start Progress", tone: "primary" },
  RESOLVED: { label: "Resolve", tone: "success" },
  CLOSED: { label: "Close", tone: "neutral" },
  CANCELLED: { label: "Cancel Ticket", tone: "danger" },
};

export const STATUS_BADGE_CLASS = {
  OPEN: "bg-blue-100 text-blue-800 ring-blue-200",
  IN_PROGRESS: "bg-yellow-100 text-yellow-900 ring-yellow-200",
  RESOLVED: "bg-green-100 text-green-800 ring-green-200",
  CLOSED: "bg-gray-100 text-gray-700 ring-gray-200",
  CANCELLED: "bg-red-100 text-red-800 ring-red-200",
};

export const PRIORITY_BADGE_CLASS = {
  LOW: "bg-slate-100 text-slate-700 ring-slate-200",
  MEDIUM: "bg-sky-100 text-sky-800 ring-sky-200",
  HIGH: "bg-orange-100 text-orange-900 ring-orange-200",
  URGENT: "bg-rose-100 text-rose-800 ring-rose-200",
};

/**
 * @param {string | undefined} status
 * @returns {string[]}
 */
export function getValidTransitions(status) {
  return ALLOWED_TRANSITIONS[status] ?? [];
}

/**
 * @param {string | Date | null | undefined} value
 * @returns {string}
 */
export function formatTimestamp(value) {
  if (!value) return "—";
  const date = value instanceof Date ? value : new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}
