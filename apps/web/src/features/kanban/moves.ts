import type { Ticket, TicketStatus } from '@/features/tickets/types'

export type MoveDecision =
  | { kind: 'none' }
  | { kind: 'rejected'; reason: string }
  | { kind: 'move'; target: TicketStatus }

/** What dropping `ticket` on `overStatus` should do. The server stays the authority; this only
 * avoids sending moves the ticket's own `allowedTransitions` already rule out. */
export function decideMove(ticket: Ticket, overStatus: TicketStatus | null): MoveDecision {
  if (!overStatus || overStatus === ticket.status) return { kind: 'none' }
  if (!ticket.allowedTransitions.includes(overStatus)) {
    return { kind: 'rejected', reason: 'That status change is not allowed.' }
  }
  return { kind: 'move', target: overStatus }
}
