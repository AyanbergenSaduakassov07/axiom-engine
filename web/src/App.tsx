import { useCallback, useEffect, useState } from 'react'
import { get, request, type Element, type Model, type Project, type Proposal } from './api'
import Plan from './Plan'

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

  return (
    <div className="app">
      <header>
        <strong>Axiom Agents</strong>
        <label>
          Project{' '}
          <select value={project?.id ?? ''} onChange={(e) => setSelected(e.target.value)}>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
        </label>
        {project && <span>revision {project.head}</span>}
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
          <button>New project</button>
        </form>
      </header>

      <nav aria-label="History">
        <h2>History</h2>
        <ol>
          {project?.revisions.map((r) => (
            <li key={r.number} aria-current={r.number === project.head}>
              <strong>Rev {r.number}</strong>
              <span>{r.note}</span>
            </li>
          ))}
        </ol>
        <button disabled={!project?.head} onClick={() => run(() => request(`/projects/${project!.id}/undo`, { head: project!.head }))}>
          Undo last change
        </button>
        <button disabled={!project?.head} onClick={() => run(download)}>
          Download IFC
        </button>
      </nav>

      <main>
        {waiting && (
          <div role="group" aria-label="Before or after">
            <button aria-pressed={!showAfter} onClick={() => setShowAfter(false)}>
              Before
            </button>
            <button aria-pressed={showAfter} onClick={() => setShowAfter(true)}>
              After
            </button>
          </div>
        )}
        {!project && <p className="empty">Create a project to start.</p>}
        {project &&
          (waiting && showAfter ? (
            <Plan model={waiting.result} before={project.model} diff={waiting.diff} />
          ) : (
            <Plan model={project.model} />
          ))}
        <p className="legend">+ added · ~ changed (dashed) · × removed (dotted)</p>
      </main>

      <aside aria-live="polite">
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
          <>
            <h2>No change waiting</h2>
            <p>Ask your agent for a change, for example:</p>
            <blockquote>Build a two-room house with one door and two windows.</blockquote>
          </>
        )}
        {project?.proposals[0]?.state === 'STALE' && <p>The last proposal is out of date. Ask your agent to redo it.</p>}
        <details>
          <summary>Connect your agent</summary>
          <p>Run this once in your terminal:</p>
          <code>{command}</code>
        </details>
      </aside>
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
      <p className="muted">No engineering checks run.</p>
      {stale && <p>Out of date: the model changed.</p>}
      <button className="primary" disabled={stale} onClick={() => run(() => request(`/proposals/${proposal.id}/approve`, { digest: proposal.digest }))}>
        Approve
      </button>
      <button onClick={() => run(() => request(`/proposals/${proposal.id}/reject`, {}))}>Reject</button>
    </section>
  )
}
