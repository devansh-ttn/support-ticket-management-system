import type { TeamMember, Ticket } from '@/features/tickets/types'
import type { TicketCreateValues } from '@/features/tickets/schemas'
import { apiGet, apiPost } from '@/lib/api'

export function createTicket(values: TicketCreateValues): Promise<Ticket> {
  return apiPost<Ticket>('/tickets', values)
}

export function fetchTicket(id: string): Promise<Ticket> {
  return apiGet<Ticket>(`/tickets/${encodeURIComponent(id)}`)
}

export function fetchTeam(): Promise<TeamMember[]> {
  return apiGet<TeamMember[]>('/users/team')
}
