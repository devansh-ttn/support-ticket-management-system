import type { PageMeta } from '@/lib/api'

export const STATUSES = ['open', 'in_progress', 'resolved', 'closed', 'cancelled'] as const
export const PRIORITIES = ['low', 'medium', 'high', 'urgent'] as const
export type Priority = (typeof PRIORITIES)[number]

export type TicketStatus = 'open' | 'in_progress' | 'resolved' | 'closed' | 'cancelled'

export type Ticket = {
  id: string
  title: string
  description: string
  priority: Priority
  status: TicketStatus
  creatorId: string
  assignedToId: string | null
  commentCount: number
  /** Next statuses the current user may move this ticket to (empty for users and terminal). */
  allowedTransitions: TicketStatus[]
  createdAt: string
  updatedAt: string
}

export type Comment = {
  id: string
  ticketId: string
  authorId: string
  authorName: string
  authorRole: 'user' | 'agent' | 'admin'
  body: string
  createdAt: string
}

export type CommentPage = { items: Comment[]; meta: PageMeta }

export const COMMENT_MAX_LENGTH = 2000

export type TicketStats = {
  total: number
  byStatus: Record<TicketStatus, number>
  byPriority: Record<Priority, number>
}

export type TicketList = { items: Ticket[]; meta: PageMeta }

/** List query state. This is exactly what lives in the URL (page 1 and no filters are omitted). */
export type TicketListParams = {
  page: number
  search: string
  status: TicketStatus[]
  priority: Priority[]
  /** Only the Kanban board sets this (a whole column per request); the list uses the default. */
  pageSize?: number
}

export type TeamMember = {
  id: string
  name: string
  role: 'agent' | 'admin'
}

export const TERMINAL_STATUSES: readonly TicketStatus[] = ['closed', 'cancelled']

// API enum values never change; only the labels do (requirements §5.4).
export const STATUS_LABELS: Record<TicketStatus, string> = {
  open: 'Open',
  in_progress: 'In progress',
  resolved: 'Pending',
  closed: 'Completed',
  cancelled: 'Cancelled',
}

export const PRIORITY_LABELS: Record<Priority, string> = {
  low: 'Low',
  medium: 'Medium',
  high: 'High',
  urgent: 'Urgent',
}
