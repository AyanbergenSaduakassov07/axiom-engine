import { useEffect, useState } from 'react'
import { get } from './api'

type Window = { window: string; used: number; resets: string }

/** What is left of your own plan, as Claude Code or Codex reports it. Refreshes every five minutes and after a run. */
export default function Quota({ provider, running }: { provider: string; running: boolean }) {
  const [all, setAll] = useState<Record<string, Window[]>>()
  const supported = provider === 'claude' || provider === 'codex'

  useEffect(() => {
    if (!supported || running) return
    const read = () => get<Record<string, Window[]>>('/agent/quota').then(setAll).catch(() => setAll({}))
    read()
    const timer = setInterval(read, 300_000)
    return () => clearInterval(timer)
  }, [supported, running])

  if (!supported) return <p className="usage">This provider does not report a remaining limit to Axiom.</p>
  if (!all) return <p className="usage">Reading your plan limits…</p>
  if (!all[provider]?.length) return <p className="usage">Plan limits could not be read.</p>
  return (
    <div className="usage quota">
      {all[provider].map((w) => (
        <label key={w.window}>
          <span>{w.window}</span>
          <meter min={0} max={100} low={15} high={40} optimum={100} value={100 - w.used} />
          <span>
            {Math.round(100 - w.used)}% left{w.resets && `, resets ${w.resets}`}
          </span>
        </label>
      ))}
    </div>
  )
}
