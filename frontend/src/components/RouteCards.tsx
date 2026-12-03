import { LEVELS, formatDuration, levelColor } from '../risk'
import type { RouteOption } from '../types'

type Props = { routes: RouteOption[]; selectedId: number; onSelect: (id: number) => void }

function RiskBar({ route }: { route: RouteOption }) {
  const total = route.summary.distance_miles || 1
  return (
    <div className="risk-bar" aria-label="Miles by risk level">
      {LEVELS.map((name, level) => {
        const miles = route.summary.miles_by_level[name]
        if (!miles) return null
        return (
          <span
            key={name}
            style={{ width: `${(miles / total) * 100}%`, background: levelColor(level) }}
            title={`${name}: ${miles} mi`}
          />
        )
      })}
    </div>
  )
}

export default function RouteCards({ routes, selectedId, onSelect }: Props) {
  return (
    <div className="route-cards">
      {routes.map((route) => {
        const { summary } = route
        const risky = LEVELS.slice(2).filter((name) => summary.miles_by_level[name] > 0)
        return (
          <button
            key={route.id}
            className={`route-card ${route.id === selectedId ? 'selected' : ''}`}
            onClick={() => onSelect(route.id)}
          >
            <div className="route-card-head">
              <strong>{route.name}</strong>
              {route.recommended && <span className="badge">Recommended</span>}
              {!route.safe_to_travel && <span className="badge danger">No Travel stretch</span>}
            </div>
            <div className="route-stats">
              <span>{formatDuration(summary.duration_hours)}</span>
              <span>{summary.distance_miles.toLocaleString()} mi</span>
              <span>avg risk {summary.average_risk.toFixed(2)}</span>
            </div>
            <RiskBar route={route} />
            <div className="route-risk-text">
              {risky.length === 0
                ? 'No High, Severe or No Travel miles'
                : risky.map((name) => `${summary.miles_by_level[name]} mi ${name}`).join(' · ')}
            </div>
          </button>
        )
      })}
    </div>
  )
}
