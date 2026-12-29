/** Only follow in-app paths: `//evil.com` and absolute URLs are open-redirect vectors. */
export function safeRedirectPath(candidate: unknown, fallback = '/'): string {
  if (typeof candidate !== 'string') return fallback
  if (!candidate.startsWith('/') || candidate.startsWith('//') || candidate.includes('\\')) {
    return fallback
  }
  if (candidate === '/login' || candidate === '/register') return fallback
  return candidate
}
