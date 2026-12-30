import '@fontsource-variable/geist'
import '@fontsource-variable/geist-mono'
import { useCallback, useEffect, useRef, useState, type CSSProperties } from 'react'
import { get, request, type Project } from './api'
import Card from './Card'
import Dock from './Dock'
import Harness from './Harness'
import Icon, { type IconName } from './Icon'
import { labels } from './label'
import Options from './Options'
import { SIZES } from './sizes'
import Properties from './Properties'
import Plan, { type Tool } from './Plan'
import { useDock } from './useDock'
import Viewport, { type Nav, type View } from './Viewport'

type Summary = { id: string; name: string }
type Theme = 'light' | 'dark'

const TOOLS: { tool: Tool; label: string; keys: string; icon: IconName }[] = [
  { tool: 'select', label: 'Select', keys: 'Esc', icon: 'select' },
  { tool: 'wall', label: 'Wall', keys: 'WA', icon: 'wall' },
  { tool: 'door', label: 'Door', keys: 'DR', icon: 'door' },
  { tool: 'window', label: 'Window', keys: 'WN', icon: 'window' },
  { tool: 'column', label: 'Column', keys: 'CL', icon: 'column' },
  { tool: 'beam', label: 'Beam', keys: 'BM', icon: 'beam' },
  { tool: 'stair', label: 'Stair', keys: 'ST', icon: 'stair' },
  { tool: 'axis', label: 'Axis', keys: 'GR', icon: 'axis' },
  { tool: 'move', label: 'Move', keys: 'MV', icon: 'move' },
  { tool: 'copy', label: 'Copy', keys: 'CO', icon: 'copy' },
  { tool: 'rotate', label: 'Rotate', keys: 'RO', icon: 'rotate' },
  { tool: 'mirror', label: 'Mirror', keys: 'MM', icon: 'mirror' },
  { tool: 'offset', label: 'Offset', keys: 'OF', icon: 'offset' },
  { tool: 'trim', label: 'Trim', keys: 'TR', icon: 'trim' },
  { tool: 'opening', label: 'Opening', keys: 'OP', icon: 'opening' },
  { tool: 'measure', label: 'Measure', keys: 'DI', icon: 'measure' },
]
const HINTS: Partial<Record<Tool, string>> = {
  select: 'Click to select.',
  column: 'Click to place a column.',
  axis: 'Click the two ends of an axis. Vertical axes are numbered, horizontal ones lettered.',
  move: 'Select an element, click a base point, then the target.',
  copy: 'Select an element, click a base point, then where the copy goes.',
  measure: 'Click two points to measure.',
  offset: 'Select a wall, beam or axis, then click the side for the parallel copy.',
  trim: 'Click two walls to trim or extend them into a corner.',
  opening: 'Click two opposite corners of a hole in a slab or roof.',
  beam: 'Click the two ends of a beam.',
  stair: 'Click the bottom of the stair, then the top.',
  rotate: 'Select an element, click the centre, then type degrees and press Enter, or click a direction.',
  mirror: 'Select an element, click two points of the mirror axis. A copy is made; Alt-click the second to flip the original.',
}
// Revit's split: what creates elements, and what acts on them. A tool not listed here is a Build tool.
const EDIT_TOOLS: Tool[] = ['select', 'move', 'copy', 'rotate', 'mirror', 'offset', 'trim', 'measure']
const TYPES = ['wall', 'door', 'window', 'column', 'beam', 'stair', 'slab', 'roof', 'opening', 'space', 'grid']

const startTheme = (): Theme =>
  (localStorage.getItem('axiom-theme') as Theme) ?? (matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark')

export default function App() {
  const [projects, setProjects] = useState<Summary[]>([])
  const [selected, setSelected] = useState('')
  const [project, setProject] = useState<Project>()
  const [connect, setConnect] = useState({ command: '', json: '' })
  const dock = useDock()
  const drawing = useRef(false)
  const picker = useRef<HTMLInputElement>(null)
  const typed = useRef('')
  const [error, setError] = useState('')
  const [name, setName] = useState('')
  const [showAfter, setShowAfter] = useState(true)
  const [pinned, setPinned] = useState('')
  const [view, setView] = useState<View>('iso')
  const [plan, setPlan] = useState(true)
  const [tool, setTool] = useState<Tool>('select')
  const [fit, setFit] = useState(0)
  const [sizes, setSizes] = useState(SIZES)
  const [cursor, setCursor] = useState('')
  const [nav, setNav] = useState<Nav>(() => (localStorage.getItem('axiom-nav') as Nav) ?? 'cad')
  const [theme, setTheme] = useState<Theme>(startTheme)
  const [hidden, setHidden] = useState(new Set<string>())
  const [picked, setPicked] = useState('')
  const [activeLevel, setActiveLevel] = useState('')

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('axiom-theme', theme)
  }, [theme])

  const refresh = useCallback(async () => {
    const list = await get<Summary[]>('/projects')
    setProjects(list)
    const id = selected || list[0]?.id
    setProject(id ? await get<Project>(`/projects/${id}`) : undefined)
  }, [selected])

  const run = (action: () => Promise<unknown>) =>
    action()
      .then(() => setError(''))
      .catch((e: Error) => setError(e.message))
      .then(refresh)
      .catch((e: Error) => setError(e.message))

  useEffect(() => {
    get<{ command: string; json: string }>('/connect')
      .then(setConnect)
      .catch((e: Error) => setError(e.message))
  }, [])

  useEffect(() => {
    const poll = () => refresh().catch((e: Error) => setError(e.message))
    poll()
    const timer = setInterval(poll, 2000)
    return () => clearInterval(timer)
  }, [refresh])

  const pending = project?.proposals.filter((p) => p.state === 'AWAITING_APPROVAL') ?? []
  // a newer proposal must never slide under the Approve button
  const waiting = pending.find((p) => p.id === pinned) ?? pending.at(-1)
  if (waiting && waiting.id !== pinned) setPinned(waiting.id)
  // newest first: a stale one with a newer twin was already rebased
  const stale = project?.proposals.find(
    (p, i, all) => p.state === 'STALE' && !all.slice(0, i).some((q) => JSON.stringify(q.operations) === JSON.stringify(p.operations)),
  )
  const card = waiting ?? stale

  const preview = Boolean(waiting && showAfter)
  const shown = preview ? waiting!.result : (project?.model ?? { elements: {} })
  const elements = Object.entries(shown.elements)
  const levels = elements.filter(([, el]) => el.type === 'level')
  const level = levels.some(([id]) => id === activeLevel) ? activeLevel : (levels[0]?.[0] ?? 'L1')
  const selection = shown.elements[picked]
  const names = labels(shown.elements)

  /** Hand edits go through the same validation and log as agent proposals. */
  const edit = (operation: Record<string, unknown>) => {
    if (!project) return
    if (waiting) return setError('Approve or reject the waiting proposal before drawing.')
    if (drawing.current) return setError('Still saving the last element; click again.')
    drawing.current = true
    const operations = levels.length || !String(operation.op).match(/^(wall|column|beam|stair)/) ? [operation] : [{ op: 'level.create', id: 'L1' }, operation]
    // A stair needs a level above its own, so add one when drawing on the top level.
    if (operation.op === 'stair.create' && level === (levels.at(-1)?.[0] ?? 'L1')) operations.push({ op: 'level.create', id: freeLevelId(operations), height: 3 })
    run(() => request(`/projects/${project.id}/edit`, { base: project.head, operations })).then(() => (drawing.current = false))
  }

  const change = (operation: Record<string, unknown>) => {
    if (!project) return
    if (waiting) return setError('Approve or reject the waiting proposal before editing.')
    run(() => request(`/projects/${project.id}/edit`, { base: project.head, operations: [operation] }))
  }

  const freeLevelId = (pending: Record<string, unknown>[] = []) => {
    const taken = new Set([...Object.keys(shown.elements), ...pending.map((o) => o.id)])
    let n = 1
    while (taken.has(`L${n}`)) n += 1
    return `L${n}`
  }

  const addLevel = () => {
    const id = freeLevelId()
    change({ op: 'level.create', id, height: 3 })
    setActiveLevel(id)
  }

  const remove = () => {
    if (!selection || selection.type === 'level') return
    const hosted = elements.filter(([, el]) => el.wall === picked || el.slab === picked).map(([id]) => id)
    if (!project || waiting) return setError('Approve or reject the waiting proposal before drawing.')
    const operations = [...hosted, picked].map((id) => ({ op: 'element.delete', id }))
    run(() => request(`/projects/${project.id}/edit`, { base: project.head, operations }))
    setPicked('')
  }

  const undo = () => project?.head && run(() => request(`/projects/${project.id}/undo`, { head: project.head }))

  const redo = () => project && run(() => request(`/projects/${project.id}/redo`, { head: project.head }))

  const download = async (format: 'ifc' | 'dxf' | 'csv') => {
    const blob = await (await request(`/projects/${project!.id}/${format}`)).blob()
    const link = document.createElement('a')
    link.href = URL.createObjectURL(blob)
    link.download = `${project!.name}.${format}`
    link.click()
    URL.revokeObjectURL(link.href)
  }

  /** The server turns the file into a proposal; its card lists what was skipped. */
  const upload = (file: File) => {
    const format = file.name.toLowerCase().endsWith('.dxf') ? 'dxf' : 'ifc'
    run(() => request(`/projects/${project!.id}/import/${format}`, file))
  }

  useEffect(() => {
    // Revit two-letter tool keys, Blender view keys, Delete and Cmd/Ctrl+Z
    const keys = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest('input, textarea, select')) return
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'z') {
        e.preventDefault()
        if (e.shiftKey) redo()
        else undo()
        return
      }
      if (e.metaKey || e.ctrlKey) return
      typed.current = (typed.current + e.key.toLowerCase()).slice(-2)
      const next = TOOLS.find((t) => t.keys.toLowerCase() === typed.current)
      if (next) {
        setTool(next.tool)
        setPlan(true)
      }
      const angle = ({ '1': 'front', '3': 'right', '7': 'top', '0': 'iso' } as const)[e.key as '1']
      if (angle) {
        setPlan(false)
        setView(angle)
      }
      if (e.key === 'f' && !next) setFit((n) => n + 1)
      if (e.key === 'Delete' || e.key === 'Backspace') remove()
      if (e.key === 'Escape') {
        setPicked('')
        setTool('select')
      }
    }
    addEventListener('keydown', keys)
    return () => removeEventListener('keydown', keys)
  })

  const toolButton = (t: (typeof TOOLS)[number]) => (
    <button key={t.tool} className="big" aria-pressed={tool === t.tool} aria-keyshortcuts={t.keys === 'Esc' ? 'Escape' : t.keys.split('').join(' ')} title={`${t.label} (${t.keys})`} onClick={() => (setTool(t.tool), setPlan(true))}>
      <Icon name={t.icon} size={22} />
      {t.label}
    </button>
  )

  return (
    <div className="app" data-dock={dock.mode} style={{ '--side': `${dock.size}px` } as CSSProperties}>
      <header className="titlebar">
        <svg viewBox="0 0 64 64" width="20" height="20" aria-hidden="true">
          <path d="M32 6 54.5 19 32 32 9.5 19Z" fill="#ff5b1f" />
          <path d="M9.5 19 32 32v26L9.5 45Z" fill="currentColor" />
          <path d="M32 32 54.5 19v26L32 58Z" fill="#8a8c86" />
        </svg>
        <strong>Axiom Agents</strong>
        <select aria-label="Project" value={project?.id ?? ''} onChange={(e) => setSelected(e.target.value)}>
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
        <form
          onSubmit={(e) => {
            e.preventDefault()
            run(async () => {
              const made = await (await request('/projects', { name })).json()
              setSelected(made.id)
              setName('')
            })
          }}
        >
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder="New project" aria-label="New project name" required maxLength={80} />
          <button aria-label="Create project">
            <Icon name="plus" size={14} />
          </button>
        </form>
        <span className="spacer" />
        <input
          ref={picker}
          type="file"
          accept=".ifc,.dxf"
          hidden
          onChange={(e) => {
            const file = e.target.files?.[0]
            e.target.value = '' // the same file can be picked again
            if (file) upload(file)
          }}
        />
        <button disabled={!project || Boolean(waiting)} title="Propose the contents of an IFC or DXF file, for you to review" onClick={() => picker.current?.click()}>
          <Icon name="import" size={15} /> Import
        </button>
        <button disabled={!project?.head} title="BIM model for Revit, Bonsai and other IFC tools" onClick={() => run(() => download('ifc'))}>
          <Icon name="export" size={15} /> BIM (IFC)
        </button>
        <button disabled={!project?.head} title="2D drawing for AutoCAD and other CAD tools" onClick={() => run(() => download('dxf'))}>
          <Icon name="export" size={15} /> CAD (DXF)
        </button>
        <button disabled={!project?.head} title="Quantities schedule (ведомость объёмов) as a spreadsheet" onClick={() => run(() => download('csv'))}>
          <Icon name="export" size={15} /> Quantities (CSV)
        </button>
        <button aria-label={theme === 'dark' ? 'Light theme' : 'Dark theme'} onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>
          <Icon name={theme === 'dark' ? 'sun' : 'moon'} size={15} />
        </button>
      </header>

      <div className="ribbon" role="toolbar" aria-label="Tools">
        <div role="group" aria-label="Build">
          {TOOLS.filter((t) => !EDIT_TOOLS.includes(t.tool)).map(toolButton)}
          <small>Build</small>
        </div>
        <div role="group" aria-label="Modify">
          {TOOLS.filter((t) => EDIT_TOOLS.includes(t.tool)).map(toolButton)}
          <button className="big" title="Delete (Del)" disabled={!selection} onClick={remove}>
            <Icon name="trash" size={22} />
            Delete
          </button>
          <button className="big" title="Undo (Cmd Z)" disabled={!project?.head} onClick={undo}>
            <Icon name="undo" size={22} />
            Undo
          </button>
          <button className="big" title="Redo (Cmd Shift Z)" disabled={!project?.head} onClick={redo}>
            <Icon name="redo" size={22} />
            Redo
          </button>
          <small>Modify</small>
        </div>
        <div role="group" aria-label="View">
          <button className="big" aria-pressed={plan} onClick={() => setPlan(true)}>
            <Icon name="plan" size={22} />
            Plan
          </button>
          <button className="big" aria-pressed={!plan} onClick={() => setPlan(false)}>
            <Icon name="cube" size={22} />
            3D
          </button>
          <button className="big" title="Zoom extents (F)" onClick={() => setFit((n) => n + 1)}>
            <Icon name="fit" size={22} />
            Extents
          </button>
          <small>View</small>
        </div>
        <div role="group" aria-label="Visibility" className="layers">
          {TYPES.map((type) => (
            <label key={type}>
              <input type="checkbox" checked={!hidden.has(type)} onChange={() => setHidden((h) => new Set(h.has(type) ? [...h].filter((t) => t !== type) : [...h, type]))} />
              {type}s
            </label>
          ))}
          <small>Visibility</small>
        </div>
      </div>

      <nav aria-label="Project browser">
        <div className="panel-title">Project browser</div>
        <button className="add-level" onClick={addLevel} disabled={!project}>
          <Icon name="plus" size={13} /> Level
        </button>
        <ul className="tree">
          {levels.map(([id, info]) => (
            <li key={id}>
              <details open={id === level}>
                <summary className={id === level ? 'active' : ''} onClick={() => setActiveLevel(id)}>
                  {info.name ?? id.replace(/^L(\d+)$/, 'Level $1')}
                </summary>
                <ul>
                  {elements
                    .filter(([, el]) => (el.level ?? shown.elements[el.wall ?? el.slab ?? '']?.level) === id)
                    .map(([child, el]) => (
                      <li key={child}>
                        <button title={`${el.type}, id ${child}`} aria-current={child === picked} onClick={() => (setPicked(child), setActiveLevel(id))}>
                          {names[child]}
                        </button>
                      </li>
                    ))}
                </ul>
              </details>
            </li>
          ))}
        </ul>
        {elements.some(([, el]) => el.type === 'grid') && (
          <ul className="tree">
            <li>
              <details open>
                <summary>Grids</summary>
                <ul>
                  {elements
                    .filter(([, el]) => el.type === 'grid')
                    .map(([id]) => (
                      <li key={id}>
                        <button title={`axis, id ${id}`} aria-current={id === picked} onClick={() => setPicked(id)}>
                          {names[id]}
                        </button>
                      </li>
                    ))}
                </ul>
              </details>
            </li>
          </ul>
        )}
        <div className="panel-title">Properties</div>
        {selection && selection.type !== 'level' ? (
          <Properties id={picked} element={selection} onChange={change} />
        ) : (
          <p className="muted pad">Nothing selected.</p>
        )}
        <div className="panel-title">History</div>
        <ol className="history">
          {project?.revisions.map((r) => (
            <li key={r.number} aria-current={r.number === project.head} title={r.note}>
              <strong>{r.number}</strong> <span>{r.note}</span>
            </li>
          ))}
        </ol>
      </nav>

      <main>
        <div className="viewtabs" role="tablist" aria-label="Views">
          <button role="tab" aria-selected={plan} onClick={() => setPlan(true)}>
            Plan {level}
          </button>
          {(['iso', 'top', 'front', 'right'] as const).map((v) => (
            <button key={v} role="tab" aria-selected={!plan && view === v} onClick={() => (setPlan(false), setView(v), setFit((n) => n + 1))}>
              {{ iso: '3D', top: 'Top', front: 'Front', right: 'Right' }[v]}
            </button>
          ))}
          {waiting && (
            <span className="compare" role="group" aria-label="Before or after">
              <button aria-pressed={!showAfter} onClick={() => setShowAfter(false)}>
                Before
              </button>
              <button aria-pressed={showAfter} onClick={() => setShowAfter(true)}>
                After
              </button>
            </span>
          )}
        </div>
        {plan && <Options tool={tool} sizes={sizes} onChange={setSizes} />}
        <div className="canvas">
          {plan ? (
            <Plan key={project?.id} model={shown} before={project?.model} diff={preview ? waiting!.diff : undefined} level={level} tool={tool} fit={fit} hidden={hidden} selected={picked} onSelect={setPicked} onDraw={edit} onCursor={setCursor} sizes={sizes} />
          ) : (
            <Viewport model={shown} before={project?.model} diff={preview ? waiting!.diff : undefined} view={view} fit={fit} nav={nav} theme={theme} hidden={hidden} selected={picked} onSelect={setPicked} />
          )}
          {project && !elements.some(([, el]) => el.type !== 'level') && (
            <p className="empty">
              Empty model. Press <kbd>WA</kbd> to draw a wall, <kbd>GR</kbd> to set out axes, or describe the building to an agent.
            </p>
          )}
          {error && (
            <p role="alert" className="toast">
              {error} <button onClick={() => setError('')}>Dismiss</button>
            </p>
          )}
        </div>
      </main>

      <Dock dock={dock}>
        <Harness projectId={project?.id ?? ''} connect={connect} selection={selection ? picked : ''}>
          {card && (
            <>
              <Card proposal={card} before={project!.model} head={project!.head} run={run} />
              {waiting && pending.length > 1 && (
                <button onClick={() => setPinned(pending[(pending.indexOf(waiting) + 1) % pending.length].id)}>
                  Next proposal ({pending.length} waiting)
                </button>
              )}
            </>
          )}
        </Harness>
      </Dock>

      <footer className="statusbar">
        <span className="coords">{plan ? cursor : ''}</span>
        <span>
          {tool === 'wall' ? 'Click wall points, or type a length in mm and press Enter. Shift locks ortho, Esc ends.' : HINTS[tool] ?? `Click a wall to place a ${tool}.`}
        </span>
        <span className="spacer" />
        <span>Revision {project?.head ?? '-'}</span>
        <span>Snap: ends, midpoints, 100 mm</span>
        <label>
          Mouse{' '}
          <select
            value={nav}
            onChange={(e) => {
              setNav(e.target.value as Nav)
              localStorage.setItem('axiom-nav', e.target.value)
            }}
          >
            <option value="cad">Revit / AutoCAD</option>
            <option value="blender">Blender</option>
          </select>
        </label>
      </footer>
    </div>
  )
}
