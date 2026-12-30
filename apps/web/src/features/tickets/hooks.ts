import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { createTicket, fetchTeam, fetchTicket } from '@/features/tickets/api'

export const ticketKeys = {
  all: ['tickets'] as const,
  detail: (id: string) => ['tickets', 'detail', id] as const,
  team: ['users', 'team'] as const,
}

export function useTicket(id: string) {
  return useQuery({ queryKey: ticketKeys.detail(id), queryFn: () => fetchTicket(id) })
}

export function useTeam() {
  return useQuery({ queryKey: ticketKeys.team, queryFn: fetchTeam, staleTime: 5 * 60_000 })
}

export function useCreateTicket() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: createTicket,
    onSuccess: (ticket) => {
      queryClient.setQueryData(ticketKeys.detail(ticket.id), ticket)
      // Lists arrive in Phase 4; invalidating the prefix keeps them fresh once they exist.
      void queryClient.invalidateQueries({ queryKey: ticketKeys.all })
    },
  })
}
