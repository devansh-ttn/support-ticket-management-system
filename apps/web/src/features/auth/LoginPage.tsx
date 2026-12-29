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
import { loginSchema, type LoginValues } from '@/features/auth/schemas'
import { ApiError } from '@/lib/api'

function loginErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 401) return 'Invalid email or password'
    if (error.status === 429) return 'Too many attempts. Please wait a minute and try again.'
    if (error.code === 'NETWORK_ERROR') return 'Could not reach the server. Check your connection.'
  }
  return 'Something went wrong. Please try again.'
}

export function LoginPage() {
  const { status, login } = useAuth()
  const location = useLocation()
  const [serverError, setServerError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginValues>({ resolver: zodResolver(loginSchema) })

  if (status === 'authenticated') {
    const from = (location.state as { from?: unknown } | null)?.from
    return <Navigate to={safeRedirectPath(from)} replace />
  }

  const onSubmit = handleSubmit(async (values) => {
    setServerError(null)
    try {
      await login(values)
    } catch (error) {
      setServerError(loginErrorMessage(error))
    }
  })

  return (
    <AuthCard title="Log in" description="Welcome back. Enter your details to continue.">
      <form onSubmit={onSubmit} noValidate className="space-y-4">
        <FormAlert message={serverError} />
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
            autoComplete="current-password"
            aria-invalid={errors.password ? true : undefined}
            aria-describedby={errors.password ? 'password-error' : undefined}
            {...register('password')}
          />
          <FieldError id="password-error" message={errors.password?.message} />
        </div>
        <Button type="submit" className="w-full" disabled={isSubmitting}>
          {isSubmitting ? 'Logging in…' : 'Log in'}
        </Button>
      </form>
      <p className="text-sm text-muted-foreground">
        No account yet?{' '}
        <Link to="/register" state={location.state} className="text-primary underline">
          Register
        </Link>
      </p>
    </AuthCard>
  )
}
