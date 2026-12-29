import { z } from 'zod'

import { PRIORITIES } from '@/features/tickets/types'

// Mirrors the API rules (FR-9): the server stays the source of truth.
export const ticketCreateSchema = z.object({
  title: z
    .string()
    .trim()
    .min(3, 'Title must be at least 3 characters')
    .max(200, 'Title must be at most 200 characters'),
  description: z
    .string()
    .trim()
    .min(10, 'Description must be at least 10 characters')
    .max(5000, 'Description must be at most 5000 characters'),
  priority: z.enum(PRIORITIES),
})

export type TicketCreateValues = z.infer<typeof ticketCreateSchema>
