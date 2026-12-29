import { useState, type PointerEvent, type ReactNode } from 'react'
import type { DockMode, useDock } from './useDock'

const MODES: [DockMode, string][] = [['left', 'Dock left'], ['bottom', 'Dock bottom'], ['right', 'Dock right'], ['float', 'Float'], ['full', 'Full screen']]
const clamp = (v: number, min: number, max: number) => Math.max(min, Math.min(max, v))

/** The agent panel: dock left, right or bottom (drag its edge), float (drag its bar) or full screen. */
export default function Dock({ dock, children }: { dock: ReturnType<typeof useDock>; children: ReactNode }) {
  const { mode, setMode, setSize } = dock
  const [at, setAt] = useState({ x: 320, y: 140 })

  const drag = (e: PointerEvent, move: (dx: number, dy: number) => void) => {
    let [x, y] = [e.clientX, e.clientY]
    const onMove = (next: globalThis.PointerEvent) => {
      move(next.clientX - x, next.clientY - y)
      ;[x, y] = [next.clientX, next.clientY]
    }
    addEventListener('pointermove', onMove)
    addEventListener('pointerup', () => removeEventListener('pointermove', onMove), { once: true })
    e.preventDefault()
  }
  const resize = (delta: number) => setSize((s) => clamp(s + delta, 260, mode === 'bottom' ? innerHeight - 260 : innerWidth - 600))
  const toward = (dx: number, dy: number) => resize(mode === 'left' ? dx : mode === 'bottom' ? -dy : -dx)

  return (
    <aside className={`dock-${mode}`} style={mode === 'float' ? { left: at.x, top: at.y } : undefined}>
      {(mode === 'left' || mode === 'right' || mode === 'bottom') && (
        <div
          className="resizer"
          role="separator"
          aria-label="Resize agent panel"
          aria-orientation={mode === 'bottom' ? 'horizontal' : 'vertical'}
          tabIndex={0}
          onPointerDown={(e) => drag(e, toward)}
          onKeyDown={(e) => {
            const step = { ArrowLeft: [-20, 0], ArrowRight: [20, 0], ArrowUp: [0, -20], ArrowDown: [0, 20] }[e.key]
            if (step) toward(step[0], step[1])
          }}
        />
      )}
      <div className="dockbar" onPointerDown={(e) => mode === 'float' && e.target === e.currentTarget && drag(e, (dx, dy) => setAt((p) => ({ x: clamp(p.x + dx, 0, innerWidth - 120), y: clamp(p.y + dy, 0, innerHeight - 60) })))}>
        <span>Agents</span>
        {MODES.map(([id, label]) => (
          <button key={id} title={label} aria-label={label} aria-pressed={mode === id} onClick={() => setMode(id)}>
            <i className={`layout ${id}`} />
          </button>
        ))}
      </div>
      {children}
    </aside>
  )
}
