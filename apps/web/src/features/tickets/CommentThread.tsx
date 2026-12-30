import { useState, type FormEvent } from 'react'

import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { useAuth } from '@/features/auth/auth-context'
import { useAddComment, useComments } from '@/features/tickets/hooks'
import { COMMENT_MAX_LENGTH } from '@/features/tickets/types'
import { relativeTime } from '@/lib/relative-time'

const ROLE_LABELS = { user: 'User', agent: 'Agent', admin: 'Admin' } as const

function Composer({ ticketId }: { ticketId: string }) {
  const { user } = useAuth()
  const [body, setBody] = useState('')
  const add = useAddComment(ticketId, {
    authorId: user?.id ?? '',
    authorName: user?.name ?? '',
    authorRole: user?.role ?? 'user',
  })
  const trimmed = body.trim()

  function submit(event: FormEvent) {
    event.preventDefault()
    if (!trimmed) return
    setBody('')
    // The text comes back into the box if the server rejects it, so nothing typed is lost.
    add.mutate(trimmed, { onError: () => setBody(trimmed) })
  }

  return (
    <form onSubmit={submit} className="space-y-2">
      <Label htmlFor="comment-body">Add a comment</Label>
      <Textarea
        id="comment-body"
        value={body}
        maxLength={COMMENT_MAX_LENGTH}
        onChange={(event) => setBody(event.target.value)}
      />
      {add.isError && (
        <p role="alert" className="text-sm text-destructive">
          Could not post your comment. Please try again.
        </p>
      )}
      <Button type="submit" disabled={!trimmed}>
        Post comment
      </Button>
    </form>
  )
}

export function CommentThread({ ticketId }: { ticketId: string }) {
  const { data, isPending, isError, refetch, hasNextPage, fetchNextPage, isFetchingNextPage } =
    useComments(ticketId)
  const comments = data?.pages.flatMap((page) => page.items) ?? []

  return (
    <section aria-labelledby="comments-heading" className="space-y-4">
      <h2 id="comments-heading" className="text-lg font-medium">
        Comments
      </h2>
      {isPending && (
        <p role="status" className="text-sm text-muted-foreground">
          Loading comments…
        </p>
      )}
      {isError && (
        <div role="alert" className="space-y-2 text-sm">
          <p>Could not load comments.</p>
          <Button size="sm" variant="outline" onClick={() => void refetch()}>
            Retry
          </Button>
        </div>
      )}
      {data && comments.length === 0 && (
        <p className="text-sm text-muted-foreground">No comments yet. Start the conversation.</p>
      )}
      {comments.length > 0 && (
        <ol className="space-y-3">
          {comments.map((comment) => (
            <li key={comment.id} className="rounded-lg border p-3">
              <p className="flex flex-wrap items-center gap-2 text-sm">
                <span className="font-medium">{comment.authorName}</span>
                <span className="rounded bg-muted px-1.5 py-0.5 text-xs">
                  {ROLE_LABELS[comment.authorRole]}
                </span>
                <time
                  dateTime={comment.createdAt}
                  title={new Date(comment.createdAt).toLocaleString()}
                  className="text-muted-foreground"
                >
                  {relativeTime(comment.createdAt)}
                </time>
              </p>
              {/* Plain text only: React escapes it, never inject it as HTML. */}
              <p className="mt-1 whitespace-pre-wrap break-words">{comment.body}</p>
            </li>
          ))}
        </ol>
      )}
      {hasNextPage && (
        <Button
          variant="outline"
          size="sm"
          disabled={isFetchingNextPage}
          onClick={() => void fetchNextPage()}
        >
          {isFetchingNextPage ? 'Loading…' : 'Load more comments'}
        </Button>
      )}
      <Composer ticketId={ticketId} />
    </section>
  )
}
