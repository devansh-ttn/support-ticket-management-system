import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'

import {
  createTicket,
  fetchTeam,
  fetchTicket,
  fetchTickets,
} from '@/features/tickets/api'
import type { TicketListParams } from '@/features/tickets/types'

export const ticketKeys = {
  all: ['tickets'] as const,
  list: (params: TicketListParams) => ['tickets', 'list', params] as const,
  detail: (id: string) => ['tickets', 'detail', id] as const,
  team: ['users', 'team'] as const,
}

export function useTicket(id: string) {
  return useQuery({
    queryKey: ticketKeys.detail(id),
    queryFn: () => fetchTicket(id),
  })
}

export function useTickets(params: TicketListParams) {
  // keepPreviousData: the old page stays on screen while the next one loads (no flicker).
  return useQuery({
    queryKey: ticketKeys.list(params),
    queryFn: () => fetchTickets(params),
    placeholderData: keepPreviousData,
  })
}

export function useTeam() {
  return useQuery({
    queryKey: ticketKeys.team,
    queryFn: fetchTeam,
    staleTime: 5 * 60_000,
  })
}

export function useCreateTicket() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: createTicket,
    onSuccess: (ticket) => {
      queryClient.setQueryData(ticketKeys.detail(ticket.id), ticket)
      // Invalidating the `tickets` prefix also refreshes every cached list.
      void queryClient.invalidateQueries({ queryKey: ticketKeys.all })
    },
  })
}
