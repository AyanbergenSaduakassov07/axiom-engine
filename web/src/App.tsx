import '@fontsource-variable/geist'
import '@fontsource-variable/geist-mono'
import { useCallback, useEffect, useState } from 'react'
import { get, request, type Element, type Model, type Project, type Proposal } from './api'
import Harness from './Harness'
import Plan from './Plan'
import Viewport, { type Nav, type View } from './Viewport'

type Summary = { id: string; name: string }

export default function App() {
  const [projects, setProjects] = useState<Summary[]>([])
  const [selected, setSelected] = useState('')
  const [project, setProject] = useState<Project>()
  const [command, setCommand] = useState('')
  const [error, setError] = useState('')
  const [name, setName] = useState('')
  const [showAfter, setShowAfter] = useState(true)
  const [pinned, setPinned] = useState('')
  const [view, setView] = useState<View>('iso')
  const [plan, setPlan] = useState(false)
  const [fit, setFit] = useState(0)
  const [nav, setNav] = useState<Nav>(() => (localStorage.getItem('axiom-nav') as Nav) ?? 'cad')
  const [hidden, setHidden] = useState(new Set<string>())
  const [picked, setPicked] = useState('')

  useEffect(() => {
    // view keys as in Blender (1 front, 3 right, 7 top); F fits, Esc clears the selection
    const keys = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest('input, textarea, select') || e.metaKey || e.ctrlKey) return
      const next = ({ '1': 'front', '3': 'right', '7': 'top', '0': 'iso' } as const)[e.key as '1']
      if (next) {
        setPlan(false)
        setView(next)
      }
      if (e.key === 'f') setFit((n) => n + 1)
      if (e.key === 'Escape') setPicked('')
    }
    addEventListener('keydown', keys)
    return () => removeEventListener('keydown', keys)
  }, [])

  const refresh = useCallback(async () => {
    const list = await get<Summary[]>('/projects')
    setProjects(list)
    const id = selected || list[0]?.id
    setProject(id ? await get<Project>(`/projects/${id}`) : undefined)
  }, [selected])

  const run = (action: () => Promise<unknown>) =>
    action()
      .then(refresh)
      .then(() => setError(''))
      .catch((e: Error) => setError(e.message))

  useEffect(() => {
    get<{ command: string }>('/connect')
      .then((c) => setCommand(c.command))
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

  const download = async () => {
    const blob = await (await request(`/projects/${project!.id}/ifc`)).blob()
    const link = document.createElement('a')
    link.href = URL.createObjectURL(blob)
    link.download = `${project!.name}.ifc`
    link.click()
    URL.revokeObjectURL(link.href)
  }

  const preview = waiting && showAfter
  const shown = preview ? waiting.result : (project?.model ?? { elements: {} })
  const elements = Object.entries(shown.elements)
  const selection = shown.elements[picked]
  const toggle = (type: string) => setHidden((h) => new Set(h.has(type) ? [...h].filter((t) => t !== type) : [...h, type]))

  return (
    <div className="app">
      <header className="titlebar">
        <svg viewBox="0 0 64 64" width="22" height="22" aria-hidden="true">
          <path d="M32 6 54.5 19 32 32 9.5 19Z" fill="#ff5b1f" />
          <path d="M9.5 19 32 32v26L9.5 45Z" fill="#eceae4" />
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
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder="New project name" aria-label="New project name" required maxLength={80} />
          <button>New</button>
        </form>
      </header>

      <div className="ribbon" role="toolbar" aria-label="Tools">
        <div role="group" aria-label="View">
          {(['iso', 'top', 'front', 'right'] as const).map((v) => (
            <button key={v} aria-pressed={!plan && view === v} onClick={() => (setPlan(false), setView(v), setFit((n) => n + 1))}>
              {{ iso: '3D', top: 'Top', front: 'Front', right: 'Right' }[v]}
            </button>
          ))}
          <button aria-pressed={plan} onClick={() => setPlan(true)}>
            Plan
          </button>
          <button onClick={() => setFit((n) => n + 1)}>Zoom extents</button>
        </div>
        <div role="group" aria-label="Visibility">
          {['wall', 'door', 'window', 'slab', 'roof', 'space'].map((type) => (
            <button key={type} aria-pressed={!hidden.has(type)} onClick={() => toggle(type)}>
              {type}s
            </button>
          ))}
        </div>
        <div role="group" aria-label="File">
          <button disabled={!project?.head} onClick={() => run(() => request(`/projects/${project!.id}/undo`, { head: project!.head }))}>
            Undo
          </button>
          <button disabled={!project?.head} onClick={() => run(download)}>
            Export IFC
          </button>
        </div>
      </div>

      <nav aria-label="Project browser">
        <div className="panel-title">Project browser</div>
        <ul className="tree">
          {elements
            .filter(([, el]) => el.type === 'level')
            .map(([level, info]) => (
              <li key={level}>
                <details open>
                  <summary>{info.name ?? level}</summary>
                  <ul>
                    {elements
                      .filter(([, el]) => (el.level ?? shown.elements[el.wall ?? '']?.level) === level)
                      .map(([id, el]) => (
                        <li key={id}>
                          <button aria-current={id === picked} onClick={() => setPicked(id)}>
                            <span className="kind">{el.type}</span> {el.name ?? id}
                          </button>
                        </li>
                      ))}
                  </ul>
                </details>
              </li>
            ))}
        </ul>
        <div className="panel-title">History</div>
        <ol className="history">
          {project?.revisions.map((r) => (
            <li key={r.number} aria-current={r.number === project.head} title={r.note}>
              <strong>Rev {r.number}</strong> <span>{r.note}</span>
            </li>
          ))}
        </ol>
      </nav>

      <main>
        {waiting && (
          <div className="compare" role="group" aria-label="Before or after">
            <button aria-pressed={!showAfter} onClick={() => setShowAfter(false)}>
              Before
            </button>
            <button aria-pressed={showAfter} onClick={() => setShowAfter(true)}>
              After
            </button>
          </div>
        )}
        {plan ? (
          <div className="sheet">
            <Plan model={shown} before={project?.model} diff={preview ? waiting.diff : undefined} />
          </div>
        ) : (
          <Viewport model={shown} before={project?.model} diff={preview ? waiting.diff : undefined} view={view} fit={fit} nav={nav} hidden={hidden} selected={picked} onSelect={setPicked} />
        )}
      </main>

      <aside>
        {error && <p role="alert">{error}</p>}
        {waiting ? (
          <>
            <Card proposal={waiting} before={project!.model} head={project!.head} run={run} />
            {pending.length > 1 && (
              <button onClick={() => setPinned(pending[(pending.indexOf(waiting) + 1) % pending.length].id)}>
                Next proposal ({pending.length} waiting)
              </button>
            )}
          </>
        ) : (
          <section>
            <div className="panel-title">Properties</div>
            {selection ? (
              <dl>
                <dt>id</dt>
                <dd>{picked}</dd>
                {Object.entries(selection).map(([key, value]) => (
                  <div key={key}>
                    <dt>{key}</dt>
                    <dd>{typeof value === 'object' ? JSON.stringify(value) : String(value)}</dd>
                  </div>
                ))}
              </dl>
            ) : (
              <p className="muted">Select an element in the view or the project browser.</p>
            )}
          </section>
        )}
        <Harness projectId={project?.id ?? ''} command={command} />
      </aside>

      <footer className="statusbar">
        <span>{project ? `Revision ${project.head}` : 'No project'}</span>
        <span>{waiting ? 'Proposal waiting for review' : 'No change waiting'}</span>
        <span>{elements.length} elements</span>
        <span>Units: m</span>
        <span className="hint">1 front · 3 right · 7 top · 0 3D · F fit · Esc deselect</span>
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

type CheckResult = {
  status: string
  reason?: string
  note: string
  rules?: number
  counts?: Record<string, number>
  total_findings?: number
  findings?: { rule: string; status: string; element: string | null; message: string }[]
}

function Checks({ proposalId }: { proposalId: string }) {
  const [use, setUse] = useState('residential')
  const [state, setState] = useState<{ id: string; busy?: boolean; result?: CheckResult; error?: string }>({ id: proposalId })
  const current = state.id === proposalId ? state : { id: proposalId }
  const start = () => {
    setState({ id: proposalId, busy: true })
    get<CheckResult>(`/proposals/${proposalId}/checks?use=${use}`)
      .then((result) => setState({ id: proposalId, result }))
      .catch((e: Error) => setState({ id: proposalId, error: e.message }))
  }
  const result = current.result
  return (
    <div className="checks">
      <label>
        Building use{' '}
        <select value={use} onChange={(e) => setUse(e.target.value)}>
          {['residential', 'school', 'preschool', 'healthcare', 'public', 'administrative', 'multifunctional'].map((u) => (
            <option key={u}>{u}</option>
          ))}
        </select>
      </label>{' '}
      <button type="button" disabled={current.busy} onClick={start}>
        {current.busy ? 'Checking…' : 'Check Kazakh norms'}
      </button>
      {!result && <p className="muted">Norms not checked.</p>}
      {current.error && <p role="alert">{current.error}</p>}
      {result && (
        <>
          <p>
            {result.status === 'done'
              ? `${result.rules} rules: ${result.total_findings} problems, ${result.counts?.pass ?? 0} passed, ${result.counts?.insufficient_data ?? 0} need data, ${result.counts?.not_evaluated ?? 0} not evaluated.`
              : `Not checked: ${result.reason}`}
          </p>
          <ul>
            {result.findings?.map((f, i) => (
              <li key={i}>
                <strong>{f.status}</strong> {f.element} {f.rule.replace('KZ-NORM-', '')}: {f.message}
              </li>
            ))}
          </ul>
          <p className="muted">{result.note}</p>
        </>
      )}
    </div>
  )
}

const describe = (el: Element) =>
  Object.entries(el)
    .filter(([key]) => key !== 'type')
    .map(([key, value]) => `${key} ${JSON.stringify(value)}`)
    .join(', ')

function changes(before: Element, after: Element) {
  const keys = new Set([...Object.keys(before), ...Object.keys(after)]) as Set<keyof Element>
  return [...keys]
    .filter((k) => JSON.stringify(before[k]) !== JSON.stringify(after[k]))
    .map((k) => `${k}: ${JSON.stringify(before[k]) ?? 'unset'} → ${JSON.stringify(after[k]) ?? 'unset'}`)
    .join('; ')
}

function Card({ proposal, before, head, run }: { proposal: Proposal; before: Model; head: number; run: (a: () => Promise<unknown>) => void }) {
  const stale = proposal.base !== head
  return (
    <section className="card">
      <h2>Proposal: not applied</h2>
      {proposal.note && <p>{proposal.note}</p>}
      {(['added', 'changed', 'removed'] as const).map((kind) =>
        proposal.diff[kind].length ? (
          <details key={kind} open={kind !== 'added'}>
            <summary>
              {proposal.diff[kind].length} {kind}
            </summary>
            <ul>
              {proposal.diff[kind].map((id) => {
                const el = (kind === 'removed' ? before : proposal.result).elements[id]
                return (
                  <li key={id}>
                    <strong>{id}</strong> ({el.type}){' '}
                    {kind === 'changed' ? changes(before.elements[id], el) : describe(el)}
                  </li>
                )
              })}
            </ul>
          </details>
        ) : null,
      )}
      <Checks proposalId={proposal.id} />
      {stale && <p>Out of date: the model changed.</p>}
      <button className="primary" disabled={stale} onClick={() => run(() => request(`/proposals/${proposal.id}/approve`, { digest: proposal.digest }))}>
        Approve
      </button>
      <button onClick={() => run(() => request(`/proposals/${proposal.id}/reject`, {}))}>Reject</button>
    </section>
  )
}
