export type Place = { label: string; lat: number; lon: number }

export type LevelName = 'Low' | 'Moderate' | 'High' | 'Severe' | 'No Travel'

export type Weather = { wind: number; gust: number; rain: number; snow: number }

export type Checkpoint = {
  mile: number
  lat: number
  lon: number
  eta: string
  covers_miles: number
  weather: Weather
  level: number
  level_name: LevelName
  reasons: string[]
}

export type RouteSummary = {
  distance_miles: number
  duration_hours: number
  miles_by_level: Record<LevelName, number>
  average_risk: number
  worst_level: LevelName
}

export type RouteOption = {
  id: number
  name: string
  path: [number, number, number][] // lat, lon, mile
  summary: RouteSummary
  checkpoints: Checkpoint[]
  recommended: boolean
  safe_to_travel: boolean
}

export type HeatFrame = { hour: number; time: string; points: [number, number, number][] } // lat, lon, level

export type TripPlan = {
  departure: string
  load_lbs: number
  routes: RouteOption[]
  recommended_route: number
  heatmap: HeatFrame[]
  weather_grid_deg: number
}

export type TripRequest = {
  origin: Place
  destination: Place
  departure: string
  load_lbs: number
  checkpoint_miles: 10 | 25 | 50
}
