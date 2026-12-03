import type { Place, TripPlan, TripRequest } from './types'

async function readError(response: Response) {
  try {
    const body = await response.json()
    if (body.error) return body.error as string
    // DRF validation errors: { field: ["message"] }
    return Object.entries(body)
      .map(([field, messages]) => `${field}: ${([] as string[]).concat(messages as string[]).join(' ')}`)
      .join('\n')
  } catch {
    return `Request failed (${response.status})`
  }
}

export async function searchPlaces(query: string, signal?: AbortSignal): Promise<Place[]> {
  const response = await fetch(`/api/places/?q=${encodeURIComponent(query)}`, { signal })
  if (!response.ok) throw new Error(await readError(response))
  return response.json()
}

export async function planTrip(request: TripRequest): Promise<TripPlan> {
  const response = await fetch('/api/plan/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  })
  if (!response.ok) throw new Error(await readError(response))
  return response.json()
}
