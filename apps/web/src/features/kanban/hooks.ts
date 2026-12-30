import { useMutation, useQueries, useQueryClient } from '@tanstack/react-query'

import { changeStatus, fetchTickets } from '@/features/tickets/api'
import { ticketKeys } from '@/features/tickets/hooks'
import {
  STATUSES,
  type Ticket,
  type TicketList,
  type TicketListParams,
  type TicketStatus,
} from '@/features/tickets/types'

/** The API caps page size at 100; a board column shows up to that many cards. */
export const KANBAN_PAGE_SIZE = 100

function columnParams(status: TicketStatus): TicketListParams {
  return { page: 1, search: '', status: [status], priority: [], pageSize: KANBAN_PAGE_SIZE }
}

/** One list query per status column; the server does the filtering. */
export function useKanbanColumns() {
  return useQueries({
    queries: STATUSES.map((status) => {
      const params = columnParams(status)
      return { queryKey: ticketKeys.list(params), queryFn: () => fetchTickets(params) }
    }),
    combine: (results) => ({
      columns: STATUSES.map((status, i) => ({ status, query: results[i] })),
      isPending: results.some((r) => r.isPending),
    }),
  })
}

type Snapshot = [readonly unknown[], TicketList | undefined][]

/** Move a card to another column: optimistic, rolled back if the server rejects it. */
export function useMoveTicket() {
  const queryClient = useQueryClient()
  const listKey = ['tickets', 'list'] as const
  return useMutation({
    mutationFn: ({ ticket, target }: { ticket: Ticket; target: TicketStatus }) =>
      changeStatus(ticket.id, target),
    onMutate: async ({ ticket, target }) => {
      await queryClient.cancelQueries({ queryKey: listKey })
      const previous: Snapshot = queryClient.getQueriesData<TicketList>({ queryKey: listKey })
      // Remove from the source column and append to the target one. The card's allowed moves are
      // unknown until the server answers, so it is not draggable in the meantime.
      const moved: Ticket = { ...ticket, status: target, allowedTransitions: [] }
      for (const [key, list] of previous) {
        const params = key[2] as TicketListParams
        if (!list || params.pageSize !== KANBAN_PAGE_SIZE) continue
        if (params.status[0] === ticket.status) {
          queryClient.setQueryData<TicketList>(key, {
            ...list,
            items: list.items.filter((t) => t.id !== ticket.id),
            meta: { ...list.meta, total: list.meta.total - 1 },
          })
        } else if (params.status[0] === target) {
          queryClient.setQueryData<TicketList>(key, {
            ...list,
            items: [moved, ...list.items],
            meta: { ...list.meta, total: list.meta.total + 1 },
          })
        }
      }
      return { previous }
    },
    onError: (_error, _variables, context) => {
      for (const [key, list] of context?.previous ?? []) queryClient.setQueryData(key, list)
    },
    onSettled: (_data, _error, { ticket }) => {
      void queryClient.invalidateQueries({ queryKey: listKey })
      void queryClient.invalidateQueries({ queryKey: ticketKeys.detail(ticket.id) })
      void queryClient.invalidateQueries({ queryKey: ticketKeys.stats })
    },
  })
}
