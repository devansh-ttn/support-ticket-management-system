import { useQueryClient } from '@tanstack/react-query'
import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'

import * as authApi from '@/features/auth/api'
import { AuthContext, type AuthContextValue, type AuthStatus } from '@/features/auth/auth-context'
import type { User } from '@/features/auth/types'
import { refreshSession, setAccessToken, setSessionLostHandler } from '@/lib/api'

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [user, setUser] = useState<User | null>(null)
  const [status, setStatus] = useState<AuthStatus>('loading')

  const clearSession = useCallback(() => {
    setAccessToken(null)
    setUser(null)
    setStatus('unauthenticated')
    queryClient.clear()
  }, [queryClient])

  // Restore the session after a reload from the refresh cookie. `refreshSession` is
  // single-flight, so React StrictMode's double effect does not rotate the token twice.
  useEffect(() => {
    let active = true
    refreshSession().then(
      (tokens) => {
        if (!active) return
        setUser(tokens.user)
        setStatus('authenticated')
      },
      () => {
        if (active) setStatus('unauthenticated')
      },
    )
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    setSessionLostHandler(clearSession)
    return () => setSessionLostHandler(null)
  }, [clearSession])

  const login = useCallback(async (credentials: authApi.Credentials) => {
    const signedIn = await authApi.login(credentials)
    setUser(signedIn)
    setStatus('authenticated')
  }, [])

  const register = useCallback(
    async (registration: authApi.Registration) => {
      await authApi.register(registration)
      await login({ email: registration.email, password: registration.password })
    },
    [login],
  )

  const logout = useCallback(async () => {
    try {
      await authApi.logout()
    } catch {
      // Offline or already expired: the local session ends either way.
    } finally {
      clearSession()
    }
  }, [clearSession])

  const value = useMemo<AuthContextValue>(
    () => ({ status, user, login, register, logout }),
    [status, user, login, register, logout],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
