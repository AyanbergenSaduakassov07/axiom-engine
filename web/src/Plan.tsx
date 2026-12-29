import type { Diff, Element, Model, Point } from './api'

type Mark = 'added' | 'changed' | 'removed' | undefined

function opening(el: Element, wall: Element): [Point, Point] {
  const [ax, ay] = wall.start!
  const [bx, by] = wall.end!
  const length = Math.hypot(bx - ax, by - ay)
  const at = (d: number): Point => [ax + ((bx - ax) * d) / length, ay + ((by - ay) * d) / length]
  return [at(el.offset!), at(el.offset! + el.width!)]
}

function Shape({ id, el, model, mark }: { id: string; el: Element; model: Model; mark: Mark }) {
  const cls = `el ${el.type} ${mark ?? ''}`
  const title = <title>{`${mark ? `${mark}: ` : ''}${el.type} ${el.name ?? id}`}</title>
  if (el.points) {
    const cx = el.points.reduce((s, p) => s + p[0], 0) / el.points.length
    const cy = el.points.reduce((s, p) => s + p[1], 0) / el.points.length
    return (
      <g className={cls}>
        {title}
        <polygon points={el.points.map(([x, y]) => `${x},${-y}`).join(' ')} />
        {el.type === 'space' && (
          <text x={cx} y={-cy}>
            {el.name}
          </text>
        )}
      </g>
    )
  }
  const host = el.wall ? model.elements[el.wall] : undefined
  const ends = el.start ? [el.start, el.end!] : host ? opening(el, host) : undefined
  if (!ends) return null
  const [[x1, y1], [x2, y2]] = ends
  return (
    <g className={cls}>
      {title}
      <line x1={x1} y1={-y1} x2={x2} y2={-y2} />
      {mark && (
        <text className="symbol" x={(x1 + x2) / 2} y={-(y1 + y2) / 2}>
          {mark === 'added' ? '+' : mark === 'changed' ? '~' : '×'}
        </text>
      )}
    </g>
  )
}

const ORDER = ['slab', 'roof', 'space', 'wall', 'door', 'window']

export default function Plan({ model, before, diff }: { model: Model; before?: Model; diff?: Diff }) {
  const levels = Object.keys(model.elements).filter((k) => model.elements[k].type === 'level')
  const removed = (diff?.removed ?? []).map((id) => [id, before!.elements[id]] as const)
  const all = [...Object.entries(model.elements), ...removed].filter(([, el]) => el.type !== 'level')
  const points = all.flatMap(([, el]) => el.points ?? (el.start ? [el.start, el.end!] : []))
  if (!points.length) return <p className="empty">The model is empty.</p>
  const xs = points.map((p) => p[0])
  const ys = points.map((p) => -p[1])
  const box = [Math.min(...xs) - 1, Math.min(...ys) - 1, Math.max(...xs) - Math.min(...xs) + 2, Math.max(...ys) - Math.min(...ys) + 2]
  const mark = (id: string): Mark =>
    (['added', 'changed', 'removed'] as const).find((k) => diff?.[k].includes(id))
  const levelOf = (el: Element) =>
    el.level ?? (el.wall ? (model.elements[el.wall] ?? before?.elements[el.wall])?.level : undefined)
  return (
    <>
      {[...new Set([...levels, ...all.map(([, el]) => levelOf(el)!)])].map((level) => (
        <figure key={level}>
          <figcaption>{level}</figcaption>
          <svg viewBox={box.join(' ')} role="img" aria-label={`Plan of ${level}`}>
            {all
              .filter(([, el]) => levelOf(el) === level)
              .sort(([, a], [, b]) => ORDER.indexOf(a.type) - ORDER.indexOf(b.type))
              .map(([id, el]) => (
                <Shape key={id} id={id} el={el} model={diff?.removed.includes(id) ? before! : model} mark={mark(id)} />
              ))}
          </svg>
        </figure>
      ))}
    </>
  )
}
