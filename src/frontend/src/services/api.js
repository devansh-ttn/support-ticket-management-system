import axios from "axios";
import { getStoredToken } from "./authStorage.js";

/**
 * Resolve API v1 base URL. Accepts either host root or full `/api/v1` path.
 * @param {string | undefined} raw
 * @returns {string}
 */
function resolveApiBaseUrl(raw) {
  const fallback = "http://localhost:8000/api/v1";
  if (!raw || !raw.trim()) return fallback;
  const trimmed = raw.trim().replace(/\/$/, "");
  if (trimmed.endsWith("/api/v1")) return trimmed;
  return `${trimmed}/api/v1`;
}

export const apiBaseUrl = resolveApiBaseUrl(import.meta.env.VITE_API_BASE_URL);

export const apiClient = axios.create({
  baseURL: apiBaseUrl,
  headers: { "Content-Type": "application/json" },
});

/** @type {(() => void) | null} */
let unauthorizedHandler = null;

/**
 * Register a callback invoked on HTTP 401 (clears session + redirect).
 * @param {(() => void) | null} handler
 */
export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

apiClient.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (axios.isAxiosError(error) && error.response?.status === 401) {
      const url = String(error.config?.url || "");
      const isLoginCall = url.includes("/auth/login");
      if (!isLoginCall && unauthorizedHandler) {
        unauthorizedHandler();
      }
    }
    return Promise.reject(error);
  },
);

/**
 * Normalize FastAPI / AppError payloads into a user-facing message.
 * @param {unknown} error
 * @returns {string}
 */
export function getApiErrorMessage(error) {
  if (!axios.isAxiosError(error)) {
    return error instanceof Error ? error.message : "Something went wrong";
  }

  const data = error.response?.data;
  if (!data) {
    return error.message || "Network error — is the API running?";
  }

  if (typeof Blob !== "undefined" && data instanceof Blob) {
    return `Request failed (${error.response?.status ?? "unknown"})`;
  }

  if (typeof data.detail === "string" && data.detail.trim()) {
    const extras = Array.isArray(data.errors) ? formatValidationErrors(data.errors) : "";
    return extras ? `${data.detail}: ${extras}` : data.detail;
  }

  if (Array.isArray(data.detail)) {
    return formatValidationErrors(data.detail);
  }

  if (Array.isArray(data.errors) && data.errors.length > 0) {
    return formatValidationErrors(data.errors);
  }

  return `Request failed (${error.response?.status ?? "unknown"})`;
}

/**
 * Parse JSON error bodies returned with blob responseType.
 * @param {unknown} error
 * @returns {Promise<string>}
 */
export async function getBlobApiErrorMessage(error) {
  if (!axios.isAxiosError(error)) {
    return getApiErrorMessage(error);
  }
  const data = error.response?.data;
  if (!(typeof Blob !== "undefined" && data instanceof Blob)) {
    return getApiErrorMessage(error);
  }
  try {
    const text = await data.text();
    const parsed = JSON.parse(text);
    if (typeof parsed?.detail === "string" && parsed.detail.trim()) {
      const extras = Array.isArray(parsed.errors)
        ? formatValidationErrors(parsed.errors)
        : "";
      return extras ? `${parsed.detail}: ${extras}` : parsed.detail;
    }
    if (Array.isArray(parsed?.errors) && parsed.errors.length > 0) {
      return formatValidationErrors(parsed.errors);
    }
  } catch {
    /* fall through */
  }
  return `Request failed (${error.response?.status ?? "unknown"})`;
}

/**
 * @param {Array<{loc?: unknown[], msg?: string, message?: string}>} errors
 * @returns {string}
 */
function formatValidationErrors(errors) {
  return errors
    .map((err) => {
      const loc = Array.isArray(err.loc)
        ? err.loc.filter((part) => part !== "body" && part !== "query").join(".")
        : "";
      const msg = err.msg || err.message || "Invalid value";
      return loc ? `${loc}: ${msg}` : msg;
    })
    .filter(Boolean)
    .join("; ");
}

/**
 * @param {string} email
 * @param {string} password
 * @returns {Promise<{access_token: string, token_type: string}>}
 */
export async function loginRequest(email, password) {
  const { data } = await apiClient.post("/auth/login", { email, password });
  return data;
}

/** @returns {Promise<{id: string, name: string, email: string, role: string, is_active?: boolean}>} */
export async function fetchCurrentUser() {
  const { data } = await apiClient.get("/auth/me");
  return data;
}

/**
 * Admin-only user creation (used by AuthContext.register).
 * @param {{name: string, email: string, password: string, role?: string, is_active?: boolean}} payload
 */
export async function createUser(payload) {
  const { data } = await apiClient.post("/users", payload);
  return data;
}

/** @returns {Promise<Array<{id: string, name: string, email: string, role: string}>>} */
export async function fetchUsers() {
  const { data } = await apiClient.get("/users");
  return data;
}

/**
 * @param {string} userId
 * @param {{name?: string, email?: string, password?: string, role?: string, is_active?: boolean}} payload
 */
export async function updateUser(userId, payload) {
  const { data } = await apiClient.patch(`/users/${userId}`, payload);
  return data;
}

/**
 * @param {{status?: string, priority?: string, search?: string, skip?: number, limit?: number}} [params]
 */
export async function fetchTickets(params = {}) {
  const { data } = await apiClient.get("/tickets", { params: compactParams(params) });
  return data;
}

/** @param {string} ticketId */
export async function fetchTicket(ticketId) {
  const { data } = await apiClient.get(`/tickets/${ticketId}`);
  return data;
}

/**
 * @param {{
 *   title: string,
 *   description: string,
 *   priority: string,
 *   assigned_to_id?: string | null,
 * }} payload
 */
export async function createTicket(payload) {
  const { data } = await apiClient.post("/tickets", payload);
  return data;
}

/**
 * @param {string} ticketId
 * @param {{title?: string, description?: string, priority?: string, assigned_to_id?: string | null}} payload
 */
export async function updateTicket(ticketId, payload) {
  const { data } = await apiClient.patch(`/tickets/${ticketId}`, payload);
  return data;
}

/**
 * @param {string} ticketId
 * @param {string} status
 */
export async function updateTicketStatus(ticketId, status) {
  const { data } = await apiClient.patch(`/tickets/${ticketId}/status`, { status });
  return data;
}

/**
 * @param {string} ticketId
 * @param {{message: string}} payload
 */
export async function createComment(ticketId, payload) {
  const { data } = await apiClient.post(`/tickets/${ticketId}/comments`, payload);
  return data;
}

/** Download CSV of tickets created by the authenticated user. */
export async function exportTicketsCsv() {
  const response = await apiClient.get("/tickets/export/csv", {
    responseType: "blob",
  });

  const blob = new Blob([response.data], { type: "text/csv;charset=utf-8" });
  const url = window.URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "tickets-export.csv";
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.URL.revokeObjectURL(url);
}

/**
 * @param {Record<string, unknown>} params
 * @returns {Record<string, unknown>}
 */
function compactParams(params) {
  return Object.fromEntries(
    Object.entries(params).filter(([, value]) => value !== undefined && value !== null && value !== ""),
  );
}
