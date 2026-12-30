import { Link } from 'react-router-dom'

function StatusPage({ title, message }: { title: string; message: string }) {
  return (
    <main className="mx-auto w-full max-w-md space-y-3 p-6 text-center">
      <h1 className="text-2xl font-semibold">{title}</h1>
      <p role="alert" className="text-sm text-muted-foreground">
        {message}
      </p>
      <Link to="/" className="text-sm text-primary underline">
        Back to home
      </Link>
    </main>
  )
}

export function NotFoundPage() {
  return (
    <StatusPage title="Page not found" message="The page you are looking for does not exist." />
  )
}

export function ForbiddenPage() {
  return (
    <StatusPage title="Access denied" message="You do not have permission to view this page." />
  )
}
