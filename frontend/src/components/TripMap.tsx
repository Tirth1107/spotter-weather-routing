import L from 'leaflet'
import { useEffect, useMemo } from 'react'
import { CircleMarker, MapContainer, Marker, Polyline, TileLayer, Tooltip, useMap } from 'react-leaflet'
import { formatTime, levelColor } from '../risk'
import type { Checkpoint, RouteOption, TripPlan } from '../types'
import HeatLayer from './HeatLayer'

type Props = {
  plan: TripPlan | null
  selectedId: number
  onSelect: (id: number) => void
  hour: number
  showHeat: boolean
  cellSize: number
}

const truckIcon = L.divIcon({ className: 'truck-icon', html: '🚚', iconSize: [28, 28], iconAnchor: [14, 14] })

function FitToRoutes({ routes }: { routes: RouteOption[] }) {
  const map = useMap()
  useEffect(() => {
    if (routes.length === 0) return
    const bounds = L.latLngBounds(routes.flatMap((r) => r.path.map(([lat, lon]) => [lat, lon] as [number, number])))
    map.fitBounds(bounds, { padding: [30, 30] })
  }, [map, routes])
  return null
}

/** Split the route line into stretches, one per checkpoint, colored by that checkpoint's risk. */
function riskStretches(route: RouteOption) {
  const stretches: { level: number; points: [number, number][] }[] = []
  let index = 0
  for (const [i, checkpoint] of route.checkpoints.entries()) {
    const end = route.checkpoints[i + 1]?.mile ?? Infinity
    const points: [number, number][] = []
    while (index < route.path.length && route.path[index][2] <= end) {
      points.push([route.path[index][0], route.path[index][1]])
      index++
    }
    if (index < route.path.length) points.push([route.path[index][0], route.path[index][1]]) // close the gap
    if (points.length > 1) stretches.push({ level: checkpoint.level, points })
  }
  return stretches
}

/** Where the truck is on the route `hour` hours after departure. */
function truckPosition(route: RouteOption, departure: string, hour: number): [number, number] | null {
  const time = new Date(departure).getTime() + hour * 3_600_000
  const checkpoints = route.checkpoints
  if (time >= new Date(checkpoints[checkpoints.length - 1].eta).getTime()) return null
  for (let i = 1; i < checkpoints.length; i++) {
    const a = checkpoints[i - 1]
    const b = checkpoints[i]
    const ta = new Date(a.eta).getTime()
    const tb = new Date(b.eta).getTime()
    if (time <= tb) {
      const t = tb === ta ? 0 : (time - ta) / (tb - ta)
      return [a.lat + (b.lat - a.lat) * t, a.lon + (b.lon - a.lon) * t]
    }
  }
  return null
}

function CheckpointTooltip({ checkpoint }: { checkpoint: Checkpoint }) {
  const { weather } = checkpoint
  return (
    <div className="cp-tooltip">
      <strong style={{ color: levelColor(checkpoint.level) }}>{checkpoint.level_name}</strong>
      {checkpoint.reasons.length > 0 && <span> ({checkpoint.reasons.join(', ')})</span>}
      <div>Mile {checkpoint.mile} · ETA {formatTime(checkpoint.eta)}</div>
      <div>
        Wind {weather.wind.toFixed(0)} mph (gusts {weather.gust.toFixed(0)}) · Rain {weather.rain.toFixed(2)} in/h · Snow{' '}
        {weather.snow.toFixed(2)} in/h
      </div>
    </div>
  )
}

export default function TripMap({ plan, selectedId, onSelect, hour, showHeat, cellSize }: Props) {
  const routes = plan?.routes ?? []
  const selected = routes.find((r) => r.id === selectedId)
  const stretches = useMemo(() => (selected ? riskStretches(selected) : []), [selected])
  const truck = selected && plan ? truckPosition(selected, plan.departure, hour) : null

  return (
    <MapContainer center={[39.5, -98.35]} zoom={4} className="map" preferCanvas>
      <TileLayer
        url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}"
        attribution="Tiles &copy; Esri &mdash; Esri, HERE, Garmin, OpenStreetMap contributors"
        maxZoom={18}
      />
      {plan && <HeatLayer frames={plan.heatmap} hour={hour} cellSize={cellSize} visible={showHeat} />}
      <FitToRoutes routes={routes} />

      {routes
        .filter((r) => r.id !== selectedId)
        .map((route) => (
          <Polyline
            key={route.id}
            positions={route.path.map(([lat, lon]) => [lat, lon] as [number, number])}
            pathOptions={{ color: '#475569', weight: 5, opacity: 0.55, dashArray: '8 8' }}
            eventHandlers={{ click: () => onSelect(route.id) }}
          >
            <Tooltip sticky>{route.name} · click to select</Tooltip>
          </Polyline>
        ))}

      {stretches.map((stretch, i) => (
        <Polyline
          key={`${selectedId}-${i}`}
          positions={stretch.points}
          pathOptions={{ color: levelColor(stretch.level), weight: 7, opacity: 0.95 }}
        />
      ))}

      {selected?.checkpoints.map((checkpoint) => (
        <CircleMarker
          key={`${selectedId}-${checkpoint.mile}`}
          center={[checkpoint.lat, checkpoint.lon]}
          radius={5}
          pathOptions={{ color: '#fff', weight: 1.5, fillColor: levelColor(checkpoint.level), fillOpacity: 1 }}
        >
          <Tooltip>
            <CheckpointTooltip checkpoint={checkpoint} />
          </Tooltip>
        </CircleMarker>
      ))}

      {truck && (
        <Marker position={truck} icon={truckIcon}>
          <Tooltip>Truck at +{hour} h</Tooltip>
        </Marker>
      )}
    </MapContainer>
  )
}
