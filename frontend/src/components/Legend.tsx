import { LEVELS, levelColor } from '../risk'

export default function Legend() {
  return (
    <div className="legend">
      {LEVELS.map((name, level) => (
        <span key={name}>
          <i style={{ background: levelColor(level) }} />
          {name}
        </span>
      ))}
    </div>
  )
}
