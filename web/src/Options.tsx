import type { Tool } from './Plan'
import type { Sizes } from './sizes'

/** The sizes the active tool will draw with, like Revit's options bar. */
export default function Options({ tool, sizes, onChange }: { tool: Tool; sizes: Sizes; onChange: (s: Sizes) => void }) {
  if (!(tool in sizes)) return null
  return (
    <div className="options" role="group" aria-label="Tool options">
      <strong>{tool}</strong>
      {Object.entries(sizes[tool as keyof Sizes]).map(([key, value]) => (
        <label key={key}>
          {key} mm
          <input
            type="number"
            step="10"
            value={Math.round(value * 1000)}
            onChange={(e) => onChange({ ...sizes, [tool]: { ...sizes[tool as keyof Sizes], [key]: Number(e.target.value) / 1000 } })}
          />
        </label>
      ))}
    </div>
  )
}
