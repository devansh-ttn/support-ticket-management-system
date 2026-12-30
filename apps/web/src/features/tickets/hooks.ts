import {
  keepPreviousData,
  useInfiniteQuery,
  useMutation,
  useQuery,
  useQueryClient,
  type InfiniteData,
} from '@tanstack/react-query'

import {
  addComment,
  createTicket,
  fetchComments,
  fetchTeam,
  fetchTicket,
  fetchTickets,
} from '@/features/tickets/api'
import type { Comment, CommentPage, TicketListParams } from '@/features/tickets/types'

export const ticketKeys = {
  all: ['tickets'] as const,
  list: (params: TicketListParams) => ['tickets', 'list', params] as const,
  detail: (id: string) => ['tickets', 'detail', id] as const,
  team: ['users', 'team'] as const,
  comments: (id: string) => ['tickets', 'comments', id] as const,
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

type CommentPages = InfiniteData<CommentPage, number>

export function useComments(ticketId: string) {
  return useInfiniteQuery({
    queryKey: ticketKeys.comments(ticketId),
    queryFn: ({ pageParam }) => fetchComments(ticketId, pageParam),
    initialPageParam: 1,
    getNextPageParam: (last) =>
      last.meta.page < last.meta.totalPages ? last.meta.page + 1 : undefined,
  })
}

/** Append optimistically (oldest first, so at the end); roll back to the snapshot on error. */
export function useAddComment(
  ticketId: string,
  author: Pick<Comment, 'authorId' | 'authorName' | 'authorRole'>,
) {
  const queryClient = useQueryClient()
  const key = ticketKeys.comments(ticketId)
  return useMutation({
    mutationFn: (body: string) => addComment(ticketId, body),
    onMutate: async (body) => {
      await queryClient.cancelQueries({ queryKey: key })
      const previous = queryClient.getQueryData<CommentPages>(key)
      const optimistic: Comment = {
        id: `optimistic-${Date.now()}`,
        ticketId,
        body,
        createdAt: new Date().toISOString(),
        ...author,
      }
      queryClient.setQueryData<CommentPages>(key, (data) => {
        if (!data) return data
        const pages = data.pages.map((page, i) =>
          i === data.pages.length - 1 ? { ...page, items: [...page.items, optimistic] } : page,
        )
        return { ...data, pages }
      })
      return { previous }
    },
    onError: (_error, _body, context) => {
      queryClient.setQueryData(key, context?.previous)
    },
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: key })
      // The comment count on the detail page and in lists changed.
      void queryClient.invalidateQueries({
        queryKey: ticketKeys.detail(ticketId),
      })
      void queryClient.invalidateQueries({ queryKey: ['tickets', 'list'] })
    },
  })
}
