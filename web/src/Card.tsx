import { useState } from 'react'
import { get, request, type Element, type Model, type Proposal } from './api'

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

export default function Card({ proposal, before, head, run }: { proposal: Proposal; before: Model; head: number; run: (a: () => Promise<unknown>) => void }) {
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
