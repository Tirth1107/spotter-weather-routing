import { useCallback, useState } from 'react'
import { planTrip } from './api'
import ForecastSlider from './components/ForecastSlider'
import Legend from './components/Legend'
import RouteCards from './components/RouteCards'
import TripForm from './components/TripForm'
import TripMap from './components/TripMap'
import { formatDuration } from './risk'
import type { TripPlan, TripRequest } from './types'

export default function App() {
  const [plan, setPlan] = useState<TripPlan | null>(null)
  const [selectedId, setSelectedId] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [hour, setHour] = useState(0)
  const [showHeat, setShowHeat] = useState(true)

  const handleSubmit = useCallback(async (request: TripRequest) => {
    setLoading(true)
    setError('')
    try {
      const result = await planTrip(request)
      setPlan(result)
      setSelectedId(result.recommended_route)
      setHour(0)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Something went wrong.')
    } finally {
      setLoading(false)
    }
  }, [])

  const recommended = plan?.routes.find((r) => r.recommended)

  return (
    <div className="layout">
      <aside className="sidebar">
        <header>
          <h1>Weather-Aware Truck Routing</h1>
          <p>Compare three routes by weather risk along the way, for your load and departure time.</p>
        </header>

        <TripForm loading={loading} onSubmit={handleSubmit} />
        {error && <div className="error">{error}</div>}

        {plan && recommended && (
          <section className="results">
            <div className="recommendation">
              <strong>{recommended.name} is recommended</strong>
              <span>
                {formatDuration(recommended.summary.duration_hours)}, worst weather: {recommended.summary.worst_level}
              </span>
              {!recommended.safe_to_travel && (
                <span className="warning">Every route has a No Travel stretch. Consider a later departure.</span>
              )}
            </div>
            <RouteCards routes={plan.routes} selectedId={selectedId} onSelect={setSelectedId} />
            <p className="hint">
              Hover a checkpoint on the map for its ETA and weather. Recommendation order: fewest No Travel, Severe,
              then High miles, then lowest average risk, then shortest time.
            </p>
          </section>
        )}
      </aside>

      <main className="map-area">
        <TripMap
          plan={plan}
          selectedId={selectedId}
          onSelect={setSelectedId}
          hour={hour}
          showHeat={showHeat}
          cellSize={plan?.weather_grid_deg ?? 0.6}
        />
        <div className="map-overlay">
          <Legend />
          {plan && (
            <ForecastSlider
              frames={plan.heatmap}
              departure={plan.departure}
              hour={hour}
              onChange={setHour}
              showHeat={showHeat}
              onToggleHeat={setShowHeat}
            />
          )}
        </div>
        {loading && <div className="map-loading">Fetching routes and forecasts…</div>}
      </main>
    </div>
  )
}
