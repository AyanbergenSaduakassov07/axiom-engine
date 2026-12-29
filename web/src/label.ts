import type { Element } from './api'

const LENGTHS = ['thickness', 'height', 'width', 'offset', 'sill', 'depth']

/** "Wall 2" rather than wall_3fa1c2, counted per type in model order. A given name wins. */
export function labels(elements: Record<string, Element>): Record<string, string> {
  const count: Record<string, number> = {}
  return Object.fromEntries(
    Object.entries(elements).map(([id, { type, name }]) => {
      count[type] = (count[type] ?? 0) + 1
      const kind = type[0].toUpperCase() + type.slice(1)
      if (type === 'grid') return [id, `Grid ${name ?? count[type]}`]
      return [id, name ?? `${kind} ${count[type]}`]
    }),
  )
}

/** A property value as a drawing would state it: millimetres, and names instead of ids. */
export function readable(key: string, value: unknown, names: Record<string, string>): string {
  if (value === undefined) return 'unset'
  if (typeof value === 'number' && LENGTHS.includes(key)) return `${Math.round(value * 1000)} mm`
  if (typeof value === 'string') return names[value] ?? value
  return JSON.stringify(value)
}
