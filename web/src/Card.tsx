import { useState } from 'react'
import { get, request, type AutoCheck, type Element, type Finding, type Model, type Proposal } from './api'
import { labels, readable } from './label'

type CheckResult = {
  status: string
  reason?: string
  note: string
  rules?: number
  counts?: Record<string, number>
  total_findings?: number
  findings?: Finding[]
}

function Findings({ found }: { found?: Finding[] }) {
  return (
    <ul>
      {found?.map((f, i) => (
        <li key={i}>
          <strong>{f.status}</strong> {f.element} {f.rule.replace('KZ-NORM-', '')}: {f.message}
        </li>
      ))}
    </ul>
  )
}

const unevaluated = (counts: Record<string, number>) =>
  `${counts.insufficient_data ?? 0} need data, ${counts.not_evaluated ?? 0} not evaluated, ${counts.error ?? 0} errored`

/** What the server's own check said. It informs the decision; it never makes it. */
function Automatic({ checks }: { checks: AutoCheck }) {
  const { counts } = checks
  // Results stored before the server rule can say "done" although no rule was evaluated.
  const evaluated = !counts || ['pass', 'fail', 'warning'].some((s) => counts[s])
  return (
    <div className="checks">
      <p>
        {checks.status === 'done' && evaluated
          ? `Automatic draft norm check: ${checks.new_total} new problems.`
          : `Norms UNKNOWN: ${checks.reason ?? 'no norm rule was evaluated'}.`}
        {counts && ` ${unevaluated(counts)}.`}
      </p>
      <Findings found={checks.new} />
      <p className="muted">{checks.note}</p>
    </div>
  )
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
              ? `${result.rules} rules: ${result.total_findings} problems, ${result.counts?.pass ?? 0} passed, ${unevaluated(result.counts ?? {})}.`
              : `Norms UNKNOWN: ${result.reason}${result.counts ? ` (${result.rules} rules: ${unevaluated(result.counts)})` : ''}`}
          </p>
          <Findings found={result.findings} />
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
  const reject = () => run(() => request(`/proposals/${proposal.id}/reject`, {}))
  // its diff was against an older model, so it is not shown against this one
  if (proposal.state === 'STALE')
    return (
      <section className="card" aria-label="Out of date proposal">
        <h2>Proposal: out of date, not applied</h2>
        {proposal.note && <p>{proposal.note}</p>}
        <p>
          The model changed after this was proposed ({proposal.diff.added.length} added, {proposal.diff.changed.length} changed,{' '}
          {proposal.diff.removed.length} removed). Rebase makes a new proposal to review, if the change still does exactly the same.
        </p>
        <div className="actions">
          <button className="primary" onClick={() => run(() => request(`/proposals/${proposal.id}/rebase`, {}))}>
            Rebase
          </button>
          <button onClick={reject}>Dismiss</button>
        </div>
      </section>
    )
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
      {proposal.checks && <Automatic checks={proposal.checks} />}
      <Checks proposalId={proposal.id} />
      <div className="actions">
        {stale && <p role="alert">Out of date: the model changed.</p>}
        <button className="primary" disabled={stale} onClick={() => run(() => request(`/proposals/${proposal.id}/approve`, { digest: proposal.digest }))}>
          Approve
        </button>
        <button onClick={reject}>Reject</button>
      </div>
    </section>
  )
}
