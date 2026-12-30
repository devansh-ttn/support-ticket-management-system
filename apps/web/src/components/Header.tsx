import { useState } from 'react'

import { HeaderSearch } from '@/components/HeaderSearch'
import { Button } from '@/components/ui/button'
import { useAuth } from '@/features/auth/auth-context'

export function Header() {
  const { user, logout } = useAuth()
  const [pending, setPending] = useState(false)

  if (!user) return null
  return (
    <header className="flex items-center justify-between gap-3 border-b px-6 py-3">
      <span className="font-semibold">Support Tickets</span>
      <HeaderSearch />
      <div className="flex items-center gap-3 text-sm">
        <span>
          {user.name} <span className="text-muted-foreground">({user.role})</span>
        </span>
        <Button
          variant="outline"
          size="sm"
          disabled={pending}
          onClick={() => {
            setPending(true)
            void logout()
          }}
        >
          Log out
        </Button>
      </div>
    </header>
  )
}
