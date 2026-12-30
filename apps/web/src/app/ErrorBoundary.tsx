import { Component, type ReactNode } from 'react'
import { useRouteError } from 'react-router-dom'

import { Button } from '@/components/ui/button'
import { ApiError } from '@/lib/api'

export function ErrorFallback({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const reference = error instanceof ApiError ? error.requestId : null
  return (
    <main className="mx-auto w-full max-w-md space-y-4 p-6 text-center">
      <h1 className="text-2xl font-semibold">Something went wrong</h1>
      <p role="alert" className="text-sm text-muted-foreground">
        An unexpected error stopped this page from loading. Your data is safe.
      </p>
      {reference ? <p className="text-xs text-muted-foreground">Reference: {reference}</p> : null}
      <div className="flex justify-center gap-2">
        {onRetry ? <Button onClick={onRetry}>Try again</Button> : null}
        <Button variant="outline" onClick={() => window.location.reload()}>
          Reload page
        </Button>
      </div>
    </main>
  )
}

/** Router `errorElement`: render errors inside a route land here instead of a blank page. */
export function RouteErrorFallback() {
  return <ErrorFallback error={useRouteError()} />
}

type Props = { children: ReactNode }
type State = { error: unknown; failed: boolean }

/** Last line of defence above the router (providers, layout): shows a recoverable fallback.
 * No external error tracker in v1, so the fallback UI is the whole handling. */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null, failed: false }

  static getDerivedStateFromError(error: unknown): State {
    return { error, failed: true }
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <ErrorFallback
        error={this.state.error}
        onRetry={() => this.setState({ error: null, failed: false })}
      />
    )
  }
}
