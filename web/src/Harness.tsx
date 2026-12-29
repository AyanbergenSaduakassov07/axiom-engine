import { useEffect, useRef, useState, type ReactNode } from 'react'
import { get, request } from './api'
import Icon from './Icon'

type Line = { kind: string; text: string }
type State = { running: boolean; available: boolean; lines: Line[] }

const EXAMPLES = ['Build a two-room house with one door and two windows', 'Move the east wall 0.5 m out', 'Add a flat roof over the whole house']

/** Chat with your own Claude Code, limited to Axiom's tools. The proposal card sits in the conversation. */
export default function Harness({ projectId, command, selection, children }: { projectId: string; command: string; selection: string; children?: ReactNode }) {
  const [state, setState] = useState<State>({ running: false, available: true, lines: [] })
  const [prompt, setPrompt] = useState('')
  const [model, setModel] = useState(() => localStorage.getItem('axiom-model') ?? 'sonnet')
  const [error, setError] = useState('')
  const log = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const poll = () => get<State>('/agent').then(setState).catch((e: Error) => setError(e.message))
    poll()
    const timer = setInterval(poll, 1000)
    return () => clearInterval(timer)
  }, [])

  const hasCard = Boolean(children)
  useEffect(() => {
    log.current?.scrollTo(0, log.current.scrollHeight)
  }, [state.lines.length, hasCard])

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

  const submit = async (text = prompt) => {
    if (!text.trim() || !projectId || state.running) return
    const context = selection ? `\n(Selected element: ${selection})` : ''
    if (await send('/agent', { project_id: projectId, prompt: text + context, model })) setPrompt('')
  }

  return (
    <section className="chat" aria-label="Agent chat">
      <header>
        <strong>Claude Code</strong>
        <span className="muted">your plan · proposes only</span>
        <button title="New chat" aria-label="New chat" disabled={state.running} onClick={() => send('/agent/reset', {})}>
          <Icon name="plus" size={16} />
        </button>
      </header>
      <div ref={log} className="thread" aria-live="polite">
        {state.lines.length === 0 && (
          <div className="welcome">
            <p>Describe a change. You review it in the model before anything is applied.</p>
            {EXAMPLES.map((text) => (
              <button key={text} onClick={() => submit(text)} disabled={!projectId || !state.available}>
                {text}
              </button>
            ))}
          </div>
        )}
        {state.lines.map((line, i) => (
          <div key={i} className={`msg ${line.kind}`}>
            {line.text}
          </div>
        ))}
        {state.running && <div className="msg working">Working</div>}
        {children}
      </div>
      {!state.available && <p role="alert">Claude Code is not installed on this computer.</p>}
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
          placeholder="Ask for a change to the model"
          aria-label="Change request"
          rows={3}
          maxLength={3900}
        />
        <div className="composer-bar">
          <select
            aria-label="Model"
            value={model}
            onChange={(e) => {
              setModel(e.target.value)
              localStorage.setItem('axiom-model', e.target.value)
            }}
          >
            <option value="sonnet">Sonnet</option>
            <option value="opus">Opus</option>
            <option value="haiku">Haiku</option>
          </select>
          {state.running ? (
            <button type="button" className="send" aria-label="Stop" onClick={() => send('/agent/cancel', {})}>
              <Icon name="stop" size={16} />
            </button>
          ) : (
            <button className="send" aria-label="Send" disabled={!projectId || !state.available || !prompt.trim()}>
              <Icon name="send" size={16} />
            </button>
          )}
        </div>
      </form>
      <details className="terminal">
        <summary>Use your own terminal</summary>
        <code>{command}</code>
      </details>
    </section>
  )
}
