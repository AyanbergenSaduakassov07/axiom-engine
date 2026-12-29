import { useEffect, useRef, useState, type ReactNode } from 'react'
import { get, request } from './api'
import Icon from './Icon'
import Quota from './Quota'
import { waitsFor } from './waits'
import SwarmPlan, { type Task } from './SwarmPlan'

type Line = { kind: string; text: string; partial?: boolean }
type Model = { id: string; label: string; efforts: string[]; context: number | null }
type Provider = { id: string; installed: boolean; models: Model[]; note: string }
type Info = { model?: string; effort?: string; context_used?: number; context_window?: number | null; limit?: { status?: string; rateLimitType?: string; resetsAt?: number; utilization?: number } }
type State = { running: boolean; providers: Provider[]; lines: Line[]; plan: Task[]; plan_project: string; spent?: { tasks: number; tokens: number }; caps?: { tasks: number; tokens: number }; info?: Info; usage?: Record<string, { input: number; output: number; cost_usd: number }> }
type Project = { proposals: { state: string }[] }
const firstReady = (plan: Task[]) => plan.findIndex((t) => t.status === 'queued' && !waitsFor(t, plan).length)
const BUILDING_USES = ['residential', 'school', 'preschool', 'healthcare', 'public', 'administrative', 'multifunctional']

const NAMES: Record<string, string> = { claude: 'Claude Code', codex: 'Codex', api: 'Other API', mcp: 'Antigravity / other' }
const saved = (key: string, otherwise: string) => localStorage.getItem(`axiom-${key}`) ?? otherwise

const EXAMPLES = ['Build a two-room house with one door and two windows', 'Move the east wall 0.5 m out', 'Add a flat roof over the whole house']

type Props = { projectId: string; connect: { command: string; json: string }; selection: string; children?: ReactNode }

/** Chat or swarm with the AI you choose, limited to Axiom's tools. The proposal card sits in the conversation. */
export default function Harness({ projectId, connect, selection, children }: Props) {
  const [state, setState] = useState<State>({ running: false, providers: [], lines: [], plan: [], plan_project: '' })
  const [prompt, setPrompt] = useState('')
  const [tab, setTab] = useState<'chat' | 'swarm'>('chat')
  const [provider, setProvider] = useState(() => saved('provider', 'claude'))
  const [models, setModels] = useState<Record<string, string>>(() => ({ claude: saved('model-claude', 'sonnet'), codex: saved('model-codex', ''), api: saved('model-api', '') }))
  const [baseUrl, setBaseUrl] = useState(() => saved('api-url', ''))
  const [apiKey, setApiKey] = useState('') // memory only, never stored
  const [efforts, setEfforts] = useState<Record<string, string>>(() => ({ claude: saved('effort-claude', 'medium'), codex: saved('effort-codex', 'medium'), api: saved('effort-api', '') }))
  const [auto, setAuto] = useState(false)
  const [buildingUse, setBuildingUse] = useState(() => saved('building-use', ''))
  const [typedCaps, setCaps] = useState(() => ({ tasks: localStorage.getItem('axiom-cap-tasks'), tokens: localStorage.getItem('axiom-cap-tokens') }))
  const launchedAt = useRef<number | null>(null) // the task this swarm session started
  const launching = useRef(false)
  const [offered, setOffered] = useState<string[]>([])
  const [error, setError] = useState('')
  const log = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const poll = () => get<State>('/agent').then(setState).catch((e: Error) => setError(e.message))
    poll()
    const timer = setInterval(poll, state.running ? 300 : 1000) // faster while a reply is being written
    return () => clearInterval(timer)
  }, [state.running])

  const hasCard = Boolean(children)
  const lastText = state.lines.at(-1)?.text
  useEffect(() => {
    log.current?.scrollTo(0, log.current.scrollHeight)
  }, [state.lines.length, lastText, hasCard])

  const send = async (path: string, body: unknown) => {
    try {
      setState(await (await request(path, body)).json())
      setError('')
      return true
    } catch (e) {
      setError((e as Error).message)
      return false
    }
  }

  const info = state.providers.find((p) => p.id === provider)
  const listed = info?.models ?? []
  // a saved model the tool no longer lists (or an old effort value) must not reach its command line
  const known = provider === 'api' || listed.some((m) => m.id === models[provider])
  const model = (known && models[provider]) || listed[0]?.id || ''
  const entry = listed.find((m) => m.id === model)
  const choices = provider === 'api' ? ['low', 'medium', 'high'] : (entry?.efforts ?? [])
  const effort = choices.includes(efforts[provider]) ? efforts[provider] : ''
  const connection = { provider, model, effort, base_url: baseUrl, api_key: apiKey, building_use: buildingUse }
  const meter = state.info
  const size = meter?.context_window
  const filled = meter?.context_used && size ? Math.min(1, meter.context_used / size) : 0
  const ready = Boolean(projectId && info?.installed && !state.running)
  const used = state.usage?.[provider]
  // empty: no cap; a browser that never set one shows what the server last used
  const caps = { tasks: typedCaps.tasks ?? String(state.caps?.tasks || ''), tokens: typedCaps.tokens ?? String(state.caps?.tokens || '') }
  const plan = state.plan_project === projectId ? state.plan : []
  const next = firstReady(plan)
  const queued = plan.filter((t) => t.status === 'queued')
  // the last task, or one that a queued task waits for, was not applied
  const retryable = plan.some(
    (t, i) => ['rejected', 'failed'].includes(t.status) && (i === plan.length - 1 || queued.some((q) => q.depends_on?.includes(t.id ?? ''))),
  )

  const remember = (key: string, value: string) => localStorage.setItem(`axiom-${key}`, value)
  const pick = (value: string) => {
    setModels((m) => ({ ...m, [provider]: value }))
    remember(`model-${provider}`, value)
  }
  const pickEffort = (value: string) => {
    setEfforts((e) => ({ ...e, [provider]: value }))
    remember(`effort-${provider}`, value)
  }

  const setCap = (key: 'tasks' | 'tokens', value: string) => {
    setCaps((c) => ({ ...c, [key]: value }))
    remember(`cap-${key}`, value)
  }
  const taskEfforts = provider === 'api' ? choices : [...new Set(listed.flatMap((m) => m.efforts))]

  const submit = async (text = prompt) => {
    if (!text.trim() || !ready) return
    const context = selection ? `\n(Selected element: ${selection})` : ''
    if (await send(tab === 'swarm' ? '/agent/plan' : '/agent', { ...connection, project_id: projectId, prompt: text + context })) setPrompt('')
  }

  const launch = async () => {
    launchedAt.current = null
    if (next < 0 && !(await send('/agent/retry', {}))) return
    setAuto(true)
  }

  // the swarm moves on only when the server says the last task was applied
  useEffect(() => {
    if (!auto || state.running || launching.current) return
    launching.current = true
    const pause = (why: string) => {
      setAuto(false)
      setError(why)
    }
    // the project first: a task still "waiting" afterwards has no proposal to approve
    get<Project>(`/projects/${projectId}`)
      .then(async (project) => {
        if (project.proposals.some((p) => p.state === 'AWAITING_APPROVAL')) return
        const fresh = await get<State>('/agent')
        if (fresh.running || fresh.plan_project !== projectId) return
        // dependencies can launch out of list order, so follow the task this session started
        const last = launchedAt.current ?? fresh.plan.findLastIndex((t) => t.status !== 'queued')
        const status = fresh.plan[last]?.status
        if (status === 'waiting') return pause('Swarm paused: the last proposal is out of date. Rebase or dismiss it.')
        if (launchedAt.current !== null && (status === 'rejected' || status === 'failed')) {
          await send('/agent/retry', {})
          return pause('Swarm paused: the last task was not applied. Launch again to retry it.')
        }
        const index = firstReady(fresh.plan)
        if (index < 0) return setAuto(false)
        launchedAt.current = index
        const limits = { max_tasks: Number(caps.tasks), max_tokens: Number(caps.tokens) }
        if (!(await send('/agent/task', { ...connection, ...limits, project_id: projectId, index }))) setAuto(false)
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => (launching.current = false))
  })

  return (
    <section className="chat" aria-label="Agent chat">
      <header>
        <select
          aria-label="AI agent"
          value={provider}
          onChange={(e) => {
            setProvider(e.target.value)
            remember('provider', e.target.value)
          }}
        >
          {Object.entries(NAMES).map(([id, name]) => (
            <option key={id} value={id}>
              {name}
            </option>
          ))}
        </select>
        <span role="tablist" aria-label="Mode">
          {(['chat', 'swarm'] as const).map((t) => (
            <button key={t} role="tab" aria-selected={tab === t} onClick={() => setTab(t)}>
              {t === 'chat' ? 'Chat' : 'Swarm'}
            </button>
          ))}
        </span>
        <button className="new" title="New chat" aria-label="New chat" disabled={state.running} onClick={() => (setAuto(false), send('/agent/reset', {}))}>
          <Icon name="plus" size={16} />
        </button>
      </header>
      <p className="note">{info?.note}</p>
      {provider === 'mcp' && listed.length > 0 && (
        <details className="note">
          <summary>Antigravity offers {listed.length} models now; pick one inside Antigravity</summary>
          {listed.map((m) => m.label).join(', ')}
        </details>
      )}
      {provider === 'api' && (
        <div className="api">
          <input aria-label="API address" placeholder="https://…/v1" value={baseUrl} onChange={(e) => (setBaseUrl(e.target.value), remember('api-url', e.target.value))} />
          <input aria-label="API key" type="password" autoComplete="off" placeholder="API key (not saved)" value={apiKey} onChange={(e) => setApiKey(e.target.value)} />
          <button
            type="button"
            onClick={() =>
              request('/agent/models', connection)
                .then((r) => r.json())
                .then((r: { models: string[] }) => (setOffered(r.models), setError('')))
                .catch((e: Error) => setError(e.message))
            }
          >
            {offered.length ? `${offered.length} models` : 'Load models'}
          </button>
        </div>
      )}
      {tab === 'swarm' && state.plan_project === projectId && state.spent && (
        <section className="plan-list" aria-label="Swarm plan">
          <SwarmPlan
            plan={plan}
            provider={provider}
            models={listed}
            efforts={taskEfforts}
            locked={auto || state.running}
            onSave={(done, tasks) => send('/agent/plan/edit', { ...connection, project_id: projectId, done, tasks })}
          />
          <div className="caps">
            {(['tasks', 'tokens'] as const).map((k) => (
              <label key={k}>
                Max {k}
                <input type="number" min={0} step={1} placeholder="no cap" value={caps[k]} onChange={(e) => setCap(k, e.target.value)} />
              </label>
            ))}
            <small>
              Used: {state.spent.tasks} tasks, {state.spent.tokens.toLocaleString()} tokens
            </small>
          </div>
          <button className="primary" disabled={next < 0 && !retryable} onClick={() => (auto ? setAuto(false) : launch())}>
            {next < 0 && !auto ? (retryable ? 'Retry failed task' : queued.length ? 'Waiting on a task' : 'All tasks launched') : auto ? 'Pause swarm' : 'Launch swarm'}
          </button>
        </section>
      )}
      <div ref={log} className="thread" aria-live="polite">
        {state.lines.length === 0 && tab === 'chat' && (
          <div className="welcome">
            <p>Describe a change. You review it in the model before anything is applied.</p>
            {EXAMPLES.map((text) => (
              <button key={text} onClick={() => submit(text)} disabled={!ready}>
                {text}
              </button>
            ))}
          </div>
        )}
        {tab === 'swarm' && plan.length === 0 && (
          <div className="welcome">
            <p>Describe the whole goal. The agent plans it as tasks, rates each one, and assigns a model by difficulty. You approve every change.</p>
          </div>
        )}
        {state.lines.map((line, i) => (
          // hidden from screen readers while it grows; the finished line is a new node and is read once
          <div key={line.partial ? 'partial' : i} className={`msg ${line.kind}`} aria-hidden={line.partial}>
            {line.text}
          </div>
        ))}
        {state.running && <div className="msg working">Working</div>}
        {children}
      </div>
      {info && !info.installed && <p role="alert">{NAMES[provider]} is not installed on this computer.</p>}
      {error && <p role="alert">{error}</p>}
      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault()
          submit()
        }}
      >
        {selection && <span className="chip">{selection}</span>}
        <textarea
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              submit()
            }
          }}
          placeholder={tab === 'swarm' ? 'Describe the goal to plan' : 'Ask for a change to the model'}
          aria-label="Change request"
          rows={3}
          maxLength={3900}
        />
        <div className="composer-bar">
          <span className="pickers">
            {provider === 'api' ? (
              <>
                <input aria-label="Model" list="api-models" placeholder="model name" value={models.api} onChange={(e) => pick(e.target.value)} />
                <datalist id="api-models">
                  {offered.map((m) => (
                    <option key={m} value={m} />
                  ))}
                </datalist>
              </>
            ) : (
              <select aria-label="Model" value={model} onChange={(e) => pick(e.target.value)} disabled={!listed.length || provider === 'mcp'}>
                {listed.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.label}
                  </option>
                ))}
              </select>
            )}
            {choices.length > 0 && (
              <select aria-label="Reasoning effort" value={effort} onChange={(e) => pickEffort(e.target.value)}>
                <option value="">default effort</option>
                {choices.map((c) => (
                  <option key={c} value={c}>
                    {c === 'xhigh' ? 'extra high' : c}
                  </option>
                ))}
              </select>
            )}
            <button type="button" className="quiet" title="Ask the tools for their model lists again" aria-label="Reload model lists" onClick={() => send('/agent/refresh', {})}>
              ↻
            </button>
          </span>
          {state.running ? (
            <button type="button" className="send" aria-label="Stop" onClick={() => send('/agent/cancel', {})}>
              <Icon name="stop" size={16} />
            </button>
          ) : (
            <button className="send" aria-label="Send" disabled={!ready || !prompt.trim()}>
              <Icon name="send" size={16} />
            </button>
          )}
        </div>
      </form>
      {provider !== 'mcp' && (
        <label className="note">
          Check norms automatically{' '}
          <select value={buildingUse} onChange={(e) => (setBuildingUse(e.target.value), remember('building-use', e.target.value))}>
            <option value="">off</option>
            {BUILDING_USES.map((u) => (
              <option key={u}>{u}</option>
            ))}
          </select>
        </label>
      )}
      <Quota provider={provider} running={state.running} />
      {meter?.model && (
        <div className="usage">
          <div>
            Last run: {meter.model}
            {meter.effort && `, ${meter.effort} effort`}
          </div>
          {filled > 0 && size ? (
            <>
              <meter min={0} max={1} high={0.7} optimum={0} value={filled} aria-label="Context used" />
              {meter.context_used!.toLocaleString()} of {size.toLocaleString()} context, {Math.round((1 - filled) * 100)}% left
            </>
          ) : (
            size && <div>Context window {size.toLocaleString()}; this tool does not report how full it is.</div>
          )}
          {meter.limit?.status && (
            <div>
              Plan limit: {meter.limit.status}
              {meter.limit.utilization !== undefined && `, ${Math.round(meter.limit.utilization * 100)}% used`}
              {meter.limit.resetsAt && `, resets ${new Date(meter.limit.resetsAt * 1000).toLocaleTimeString()}`}
            </div>
          )}
        </div>
      )}
      {used && (
        <p className="usage">
          Total: {used.input.toLocaleString()} tokens in, {used.output.toLocaleString()} out
          {used.cost_usd > 0 && `, about $${used.cost_usd.toFixed(3)} at API prices`}
        </p>
      )}
      <details className="terminal" key={provider} open={provider === 'mcp'}>
        <summary>Connect your own tool</summary>
        Claude Code in a terminal:
        <code>{connect.command}</code>
        Antigravity, Cursor and other MCP clients:
        <code>{connect.json}</code>
      </details>
    </section>
  )
}
