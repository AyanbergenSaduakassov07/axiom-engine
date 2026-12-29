import type { Tool } from './Plan'
import type { Sizes } from './sizes'

/** The sizes the active tool will draw with, like Revit's options bar. */
export default function Options({ tool, sizes, onChange }: { tool: Tool; sizes: Sizes; onChange: (s: Sizes) => void }) {
  if (!(tool in sizes)) return null
  const values = sizes[tool as keyof Sizes]
  // a wall height is only sent when typed here; empty means the level height
  const keys = tool === 'wall' ? ['thickness', 'height'] : Object.keys(values)
  const set = (key: string, text: string) => {
    const next = { ...values, [key]: Number(text) / 1000 }
    if (key === 'height' && tool === 'wall' && !text) delete next[key]
    onChange({ ...sizes, [tool]: next })
  }
  return (
    <div className="options" role="group" aria-label="Tool options">
      <strong>{tool}</strong>
      {keys.map((key) => (
        <label key={key}>
          {key} mm
          <input
            type="number"
            step="10"
            value={key in values ? Math.round(values[key] * 1000) : ''}
            placeholder="level"
            onChange={(e) => set(key, e.target.value)}
          />
        </label>
      ))}
    </div>
  )
}
