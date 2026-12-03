import { useState } from 'react'
import type { Place, TripRequest } from '../types'
import PlaceInput from './PlaceInput'

function nextHourLocal() {
  const date = new Date()
  date.setHours(date.getHours() + 1, 0, 0, 0)
  const offset = date.getTimezoneOffset() * 60_000
  return new Date(date.getTime() - offset).toISOString().slice(0, 16) // value for <input type="datetime-local">
}

type Props = { loading: boolean; onSubmit: (request: TripRequest) => void }

export default function TripForm({ loading, onSubmit }: Props) {
  const [origin, setOrigin] = useState<Place | null>(null)
  const [destination, setDestination] = useState<Place | null>(null)
  const [departure, setDeparture] = useState(nextHourLocal)
  const [load, setLoad] = useState(42000)
  const [every, setEvery] = useState<10 | 25 | 50>(25)

  const ready = origin && destination && departure && load >= 0

  function submit(event: React.FormEvent) {
    event.preventDefault()
    if (!origin || !destination) return
    onSubmit({
      origin,
      destination,
      departure: new Date(departure).toISOString(), // the browser's local time, sent as UTC
      load_lbs: load,
      checkpoint_miles: every,
    })
  }

  return (
    <form className="trip-form" onSubmit={submit}>
      <PlaceInput label="Origin" value={origin} onChange={setOrigin} placeholder="e.g. Chicago, Illinois" />
      <PlaceInput label="Destination" value={destination} onChange={setDestination} placeholder="e.g. Dallas, Texas" />

      <div className="row">
        <label className="field">
          <span>Departure</span>
          <input type="datetime-local" value={departure} onChange={(e) => setDeparture(e.target.value)} required />
        </label>
        <label className="field">
          <span>Load (lb)</span>
          <input
            type="number"
            min={0}
            step={500}
            value={load}
            onChange={(e) => setLoad(Number(e.target.value))}
            required
          />
        </label>
      </div>

      <div className="field">
        <span>Check weather every</span>
        <div className="segmented" role="radiogroup">
          {([10, 25, 50] as const).map((miles) => (
            <button
              type="button"
              key={miles}
              role="radio"
              aria-checked={every === miles}
              className={every === miles ? 'selected' : ''}
              onClick={() => setEvery(miles)}
            >
              {miles} mi
            </button>
          ))}
        </div>
      </div>

      <button className="primary" type="submit" disabled={!ready || loading}>
        {loading ? 'Checking routes and weather…' : 'Find the safest route'}
      </button>
      {!ready && !loading && <p className="hint">Pick origin and destination from the suggestions.</p>}
    </form>
  )
}
