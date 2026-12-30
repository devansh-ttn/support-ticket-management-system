import {
  PRIORITIES,
  STATUSES,
  type Priority,
  type TicketListParams,
  type TicketStatus,
} from '@/features/tickets/types'

function parseEnums<T extends string>(raw: string[], allowed: readonly T[]): T[] {
  const values = raw.flatMap((item) => item.split(',')).map((item) => item.trim())
  return allowed.filter((value) => values.includes(value))
}

/** URL -> list state. Unknown values are dropped so a hand-edited URL cannot break the page. */
export function paramsFromUrl(url: URLSearchParams): TicketListParams {
  const page = Number.parseInt(url.get('page') ?? '', 10)
  return {
    page: Number.isInteger(page) && page > 1 ? page : 1,
    search: (url.get('search') ?? '').trim(),
    status: parseEnums<TicketStatus>(url.getAll('status'), STATUSES),
    priority: parseEnums<Priority>(url.getAll('priority'), PRIORITIES),
  }
}

/** List state -> URL. Defaults (page 1, no filters) are omitted to keep URLs short. */
export function paramsToUrl({ page, search, status, priority }: TicketListParams): URLSearchParams {
  const url = new URLSearchParams()
  if (search) url.set('search', search)
  if (status.length) url.set('status', status.join(','))
  if (priority.length) url.set('priority', priority.join(','))
  if (page > 1) url.set('page', String(page))
  return url
}
