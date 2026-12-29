import { useEffect, useRef, useState, type PointerEvent as ReactPointerEvent, type ReactNode } from 'react'
import type { Sizes } from './sizes'
import { bubbles, letters, RADIUS } from './bubbles'
import type { Diff, Element, Model, Point } from './api'

export type Tool = 'select' | 'wall' | 'door' | 'window' | 'column' | 'beam' | 'stair' | 'axis' | 'move' | 'copy' | 'rotate' | 'mirror' | 'offset' | 'trim' | 'opening' | 'measure'
type Mark = 'added' | 'changed' | 'removed' | undefined

type Props = {
  model: Model
  before?: Model
  diff?: Diff
  level: string
  tool: Tool
  fit: number
  hidden: Set<string>
  selected: string
  onSelect: (id: string) => void
  onDraw: (operation: Record<string, unknown>) => void
  onCursor: (text: string) => void
  sizes: Sizes
}

const ORDER = ['slab', 'roof', 'opening', 'space', 'stair', 'wall', 'door', 'window', 'column', 'beam']
const DRAGS = ['wall', 'beam', 'stair', 'axis', 'move', 'copy', 'rotate', 'mirror', 'opening', 'measure'] // tools that take two points

/** Where two axes cross, for snapping. */
function crossing(a: Element, b: Element): Point | undefined {
  const [[x1, y1], [x2, y2], [x3, y3], [x4, y4]] = [a.start!, a.end!, b.start!, b.end!]
  const d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
  if (Math.abs(d) < 1e-9) return undefined
  const t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / d
  return [x1 + t * (x2 - x1), y1 + t * (y2 - y1)]
}

/** Vertical axes are numbered and horizontal ones lettered. */
function axisName(model: Model, [ax, ay]: Point, [bx, by]: Point) {
  const used = new Set(Object.values(model.elements).filter((e) => e.type === 'grid').map((e) => e.name))
  const vertical = Math.abs(by - ay) > Math.abs(bx - ax)
  const name = (i: number) => (vertical ? String(i + 1) : letters(i))
  let i = 0
  while (used.has(name(i))) i += 1
  return name(i)
}
const newId = (kind: string) => `${kind}_${crypto.randomUUID().slice(0, 6)}`
const round = (v: number) => Math.round(v * 10) / 10
const mm = (metres: number) => Math.round(metres * 1000)

function opening(el: Element, wall: Element): [Point, Point] {
  const [[ax, ay], [bx, by]] = [wall.start!, wall.end!]
  const length = Math.hypot(bx - ax, by - ay)
  const at = (d: number): Point => [ax + ((bx - ax) * d) / length, ay + ((by - ay) * d) / length]
  return [at(el.offset!), at(el.offset! + el.width!)]
}

/** Nearest wall to a point, with the distance along it. */
function hitWall(model: Model, level: string, [x, y]: Point) {
  let best: { id: string; along: number; length: number; gap: number } | undefined
  for (const [id, el] of Object.entries(model.elements)) {
    if (el.type !== 'wall' || el.level !== level) continue
    const [[ax, ay], [bx, by]] = [el.start!, el.end!]
    const length = Math.hypot(bx - ax, by - ay)
    const along = Math.max(0, Math.min(length, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / length))
    const gap = Math.hypot(x - ax - ((bx - ax) * along) / length, y - ay - ((by - ay) * along) / length)
    if (gap < 0.5 && (!best || gap < best.gap)) best = { id, along, length, gap }
  }
  return best
}

/** The floor or roof slab on a level that contains a point. */
function hitSlab(model: Model, level: string, [x, y]: Point) {
  return Object.entries(model.elements).find(([, el]) => {
    if ((el.type !== 'slab' && el.type !== 'roof') || el.level !== level) return false
    let inside = false
    el.points!.forEach(([ax, ay], i) => {
      const [bx, by] = el.points![(i + 1) % el.points!.length]
      if (ay > y !== by > y && x < ax + ((y - ay) * (bx - ax)) / (by - ay)) inside = !inside
    })
    return inside
  })?.[0]
}

/** 2D drafting view: metric grid, endpoint and 0.1 m snap, Shift for ortho, middle drag to pan, wheel to zoom. */
export default function Plan({ model, before, diff, level, tool, fit, hidden, selected, onSelect, onDraw, onCursor, sizes }: Props) {
  const svg = useRef<SVGSVGElement>(null)
  const [view, setView] = useState({ x: -4, y: -10, w: 18 })
  const [size, setSize] = useState({ width: 800, height: 600 })
  // the first point belongs to one tool, level and selection; changing any of them forgets it
  const key = `${tool} ${level} ${selected}`
  const [first, setFirst] = useState<{ key: string; point: Point }>()
  // dropped during render, not just ignored, so switching back cannot revive it
  if (first && first.key !== key) setFirst(undefined)
  const start = first?.key === key ? first.point : undefined
  const setStart = (point?: Point) => setFirst(point && { key, point })
  const [cursor, setCursor] = useState<Point>([0, 0])
  const [typed, setTyped] = useState('') // wall length in mm or rotation in degrees, typed while drawing
  const [measured, setMeasured] = useState<[Point, Point]>()
  const pan = useRef<{ x: number; y: number }>(null)
  const h = (view.w * size.height) / size.width

  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setSize(entry.contentRect))
    observer.observe(svg.current!)
    return () => observer.disconnect()
  }, [])

  const latest = useRef(model)
  useEffect(() => {
    latest.current = model
  }, [model])
  useEffect(() => {
    const points = Object.values(latest.current.elements).flatMap((el) => el.points ?? (el.start ? [el.start, el.end!] : el.at ? [el.at] : []))
    if (!points.length) return
    const box = svg.current!.getBoundingClientRect()
    const xs = points.map((p) => p[0])
    const ys = points.map((p) => -p[1])
    const [spanX, spanY] = [Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)]
    const w = Math.max(spanX + 3, ((spanY + 3) * box.width) / box.height)
    setView({ x: (Math.max(...xs) + Math.min(...xs) - w) / 2, y: (Math.max(...ys) + Math.min(...ys) - (w * box.height) / box.width) / 2, w })
  }, [fit])

  useEffect(() => {
    const cancel = (e: KeyboardEvent) => e.key === 'Escape' && setFirst(undefined)
    addEventListener('keydown', cancel)
    return () => removeEventListener('keydown', cancel)
  }, [])

  const drawWall = (end: Point) => {
    if (!start || Math.hypot(end[0] - start[0], end[1] - start[1]) < 0.1) return
    onDraw({ op: 'wall.create', id: newId('wall'), level, start, end, ...sizes.wall })
  }

  const rotate = (angle: number) => {
    if (start && angle && Math.abs(angle) <= 360) onDraw({ op: 'element.rotate', id: selected, centre: start, angle })
    setStart(undefined)
  }

  // while a wall is being drawn, digits set its length and Enter places it towards the cursor;
  // while rotating, they set the angle
  useEffect(() => {
    if ((tool !== 'wall' && tool !== 'rotate') || !start) return
    const type = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest?.('input, textarea, select') || !/^([0-9.-]|Backspace|Enter)$/.test(e.key)) return
      e.preventDefault()
      e.stopImmediatePropagation()
      if (e.key === 'Backspace') return setTyped((t) => t.slice(0, -1))
      if (e.key !== 'Enter') return setTyped((t) => (t + e.key).slice(0, 6))
      if (tool === 'rotate') {
        rotate(Number(typed))
        return setTyped('')
      }
      const [dx, dy] = [cursor[0] - start[0], cursor[1] - start[1]]
      const scale = Number(typed) / 1000 / Math.hypot(dx, dy)
      if (!typed || !Number.isFinite(scale)) return
      const end: Point = [Math.round((start[0] + dx * scale) * 1000) / 1000, Math.round((start[1] + dy * scale) * 1000) / 1000]
      drawWall(end)
      setStart(end)
      setTyped('')
    }
    addEventListener('keydown', type, true)
    return () => removeEventListener('keydown', type, true)
  })

  const world = (e: { clientX: number; clientY: number }): Point => {
    const box = svg.current!.getBoundingClientRect()
    return [view.x + ((e.clientX - box.left) / box.width) * view.w, -(view.y + ((e.clientY - box.top) / box.height) * h)]
  }

  const snap = (p: Point, ortho: boolean): Point => {
    const elements = Object.values(model.elements)
    const axes = elements.filter((el) => el.type === 'grid')
    const marks: Point[] = axes.flatMap((a, i) => [a.start!, a.end!, ...axes.slice(i + 1).flatMap((b) => { const x = crossing(a, b); return x ? [x] : [] })])
    for (const el of elements) {
      if (el.level !== level) continue
      if (el.at) marks.push(el.at)
      if (el.start) marks.push(el.start, el.end!, [(el.start[0] + el.end![0]) / 2, (el.start[1] + el.end![1]) / 2])
    }
    const near = marks.find((m) => Math.hypot(m[0] - p[0], m[1] - p[1]) < view.w / 80)
    if (near) return near
    let [x, y] = [round(p[0]), round(p[1])]
    if (ortho && start) {
      if (Math.abs(x - start[0]) > Math.abs(y - start[1])) y = start[1]
      else x = start[0]
    }
    return [x, y]
  }

  const move = (e: ReactPointerEvent) => {
    if (pan.current) {
      const scale = view.w / size.width
      const { x, y } = pan.current
      pan.current = { x: e.clientX, y: e.clientY }
      setView((v) => ({ ...v, x: v.x - (e.clientX - x) * scale, y: v.y - (e.clientY - y) * scale }))
      return
    }
    const p = snap(world(e), e.shiftKey)
    setCursor(p)
    const length = start ? `   L ${mm(Math.hypot(p[0] - start[0], p[1] - start[1]))}` : ''
    onCursor(`X ${mm(p[0])}   Y ${mm(p[1])}${length} mm`)
  }

  const click = (e: ReactPointerEvent) => {
    if (e.button === 1 || e.button === 2) {
      pan.current = { x: e.clientX, y: e.clientY }
      svg.current!.setPointerCapture(e.pointerId)
      return
    }
    const raw = world(e)
    if (tool === 'wall') {
      const p = snap(raw, e.shiftKey)
      drawWall(p)
      setTyped('')
      setStart(p)
    } else if (tool === 'axis' || tool === 'measure' || tool === 'beam' || tool === 'stair') {
      const p = snap(raw, e.shiftKey)
      if (!start) {
        setMeasured(undefined)
        return setStart(p)
      }
      if (tool === 'measure') setMeasured([start, p])
      else if (tool !== 'axis') onDraw({ op: `${tool}.create`, id: newId(tool), level, start, end: p, ...sizes[tool] })
      else onDraw({ op: 'grid.create', id: newId('axis'), name: axisName(model, start, p), start, end: p })
      setStart(undefined)
    } else if (tool === 'rotate' || tool === 'mirror') {
      const target = model.elements[selected]
      const hit = (e.target as SVGElement).closest('[data-id]')?.getAttribute('data-id')
      if (!target) return onSelect(hit ?? '')
      const p = snap(raw, e.shiftKey)
      if (!start) {
        setTyped('')
        return setStart(p)
      }
      if (tool === 'rotate') return rotate(Math.round((Math.atan2(p[1] - start[1], p[0] - start[0]) * 1800) / Math.PI) / 10)
      if (p[0] !== start[0] || p[1] !== start[1]) onDraw({ op: 'element.mirror', id: selected, axis: [start, p], ...(!e.altKey && { new_id: newId(target.type) }) })
      setStart(undefined)
    } else if (tool === 'move' || tool === 'copy') {
      const target = model.elements[selected]
      const hit = (e.target as SVGElement).closest('[data-id]')?.getAttribute('data-id')
      if (!target) return onSelect(hit ?? '')
      const p = snap(raw, e.shiftKey)
      if (!start) return setStart(p)
      const [dx, dy] = [Math.round((p[0] - start[0]) * 1000) / 1000, Math.round((p[1] - start[1]) * 1000) / 1000]
      const op = tool === 'copy' ? 'element.copy' : target.type === 'wall' ? 'wall.move' : 'element.move'
      if (dx || dy) onDraw({ op, id: selected, dx, dy, ...(tool === 'copy' && { new_id: newId(target.type) }) })
      setStart(undefined)
    } else if (tool === 'offset') {
      const target = model.elements[selected]
      const hit = (e.target as SVGElement).closest('[data-id]')?.getAttribute('data-id')
      if (!target || !['wall', 'beam', 'grid'].includes(target.type)) return onSelect(hit ?? '')
      const [[ax, ay], [bx, by]] = [target.start!, target.end!]
      // the clicked side of the line decides the sign; the distance comes from the options bar
      const side = Math.sign((bx - ax) * (raw[1] - ay) - (by - ay) * (raw[0] - ax))
      const distance = side * Math.abs(sizes.offset.distance)
      if (distance) onDraw({ op: 'element.offset', id: selected, distance, new_id: newId(target.type) })
    } else if (tool === 'trim') {
      const hit = hitWall(model, level, raw)?.id
      if (model.elements[selected]?.type !== 'wall' || !hit || hit === selected) return onSelect(hit ?? '')
      onDraw({ op: 'wall.corner', id: selected, other: hit })
      onSelect('')
    } else if (tool === 'opening') {
      const p = snap(raw, false)
      if (!start) return setStart(p)
      const [[x1, y1], [x2, y2]] = [start, p]
      const slab = hitSlab(model, level, [(x1 + x2) / 2, (y1 + y2) / 2])
      if (slab && x1 !== x2 && y1 !== y2) onDraw({ op: 'opening.create', id: newId('opening'), slab, points: [[x1, y1], [x2, y1], [x2, y2], [x1, y2]] })
      setStart(undefined)
    } else if (tool === 'column') {
      onDraw({ op: 'column.create', id: newId('column'), level, at: snap(raw, false), ...sizes.column })
    } else if (tool === 'door' || tool === 'window') {
      const hit = hitWall(model, level, raw)
      if (!hit) return
      const width = sizes[tool].width
      const offset = round(Math.max(0, Math.min(hit.length - width, hit.along - width / 2)))
      onDraw({ op: `${tool}.create`, id: newId(tool), wall: hit.id, offset, ...sizes[tool] })
    } else {
      onSelect((e.target as SVGElement).closest('[data-id]')?.getAttribute('data-id') ?? '')
    }
  }

  const removed = (diff?.removed ?? []).map((id) => [id, before!.elements[id]] as const)
  const all = [...Object.entries(model.elements), ...removed]
    .filter(([, el]) => el.type !== 'level' && el.type !== 'grid' && !hidden.has(el.type))
    .filter(([, el]) => (el.level ?? (model.elements[el.wall ?? el.slab!] ?? before?.elements[el.wall ?? el.slab!])?.level) === level)
    .sort(([, a], [, b]) => ORDER.indexOf(a.type) - ORDER.indexOf(b.type))
  const axes = Object.entries(model.elements).filter(([, el]) => el.type === 'grid')
  const heads = bubbles(axes.map(([, el]) => [el.start!, el.end!]))
  const mark = (id: string): Mark => (['added', 'changed', 'removed'] as const).find((k) => diff?.[k].includes(id))

  const shape = (id: string, el: Element): ReactNode => {
    const m = mark(id)
    const cls = `el ${el.type} ${m ?? ''} ${id === selected ? 'selected' : ''}`
    if (el.at) {
      const [w, d] = [el.width ?? 0.4, el.depth ?? 0.4]
      return (
        <g key={id} data-id={id} className={cls}>
          <rect x={el.at[0] - w / 2} y={-el.at[1] - d / 2} width={w} height={d} transform={el.angle ? `rotate(${-el.angle} ${el.at[0]} ${-el.at[1]})` : undefined} />
        </g>
      )
    }
    if (el.points) {
      const cx = el.points.reduce((s, p) => s + p[0], 0) / el.points.length
      const cy = el.points.reduce((s, p) => s + p[1], 0) / el.points.length
      return (
        <g key={id} data-id={id} className={cls}>
          <polygon points={el.points.map(([x, y]) => `${x},${-y}`).join(' ')} />
          {el.type === 'opening' && el.points.length === 4 && (
            <polyline points={[0, 2, 1, 3].map((i) => `${el.points![i][0]},${-el.points![i][1]}`).join(' ')} />
          )}
          {el.type === 'space' && (
            <text x={cx} y={-cy}>
              {el.name}
              <tspan x={cx} dy="1.3em" className="area">
                {Math.abs(el.points.reduce((s, [x, y], i) => { const [nx, ny] = el.points![(i + 1) % el.points!.length]; return s + x * ny - nx * y }, 0) / 2).toFixed(1)} m²
              </tspan>
            </text>
          )}
        </g>
      )
    }
    if (el.type === 'beam' || el.type === 'stair') {
      const [[ax, ay], [bx, by]] = [el.start!, el.end!]
      const length = Math.hypot(bx - ax, by - ay)
      const half = (el.width ?? (el.type === 'beam' ? 0.3 : 1.2)) / 2
      const at = (along: number, side: number) => `${ax + ((bx - ax) * along - (by - ay) * side) / length},${-(ay + ((by - ay) * along + (bx - ax) * side) / length)}`
      // same rule as the server: as few risers as keep each at most 190 mm
      const risers = el.type === 'stair' ? Math.ceil((model.elements[el.level!]?.height ?? 3) / 0.19 - 1e-9) : 1
      return (
        <g key={id} data-id={id} className={cls}>
          <polygon points={[at(0, half), at(length, half), at(length, -half), at(0, -half)].join(' ')} />
          {Array.from({ length: risers - 1 }, (_, i) => (
            <polyline key={i} points={`${at(((i + 1) * length) / risers, half)} ${at(((i + 1) * length) / risers, -half)}`} />
          ))}
          {el.type === 'stair' && <polyline points={`${at(0, 0)} ${at(length, 0)} ${at(length - 0.25, 0.15)} ${at(length, 0)} ${at(length - 0.25, -0.15)}`} />}
        </g>
      )
    }
    const host = el.wall ? (model.elements[el.wall] ?? before?.elements[el.wall]) : undefined
    const ends = el.start ? [el.start, el.end!] : host ? opening(el, host) : undefined
    if (!ends) return null
    const [[x1, y1], [x2, y2]] = ends
    const length = Math.hypot(x2 - x1, y2 - y1)
    const angle = (-Math.atan2(y2 - y1, x2 - x1) * 180) / Math.PI
    const upright = angle > 90 || angle < -89 ? angle + 180 : angle
    return (
      <g key={id} data-id={id} className={cls}>
        <line x1={x1} y1={-y1} x2={x2} y2={-y2} />
        {el.type === 'wall' && (
          <text className="dim" transform={`translate(${(x1 + x2) / 2} ${-(y1 + y2) / 2}) rotate(${upright})`} dy="-0.22">
            {mm(length)}
          </text>
        )}
        {m && (
          <text className="symbol" x={(x1 + x2) / 2} y={-(y1 + y2) / 2} dy="0.2">
            {m === 'added' ? '+' : m === 'changed' ? '~' : '×'}
          </text>
        )}
      </g>
    )
  }

  return (
    <svg
      ref={svg}
      className={`plan tool-${tool}`}
      viewBox={`${view.x} ${view.y} ${view.w} ${h}`}
      role="application"
      aria-label="2D plan drawing. Elements are also listed in the project browser."
      onPointerDown={click}
      onPointerMove={move}
      onPointerUp={() => (pan.current = null)}
      onContextMenu={(e) => e.preventDefault()}
      onDoubleClick={() => setStart(undefined)}
      onWheel={(e) => {
        const [x, y] = world(e)
        const factor = e.deltaY > 0 ? 1.12 : 1 / 1.12
        setView((v) => (v.w * factor < 2 || v.w * factor > 600 ? v : { w: v.w * factor, x: x - (x - v.x) * factor, y: -y - (-y - v.y) * factor }))
      }}
    >
      <defs>
        <pattern id="minor" width="0.5" height="0.5" patternUnits="userSpaceOnUse">
          <path d="M0.5 0H0V0.5" className="grid-minor" />
        </pattern>
        <pattern id="major" width="5" height="5" patternUnits="userSpaceOnUse">
          <rect width="5" height="5" fill="url(#minor)" />
          <path d="M5 0H0V5" className="grid-major" />
        </pattern>
      </defs>
      <rect x={view.x} y={view.y} width={view.w} height={h} fill="url(#major)" />
      {all.map(([id, el]) => shape(id, el))}
      {!hidden.has('grid') &&
        axes.map(([id, el], i) => {
            const [bx, by] = el.end!
            const [cx, cy] = heads[i]
            return (
              <g key={id} data-id={id} className={`axis ${mark(id) ?? ''} ${id === selected ? 'selected' : ''}`}>
                <line x1={cx} y1={-cy} x2={bx} y2={-by} />
                <circle cx={cx} cy={-cy} r={RADIUS} />
                <text x={cx} y={-cy} dy="0.13">
                  {el.name}
                </text>
              </g>
            )
          })}
      {tool === 'measure' && measured && (
        <g className="measure">
          <line x1={measured[0][0]} y1={-measured[0][1]} x2={measured[1][0]} y2={-measured[1][1]} />
          <text x={(measured[0][0] + measured[1][0]) / 2} y={-(measured[0][1] + measured[1][1]) / 2 - 0.15}>
            {mm(Math.hypot(measured[1][0] - measured[0][0], measured[1][1] - measured[0][1]))} mm
          </text>
        </g>
      )}
      {DRAGS.includes(tool) && start && <line className="rubber" x1={start[0]} y1={-start[1]} x2={cursor[0]} y2={-cursor[1]} />}
      {(tool === 'wall' || tool === 'rotate') && start && typed && (
        <text className="typed" x={cursor[0]} y={-cursor[1] - 0.3}>
          {typed} {tool === 'rotate' ? '°' : 'mm'} ⏎
        </text>
      )}
      {tool !== 'select' && <circle className="snap" cx={cursor[0]} cy={-cursor[1]} r={view.w / 180} />}
    </svg>
  )
}
