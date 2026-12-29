import { useState } from 'react'
import { get, request, type Element, type Model, type Proposal } from './api'
import { labels, readable } from './label'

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
        <select value={use} onChange={(e) => (setUse(e.target.value), setState({ id: proposalId }))}>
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

type Names = Record<string, string>

const describe = (el: Element, names: Names) =>
  Object.entries(el)
    .filter(([key]) => key !== 'type' && key !== 'name')
    .map(([key, value]) => `${key} ${readable(key, value, names)}`)
    .join(', ')

function changes(before: Element, after: Element, names: Names) {
  const keys = new Set([...Object.keys(before), ...Object.keys(after)]) as Set<keyof Element>
  return [...keys]
    .filter((k) => JSON.stringify(before[k]) !== JSON.stringify(after[k]))
    .map((k) => `${k}: ${readable(k, before[k], names)} → ${readable(k, after[k], names)}`)
    .join('; ')
}

export default function Card({ proposal, before, head, run }: { proposal: Proposal; before: Model; head: number; run: (a: () => Promise<unknown>) => void }) {
  const stale = proposal.base !== head
  const names = labels({ ...before.elements, ...proposal.result.elements })
  return (
    <section className="card" aria-label="Proposal waiting for approval">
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
                  <li key={id} className={kind}>
                    <strong title={`id ${id}`}>{names[id]}</strong>{' '}
                    {kind === 'changed' ? changes(before.elements[id], el, names) : describe(el, names)}
                  </li>
                )
              })}
            </ul>
          </details>
        ) : null,
      )}
      <Checks proposalId={proposal.id} />
      <div className="actions">
        {stale && <p role="alert">Out of date: the model changed.</p>}
        <button className="primary" disabled={stale} onClick={() => run(() => request(`/proposals/${proposal.id}/approve`, { digest: proposal.digest }))}>
          Approve
        </button>
        <button onClick={() => run(() => request(`/proposals/${proposal.id}/reject`, {}))}>Reject</button>
      </div>
    </section>
  )
}
