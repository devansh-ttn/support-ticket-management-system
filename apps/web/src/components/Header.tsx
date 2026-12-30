import { Menu, X } from 'lucide-react'
import { useState } from 'react'
import { NavLink } from 'react-router-dom'

import { HeaderSearch } from '@/components/HeaderSearch'
import { Button } from '@/components/ui/button'
import { useAuth } from '@/features/auth/auth-context'
import { ThemeToggle } from '@/features/theme/ThemeToggle'
import { cn } from '@/lib/utils'

const linkClass = ({ isActive }: { isActive: boolean }) =>
  cn(
    'rounded-md px-2 py-1 text-sm outline-none hover:bg-muted',
    'focus-visible:ring-3 focus-visible:ring-ring/50',
    isActive && 'bg-muted font-medium',
  )

export function Header() {
  const { user, logout } = useAuth()
  const [pending, setPending] = useState(false)
  const [open, setOpen] = useState(false)

  if (!user) return null
  const staff = user.role !== 'user'
  const close = () => setOpen(false)
  const links = (
    <>
      <NavLink to="/" end className={linkClass} onClick={close}>
        Dashboard
      </NavLink>
      {staff && (
        <NavLink to="/kanban" className={linkClass} onClick={close}>
          Board
        </NavLink>
      )}
    </>
  )

  return (
    <header className="sticky top-0 z-20 border-b bg-background">
      <div className="flex items-center justify-between gap-3 px-4 py-3 md:px-6">
        <div className="flex items-center gap-3">
          <Button
            variant="outline"
            size="icon"
            className="md:hidden"
            aria-label={open ? 'Close menu' : 'Open menu'}
            aria-expanded={open}
            aria-controls="mobile-nav"
            onClick={() => setOpen((value) => !value)}
          >
            {open ? <X /> : <Menu />}
          </Button>
          <span className="font-semibold">Support Tickets</span>
          <nav aria-label="Main" className="hidden items-center gap-1 md:flex">
            {links}
          </nav>
        </div>
        <div className="hidden md:block">
          <HeaderSearch />
        </div>
        <div className="flex items-center gap-3 text-sm">
          <ThemeToggle />
          <span className="hidden sm:inline">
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
      </div>
      {open && (
        <nav
          id="mobile-nav"
          aria-label="Mobile"
          className="flex flex-col gap-2 border-t px-4 py-3 md:hidden"
        >
          <HeaderSearch />
          {links}
        </nav>
      )}
    </header>
  )
}
