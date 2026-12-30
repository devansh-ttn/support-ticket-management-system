import { useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'

import { Input } from '@/components/ui/input'
import { paramsFromUrl, paramsToUrl } from '@/features/tickets/list-params'

export const SEARCH_DEBOUNCE_MS = 300

/** Header search box. The URL is the source of truth; typing updates it after a short pause. */
export function HeaderSearch() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const urlTerm = paramsFromUrl(searchParams).search
  // `draft` holds what the user is typing until it is committed to the URL.
  const [draft, setDraft] = useState<string | null>(null)
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined)

  useEffect(() => () => clearTimeout(timer.current), [])

  function onChange(value: string) {
    setDraft(value)
    clearTimeout(timer.current)
    timer.current = setTimeout(() => {
      const next = paramsFromUrl(searchParams)
      // A new search always starts from the first page.
      navigate(
        { pathname: '/', search: paramsToUrl({ ...next, search: value.trim(), page: 1 }).toString() },
        { replace: true },
      )
      setDraft(null)
    }, SEARCH_DEBOUNCE_MS)
  }

  return (
    <Input
      type="search"
      aria-label="Search tickets"
      placeholder="Search tickets…"
      className="w-40 sm:w-64"
      value={draft ?? urlTerm}
      onChange={(event) => onChange(event.target.value)}
    />
  )
}
