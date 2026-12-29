import { useEffect, useRef, useState } from 'react'
import { get, request } from './api'

type State = { running: boolean; available: boolean; lines: { kind: string; text: string }[] }

const PREFIX: Record<string, string> = { you: '>', agent: ' ', tool: '$', error: '!', done: '=' }

/** The agent console: your own Claude Code, limited to Axiom's tools. */
export default function Harness({ projectId, command }: { projectId: string; command: string }) {
  const [state, setState] = useState<State>({ running: false, available: true, lines: [] })
  const [prompt, setPrompt] = useState('')
  const [error, setError] = useState('')
  const log = useRef<HTMLOListElement>(null)

  useEffect(() => {
    const poll = () => get<State>('/agent').then(setState).catch((e: Error) => setError(e.message))
    poll()
    const timer = setInterval(poll, 1000)
    return () => clearInterval(timer)
  }, [])

  useEffect(() => {
    log.current?.scrollTo(0, log.current.scrollHeight)
  }, [state.lines.length])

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

  const submit = async () => {
    if (!prompt.trim() || !projectId || state.running) return
    if (await send('/agent', { project_id: projectId, prompt })) setPrompt('')
  }

  return (
    <section className="harness" aria-label="Agent">
      <header className="panel-title">
        Agent: Claude Code <span className={state.running ? 'status busy' : 'status'}>{state.running ? 'working' : 'idle'}</span>
      </header>
      <ol ref={log} className="log" aria-live="polite">
        {state.lines.length === 0 && <li className="muted">Type a change below. It runs on your own Claude plan and can only propose.</li>}
        {state.lines.map((line, i) => (
          <li key={i} className={line.kind}>
            <span aria-hidden="true">{PREFIX[line.kind]}</span> {line.text}
          </li>
        ))}
      </ol>
      {!state.available && <p role="alert">Claude Code is not installed on this computer.</p>}
      {error && <p role="alert">{error}</p>}
      <form
        onSubmit={(e) => {
          e.preventDefault()
          submit()
        }}
      >
        <textarea
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              submit()
            }
          }}
          placeholder="Move the east wall 0.5 m out"
          aria-label="Change request"
          rows={2}
          maxLength={4000}
        />
        {state.running ? (
          <button type="button" onClick={() => send('/agent/cancel', {})}>
            Stop
          </button>
        ) : (
          <button disabled={!projectId || !state.available}>Run</button>
        )}
      </form>
      <details>
        <summary>Use your own terminal instead</summary>
        <code>{command}</code>
      </details>
    </section>
  )
}
