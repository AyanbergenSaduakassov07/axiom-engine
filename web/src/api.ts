export type Point = [number, number]
export type Element = {
  type: string
  level?: string
  start?: Point
  at?: Point
  depth?: number
  angle?: number
  end?: Point
  points?: Point[]
  wall?: string
  slab?: string
  offset?: number
  width?: number
  thickness?: number
  wall_type?: string
  height?: number
  sill?: number
  name?: string
}
export type Model = { elements: Record<string, Element> }
export type Diff = { added: string[]; changed: string[]; removed: string[] }
export type Proposal = {
  id: string
  base: number
  digest: string
  state: string
  note: string
  diff: Diff
  result: Model
  operations: unknown[]
  checks: AutoCheck | null
}
export type Finding = { rule: string; status: string; element: string | null; message: string }
export type AutoCheck = { status: string; reason?: string; note: string; new_total?: number; new?: Finding[]; counts?: Record<string, number> }
export type Project = {
  id: string
  name: string
  head: number
  model: Model
  revisions: { number: number; note: string; created: string }[]
  proposals: Proposal[]
}

// a new server link opened in the same tab only changes the hash
addEventListener('hashchange', () => location.reload())

const fromHash = new URLSearchParams(location.hash.slice(1)).get('token')
if (fromHash) {
  sessionStorage.setItem('axiom-token', fromHash)
  history.replaceState(null, '', location.pathname)
}

export async function request(path: string, body?: unknown): Promise<Response> {
  const response = await fetch(`/api${path}`, {
    method: body === undefined ? 'GET' : 'POST',
    headers: {
      'x-axiom-token': sessionStorage.getItem('axiom-token') ?? '',
      'content-type': body instanceof Blob ? 'application/octet-stream' : 'application/json',
    },
    body: body === undefined ? undefined : body instanceof Blob ? body : JSON.stringify(body),
  })
  if (!response.ok) {
    const problem = await response.json().catch(() => ({}))
    throw new Error(problem.detail ?? `request failed (${response.status})`)
  }
  return response
}

export const get = async <T,>(path: string): Promise<T> => (await request(path)).json()
