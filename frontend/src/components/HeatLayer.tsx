import L from 'leaflet'
import { useEffect, useMemo, useRef } from 'react'
import { useMap } from 'react-leaflet'
import { levelColor } from '../risk'
import type { HeatFrame } from '../types'

type Props = { frames: HeatFrame[]; hour: number; cellSize: number; visible: boolean }

const PANE = 'weather-heat'

/**
 * Each forecast grid cell is a colored rectangle on its own canvas; the pane is blurred so the
 * cells blend into a heatmap. Rectangles are created once per trip and only recolored when the
 * slider moves, which keeps scrubbing through 48 hours smooth.
 */
export default function HeatLayer({ frames, hour, cellSize, visible }: Props) {
  const map = useMap()
  const cellsRef = useRef(new Map<string, L.Rectangle>())

  const cellKeys = useMemo(() => {
    const keys = new Set<string>()
    for (const frame of frames) for (const [lat, lon] of frame.points) keys.add(`${lat},${lon}`)
    return [...keys]
  }, [frames])

  useEffect(() => {
    if (!map.getPane(PANE)) {
      const pane = map.createPane(PANE)
      pane.style.zIndex = '350' // under the routes (overlayPane is 400)
      pane.style.pointerEvents = 'none'
    }
    const renderer = L.canvas({ pane: PANE, padding: 0.5 })
    const group = L.layerGroup()
    const half = cellSize / 2
    const cells = new Map<string, L.Rectangle>()
    for (const key of cellKeys) {
      const [lat, lon] = key.split(',').map(Number)
      const rect = L.rectangle(
        [
          [lat - half, lon - half],
          [lat + half, lon + half],
        ],
        { renderer, stroke: false, fillOpacity: 0, interactive: false },
      )
      cells.set(key, rect)
      group.addLayer(rect)
    }
    cellsRef.current = cells
    group.addTo(map)
    return () => {
      group.remove()
    }
  }, [map, cellKeys, cellSize])

  useEffect(() => {
    const pane = map.getPane(PANE)
    if (pane) pane.style.display = visible ? '' : 'none'
  }, [map, visible])

  useEffect(() => {
    const frame = frames[hour]
    if (!frame) return
    const levels = new Map(frame.points.map(([lat, lon, level]) => [`${lat},${lon}`, level]))
    for (const [key, rect] of cellsRef.current) {
      const level = levels.get(key)
      rect.setStyle(
        level === undefined
          ? { fillOpacity: 0 }
          : { fillColor: levelColor(level), fillOpacity: level === 0 ? 0.25 : 0.55 },
      )
    }
  }, [frames, hour, cellKeys])

  return null
}
