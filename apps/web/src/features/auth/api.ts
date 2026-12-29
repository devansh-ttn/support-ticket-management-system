import { CSRF_HEADER, apiPost, setAccessToken } from '@/lib/api'
import type { TokenResponse, User } from '@/features/auth/types'

export type Credentials = { email: string; password: string }
export type Registration = Credentials & { name: string }

export async function login(credentials: Credentials): Promise<User> {
  const tokens = await apiPost<TokenResponse>('/auth/login', credentials, { authenticated: false })
  setAccessToken(tokens.access_token)
  return tokens.user
}

export function register(registration: Registration): Promise<User> {
  return apiPost<User>('/auth/register', registration, { authenticated: false })
}

export async function logout(): Promise<void> {
  try {
    await apiPost('/auth/logout', undefined, { authenticated: false, headers: CSRF_HEADER })
  } finally {
    setAccessToken(null)
  }
}
