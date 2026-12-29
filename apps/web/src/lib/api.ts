export type ApiSuccess<T> = { success: true; data: T }

export async function apiGet<T>(path: string): Promise<T> {
  const response = await fetch(`/api/v1${path}`)
  if (!response.ok) {
    throw new Error(`Request failed with status ${response.status}`)
  }
  const body = (await response.json()) as ApiSuccess<T>
  return body.data
}
