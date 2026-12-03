import { useEffect, useState } from 'react'
import { formatTime } from '../risk'
import type { HeatFrame } from '../types'

type Props = {
  frames: HeatFrame[]
  departure: string
  hour: number
  onChange: (hour: number) => void
  showHeat: boolean
  onToggleHeat: (show: boolean) => void
}

export default function ForecastSlider({ frames, departure, hour, onChange, showHeat, onToggleHeat }: Props) {
  const [playing, setPlaying] = useState(false)
  const last = frames.length - 1

  useEffect(() => {
    if (!playing) return
    const timer = setInterval(() => onChange(hour >= last ? 0 : hour + 1), 350)
    return () => clearInterval(timer)
  }, [playing, hour, last, onChange])

  if (frames.length === 0) return null
  return (
    <div className="forecast-slider">
      <div className="slider-top">
        <label className="toggle">
          <input type="checkbox" checked={showHeat} onChange={(e) => onToggleHeat(e.target.checked)} />
          Weather heatmap
        </label>
        <span className="slider-time">
          +{hour} h · {formatTime(new Date(new Date(departure).getTime() + hour * 3_600_000).toISOString())}
        </span>
      </div>
      <div className="slider-row">
        <button type="button" className="play" onClick={() => setPlaying((p) => !p)} aria-label={playing ? 'Pause' : 'Play'}>
          {playing ? '❚❚' : '▶'}
        </button>
        <input
          type="range"
          min={0}
          max={last}
          value={hour}
          onChange={(e) => {
            setPlaying(false)
            onChange(Number(e.target.value))
          }}
          aria-label="Hours after departure"
        />
      </div>
    </div>
  )
}
