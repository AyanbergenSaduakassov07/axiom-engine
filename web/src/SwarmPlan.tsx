import type { FormEvent } from 'react'
import { needs, waitsFor } from './waits'

export type Task = { id?: string; depends_on?: string[]; title: string; prompt: string; complexity: string; discipline: string; status: string; model?: string; effort?: string; provider?: string }
type Props = {
  plan: Task[]
  provider: string
  models: { id: string; label: string }[]
  efforts: string[]
  locked: boolean
  onSave: (done: number, queued: Task[]) => void
}

/** The planned tasks. Queued ones can be edited, reordered or deleted before they run. */
export default function SwarmPlan({ plan, provider, models, efforts, locked, onSave }: Props) {
  const queued = plan.filter((t) => t.status === 'queued')
  const done = plan.length - queued.length
  // a model picked for another AI does not apply to this one
  const own = (t: Task) => (t.provider === provider ? t : { ...t, model: '', effort: '' })

  const change = (next: Task[]) => onSave(done, next.map(own))
  const move = (from: number, to: number) => {
    const next = [...queued]
    next.splice(to, 0, ...next.splice(from, 1))
    change(next)
  }
  const save = (e: FormEvent<HTMLFormElement>, at: number) => {
    e.preventDefault()
    const form = Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>
    onSave(done, queued.map((t, i) => (i === at ? { ...t, provider, ...form } : own(t))))
  }

  return (
    <ol>
      {plan.map((t, i) => {
        const at = queued.indexOf(t)
        const set = own(t)
        const waits = t.status === 'queued' ? waitsFor(t, plan) : []
        // the server refuses a task listed before one it waits for
        const needed = queued.some((d) => needs(d, t))
        return (
          <li key={i} className={t.status}>
            <span>{t.title}</span>
            <small>
              {[t.discipline, t.complexity, t.status, set.model, set.effort].filter(Boolean).join(' · ')}
            </small>
            {waits.length > 0 && <small>Waits for: {waits.join(', ')}</small>}
            {at >= 0 && (
              <details key={JSON.stringify(t)}>
                <summary>Edit</summary>
                <form onSubmit={(e) => save(e, at)}>
                  <fieldset disabled={locked}>
                    <input name="title" aria-label="Task title" defaultValue={t.title} required maxLength={120} />
                    <textarea name="prompt" aria-label="Task instruction" defaultValue={t.prompt} required maxLength={3000} rows={4} />
                    {provider === 'api' ? (
                      <input name="model" aria-label="Task model" placeholder="model: automatic" defaultValue={set.model} maxLength={100} />
                    ) : (
                      <select name="model" aria-label="Task model" defaultValue={set.model ?? ''}>
                        <option value="">automatic model</option>
                        {models.map((m) => (
                          <option key={m.id} value={m.id}>
                            {m.label}
                          </option>
                        ))}
                      </select>
                    )}
                    <select name="effort" aria-label="Task effort" defaultValue={set.effort ?? ''}>
                      <option value="">automatic effort</option>
                      {efforts.map((c) => (
                        <option key={c} value={c}>
                          {c}
                        </option>
                      ))}
                    </select>
                    <button>Save</button>
                    <button type="button" aria-label={`Move ${t.title} up`} disabled={at === 0 || needs(t, queued[at - 1])} onClick={() => move(at, at - 1)}>
                      ↑
                    </button>
                    <button type="button" aria-label={`Move ${t.title} down`} disabled={at === queued.length - 1 || needs(queued[at + 1], t)} onClick={() => move(at, at + 1)}>
                      ↓
                    </button>
                    <button type="button" disabled={needed} title={needed ? 'Another task waits for this one' : undefined} onClick={() => change(queued.filter((_, n) => n !== at))}>
                      Delete
                    </button>
                  </fieldset>
                </form>
              </details>
            )}
          </li>
        )
      })}
    </ol>
  )
}
