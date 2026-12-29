import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, Navigate, useLocation } from 'react-router-dom'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { AuthCard, FieldError, FormAlert } from '@/features/auth/AuthCard'
import { useAuth } from '@/features/auth/auth-context'
import { safeRedirectPath } from '@/features/auth/safe-redirect'
import { registerSchema, type RegisterValues } from '@/features/auth/schemas'
import { ApiError } from '@/lib/api'

const FIELDS: readonly (keyof RegisterValues)[] = ['name', 'email', 'password']

export function RegisterPage() {
  const { status, register: registerAccount } = useAuth()
  const location = useLocation()
  const [serverError, setServerError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<RegisterValues>({ resolver: zodResolver(registerSchema) })

  if (status === 'authenticated') {
    const from = (location.state as { from?: unknown } | null)?.from
    return <Navigate to={safeRedirectPath(from)} replace />
  }

  const onSubmit = handleSubmit(async (values) => {
    setServerError(null)
    try {
      await registerAccount(values)
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        setError('email', { message: 'An account with this email already exists' })
      } else if (error instanceof ApiError && error.status === 422) {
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
      } else if (error instanceof ApiError && error.status === 429) {
        setServerError('Too many attempts. Please wait a minute and try again.')
      } else {
        setServerError('Something went wrong. Please try again.')
      }
    }
  })

  return (
    <AuthCard title="Create account" description="Register to raise and track support tickets.">
      <form onSubmit={onSubmit} noValidate className="space-y-4">
        <FormAlert message={serverError} />
        <div className="space-y-1.5">
          <Label htmlFor="name">Name</Label>
          <Input
            id="name"
            autoComplete="name"
            aria-invalid={errors.name ? true : undefined}
            aria-describedby={errors.name ? 'name-error' : undefined}
            {...register('name')}
          />
          <FieldError id="name-error" message={errors.name?.message} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="email">Email</Label>
          <Input
            id="email"
            type="email"
            autoComplete="email"
            aria-invalid={errors.email ? true : undefined}
            aria-describedby={errors.email ? 'email-error' : undefined}
            {...register('email')}
          />
          <FieldError id="email-error" message={errors.email?.message} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="password">Password</Label>
          <Input
            id="password"
            type="password"
            autoComplete="new-password"
            aria-invalid={errors.password ? true : undefined}
            aria-describedby={errors.password ? 'password-error' : 'password-hint'}
            {...register('password')}
          />
          <p id="password-hint" className="text-xs text-muted-foreground">
            8-128 characters with at least one letter and one digit.
          </p>
          <FieldError id="password-error" message={errors.password?.message} />
        </div>
        <Button type="submit" className="w-full" disabled={isSubmitting}>
          {isSubmitting ? 'Creating account…' : 'Create account'}
        </Button>
      </form>
      <p className="text-sm text-muted-foreground">
        Already registered?{' '}
        <Link to="/login" state={location.state} className="text-primary underline">
          Log in
        </Link>
      </p>
    </AuthCard>
  )
}
