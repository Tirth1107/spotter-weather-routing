import type { LevelName } from './types'

export const LEVELS: LevelName[] = ['Low', 'Moderate', 'High', 'Severe', 'No Travel']

export const LEVEL_COLORS = ['#16a34a', '#eab308', '#f97316', '#dc2626', '#7e22ce']

export const levelColor = (level: number) => LEVEL_COLORS[level] ?? '#64748b'

export const ROUTE_COLORS = ['#2563eb', '#0891b2', '#9333ea']

export function formatDuration(hours: number) {
  const h = Math.floor(hours)
  const m = Math.round((hours - h) * 60)
  return m === 60 ? `${h + 1} h` : `${h} h ${m} min`
}

export function formatTime(iso: string) {
  return new Date(iso).toLocaleString(undefined, {
    weekday: 'short',
    hour: 'numeric',
    minute: '2-digit',
    timeZoneName: 'short',
  })
}
