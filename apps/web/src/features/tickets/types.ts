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
  createdAt: string
  updatedAt: string
}

export type TeamMember = {
  id: string
  name: string
  role: 'agent' | 'admin'
}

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
