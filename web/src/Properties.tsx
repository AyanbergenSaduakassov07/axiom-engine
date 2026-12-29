import type { Element } from './api'

// shown in millimetres, the unit used on construction drawings
const LENGTHS = ['thickness', 'height', 'width', 'offset', 'sill', 'depth']
const EDITABLE: Record<string, string[]> = {
  column: ['width', 'depth', 'height'],
  beam: ['width', 'depth'],
  stair: ['width'],
  wall: ['thickness', 'height'],
  slab: ['thickness'],
  roof: ['thickness'],
  door: ['width', 'height', 'offset'],
  window: ['width', 'height', 'offset', 'sill'],
}
const DEFAULTS: Record<string, Record<string, number>> = {
  door: { width: 0.9, height: 2.1 },
  window: { width: 1.5, height: 1.5, sill: 0.9 },
}

type Props = { id: string; element: Element; onChange: (operation: Record<string, unknown>) => void }

export default function Properties({ id, element, onChange }: Props) {
  const editable = EDITABLE[element.type] ?? []
  const values: Record<string, unknown> = { ...DEFAULTS[element.type], ...element }
  const names = [...new Set([...Object.keys(values), ...editable, 'name'])].filter((k) => k !== 'type')

  const commit = (key: string, text: string, shown: string) => {
    if (text === shown) return // untouched: saving it would store the rounded value
    if (key === 'name') {
      if (text.trim() && text !== element.name) onChange({ op: 'property.set', id, name: 'name', value: text.trim() })
      return
    }
    const metres = Number(text) / 1000
    if (text && Number.isFinite(metres) && metres !== values[key]) onChange({ op: 'element.set', id, [key]: metres })
  }

  return (
    <dl>
      <dt>type</dt>
      <dd>{element.type}</dd>
      <dt>id</dt>
      <dd>{id}</dd>
      {names.map((key) => {
        const value = values[key]
        const shown = typeof value === 'number' && LENGTHS.includes(key) ? String(Math.round(value * 1000)) : typeof value === 'object' ? JSON.stringify(value) : String(value ?? '')
        return (
          <div key={key}>
            <dt>
              {key}
              {LENGTHS.includes(key) ? ' mm' : ''}
            </dt>
            <dd>
              {key === 'name' || editable.includes(key) ? (
                <input
                  key={`${id} ${key} ${shown}`}
                  aria-label={key}
                  defaultValue={shown}
                  inputMode={key === 'name' ? 'text' : 'numeric'}
                  onBlur={(e) => commit(key, e.target.value, shown)}
                  onKeyDown={(e) => e.key === 'Enter' && e.currentTarget.blur()}
                />
              ) : (
                shown
              )}
            </dd>
          </div>
        )
      })}
    </dl>
  )
}
