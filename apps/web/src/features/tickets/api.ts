import type {
  Comment,
  CommentPage,
  TeamMember,
  Ticket,
  TicketList,
  TicketListParams,
  TicketStats,
  TicketStatus,
} from '@/features/tickets/types'
import type { TicketCreateValues } from '@/features/tickets/schemas'
import { apiDelete, apiGet, apiGetEnvelope, apiPatch, apiPost, apiPut } from '@/lib/api'

export function createTicket(values: TicketCreateValues): Promise<Ticket> {
  return apiPost<Ticket>('/tickets', values)
}

export function fetchTicket(id: string): Promise<Ticket> {
  return apiGet<Ticket>(`/tickets/${encodeURIComponent(id)}`)
}

export function fetchStats(): Promise<TicketStats> {
  return apiGet<TicketStats>('/tickets/stats')
}

export function fetchTeam(): Promise<TeamMember[]> {
  return apiGet<TeamMember[]>('/users/team')
}

export function listQueryString({
  page,
  search,
  status,
  priority,
  pageSize,
}: TicketListParams): string {
  const query = new URLSearchParams()
  if (page > 1) query.set('page', String(page))
  if (search) query.set('search', search)
  if (status.length) query.set('status', status.join(','))
  if (priority.length) query.set('priority', priority.join(','))
  if (pageSize) query.set('pageSize', String(pageSize))
  return query.toString()
}

export async function fetchTickets(params: TicketListParams): Promise<TicketList> {
  const query = listQueryString(params)
  const { data, meta } = await apiGetEnvelope<Ticket[]>(`/tickets${query ? `?${query}` : ''}`)
  if (!meta) throw new Error('Ticket list response is missing pagination meta')
  return { items: data, meta }
}

export async function fetchComments(ticketId: string, page: number): Promise<CommentPage> {
  const { data, meta } = await apiGetEnvelope<Comment[]>(
    `/tickets/${encodeURIComponent(ticketId)}/comments?page=${page}`,
  )
  if (!meta) throw new Error('Comment list response is missing pagination meta')
  return { items: data, meta }
}

export function addComment(ticketId: string, body: string): Promise<Comment> {
  return apiPost<Comment>(`/tickets/${encodeURIComponent(ticketId)}/comments`, {
    body,
  })
}

export function changeStatus(id: string, status: TicketStatus): Promise<Ticket> {
  return apiPatch<Ticket>(`/tickets/${encodeURIComponent(id)}/status`, { status })
}

export function assignTicket(id: string, assignedToId: string | null): Promise<Ticket> {
  return apiPut<Ticket>(`/tickets/${encodeURIComponent(id)}/assignee`, { assignedToId })
}

export function deleteTicket(id: string): Promise<void> {
  return apiDelete(`/tickets/${encodeURIComponent(id)}`)
}
