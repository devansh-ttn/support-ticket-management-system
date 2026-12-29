import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useNavigate } from 'react-router-dom'

import { Button, buttonVariants } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { FieldError, FormAlert } from '@/features/auth/AuthCard'
import { useCreateTicket } from '@/features/tickets/hooks'
import { ticketCreateSchema, type TicketCreateValues } from '@/features/tickets/schemas'
import { PRIORITIES, PRIORITY_LABELS } from '@/features/tickets/types'
import { ApiError } from '@/lib/api'

const FIELDS: readonly (keyof TicketCreateValues)[] = ['title', 'description', 'priority']

export function CreateTicketPage() {
  const navigate = useNavigate()
  const createTicket = useCreateTicket()
  const [serverError, setServerError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<TicketCreateValues>({
    resolver: zodResolver(ticketCreateSchema),
    defaultValues: { title: '', description: '', priority: 'medium' },
  })

  const onSubmit = handleSubmit(async (values) => {
    setServerError(null)
    try {
      const ticket = await createTicket.mutateAsync(values)
      void navigate(`/tickets/${ticket.id}`)
    } catch (error) {
      if (error instanceof ApiError && error.status === 422) {
        const details = Array.isArray(error.details) ? error.details : []
        let mapped = false
        for (const item of details as { field?: string; message?: string }[]) {
          const field = FIELDS.find((name) => name === item.field)
          if (field) {
            setError(field, { message: item.message ?? 'Invalid value' })
            mapped = true
          }
        }
        if (!mapped) setServerError('Please check the form and try again.')
      } else {
        setServerError('Could not create the ticket. Please try again.')
      }
    }
  })

  return (
    <main className="mx-auto w-full max-w-2xl space-y-6 p-6">
      <header className="space-y-1">
        <h1 className="text-2xl font-semibold">New ticket</h1>
        <p className="text-sm text-muted-foreground">Describe the problem so we can help.</p>
      </header>
      <form onSubmit={onSubmit} noValidate className="space-y-4">
        <FormAlert message={serverError} />
        <div className="space-y-1.5">
          <Label htmlFor="title">Title</Label>
          <Input
            id="title"
            aria-invalid={errors.title ? true : undefined}
            aria-describedby={errors.title ? 'title-error' : undefined}
            {...register('title')}
          />
          <FieldError id="title-error" message={errors.title?.message} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="description">Description</Label>
          <Textarea
            id="description"
            rows={6}
            aria-invalid={errors.description ? true : undefined}
            aria-describedby={errors.description ? 'description-error' : 'description-hint'}
            {...register('description')}
          />
          <p id="description-hint" className="text-xs text-muted-foreground">
            10-5000 characters.
          </p>
          <FieldError id="description-error" message={errors.description?.message} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="priority">Priority</Label>
          <select
            id="priority"
            className="h-8 w-full rounded-lg border border-input bg-transparent px-2.5 text-sm dark:bg-input/30"
            aria-invalid={errors.priority ? true : undefined}
            aria-describedby={errors.priority ? 'priority-error' : undefined}
            {...register('priority')}
          >
            {PRIORITIES.map((priority) => (
              <option key={priority} value={priority}>
                {PRIORITY_LABELS[priority]}
              </option>
            ))}
          </select>
          <FieldError id="priority-error" message={errors.priority?.message} />
        </div>
        <div className="flex gap-2">
          <Button type="submit" disabled={isSubmitting}>
            {isSubmitting ? 'Creating…' : 'Create ticket'}
          </Button>
          <Link to="/" className={buttonVariants({ variant: 'outline' })}>
            Cancel
          </Link>
        </div>
      </form>
    </main>
  )
}
