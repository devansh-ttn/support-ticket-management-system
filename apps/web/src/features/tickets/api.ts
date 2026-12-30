import type {
  TeamMember,
  Ticket,
  TicketList,
  TicketListParams,
} from '@/features/tickets/types'
import type { TicketCreateValues } from '@/features/tickets/schemas'
import { apiGet, apiGetEnvelope, apiPost } from '@/lib/api'

export function createTicket(values: TicketCreateValues): Promise<Ticket> {
  return apiPost<Ticket>('/tickets', values)
}

export function fetchTicket(id: string): Promise<Ticket> {
  return apiGet<Ticket>(`/tickets/${encodeURIComponent(id)}`)
}

export function fetchTeam(): Promise<TeamMember[]> {
  return apiGet<TeamMember[]>('/users/team')
}

export function listQueryString({ page, search, status, priority }: TicketListParams): string {
  const query = new URLSearchParams()
  if (page > 1) query.set('page', String(page))
  if (search) query.set('search', search)
  if (status.length) query.set('status', status.join(','))
  if (priority.length) query.set('priority', priority.join(','))
  return query.toString()
}

export async function fetchTickets(params: TicketListParams): Promise<TicketList> {
  const query = listQueryString(params)
  const { data, meta } = await apiGetEnvelope<Ticket[]>(`/tickets${query ? `?${query}` : ''}`)
  if (!meta) throw new Error('Ticket list response is missing pagination meta')
  return { items: data, meta }
}
