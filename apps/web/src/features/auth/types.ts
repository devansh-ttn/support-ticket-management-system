export type Role = 'user' | 'agent' | 'admin'

export type User = {
  id: string
  name: string
  email: string
  role: Role
  created_at: string
}

export type TokenResponse = {
  access_token: string
  token_type: string
  expires_in: number
  user: User
}
