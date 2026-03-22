/** Dev: Vite proxies /api → Flask. Prod: set VITE_API_URL=http://127.0.0.1:5000 (needs Flask CORS). */
export function apiBase(): string {
  const env = import.meta.env.VITE_API_URL as string | undefined
  if (env && env.trim()) return env.replace(/\/$/, '')
  return '/api'
}

export type Health = {
  ollama_reachable: boolean
  chroma_ok: boolean
  indexed_chunks: number | null
}

export type IngestResult = {
  indexed_chunks?: number
  files_seen?: number
  message?: string
  error?: string
}

export type QueryResult = {
  answer: string
  sources: string[]
  retrieved: number
  confidence?: string
  best_distance?: number | null
  error?: string
}

async function parseJson(res: Response): Promise<unknown> {
  const text = await res.text()
  try {
    return JSON.parse(text)
  } catch {
    throw new Error(text.slice(0, 200) || `HTTP ${res.status}`)
  }
}

export async function fetchHealth(): Promise<Health> {
  const res = await fetch(`${apiBase()}/health`)
  const data = (await parseJson(res)) as Health
  if (!res.ok) throw new Error('Health check failed')
  return data
}

export async function postIngest(reset: boolean): Promise<IngestResult> {
  const res = await fetch(`${apiBase()}/ingest`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reset }),
  })
  const data = (await parseJson(res)) as IngestResult
  if (!res.ok) throw new Error(data.error || `Ingest failed (${res.status})`)
  return data
}

export async function postQuery(
  question: string,
  nResults: number
): Promise<QueryResult> {
  const res = await fetch(`${apiBase()}/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, n_results: nResults }),
  })
  const data = (await parseJson(res)) as QueryResult
  if (!res.ok) throw new Error(data.error || `Query failed (${res.status})`)
  return data
}
