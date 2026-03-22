import { useCallback, useEffect, useRef, useState } from 'react'
import {
  apiBase,
  fetchHealth,
  postIngest,
  postQuery,
  type Health,
  type QueryResult,
} from './api'
import './App.css'

type ChatMessage =
  | { role: 'user'; content: string }
  | {
      role: 'assistant'
      content: string
      meta?: Pick<
        QueryResult,
        'sources' | 'retrieved' | 'confidence' | 'best_distance'
      >
    }

function StatusDot({ ok }: { ok: boolean }) {
  return (
    <span
      className={`status-dot ${ok ? 'status-dot--ok' : 'status-dot--bad'}`}
      title={ok ? 'OK' : 'Down'}
    />
  )
}

export default function App() {
  const [health, setHealth] = useState<Health | null>(null)
  const [healthErr, setHealthErr] = useState<string | null>(null)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [nResults, setNResults] = useState(8)
  const [queryLoading, setQueryLoading] = useState(false)
  const [ingestLoading, setIngestLoading] = useState(false)
  const [ingestNote, setIngestNote] = useState<string | null>(null)
  const [resetOnIngest, setResetOnIngest] = useState(true)
  const bottomRef = useRef<HTMLDivElement>(null)

  const refreshHealth = useCallback(async () => {
    try {
      setHealthErr(null)
      const h = await fetchHealth()
      setHealth(h)
    } catch (e) {
      setHealth(null)
      setHealthErr(e instanceof Error ? e.message : 'Unreachable')
    }
  }, [])

  useEffect(() => {
    refreshHealth()
    const t = setInterval(refreshHealth, 15000)
    return () => clearInterval(t)
  }, [refreshHealth])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, queryLoading])

  async function handleIngest() {
    setIngestLoading(true)
    setIngestNote(null)
    try {
      const r = await postIngest(resetOnIngest)
      if (r.message) setIngestNote(r.message)
      else
        setIngestNote(
          `Indexed ${r.indexed_chunks ?? 0} chunks from ${r.files_seen ?? 0} file(s).`
        )
      await refreshHealth()
    } catch (e) {
      setIngestNote(e instanceof Error ? e.message : 'Ingest failed')
    } finally {
      setIngestLoading(false)
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    const q = input.trim()
    if (!q || queryLoading) return
    setInput('')
    setMessages((m) => [...m, { role: 'user', content: q }])
    setQueryLoading(true)
    try {
      const r = await postQuery(q, nResults)
      setMessages((m) => [
        ...m,
        {
          role: 'assistant',
          content: r.answer,
          meta: {
            sources: r.sources,
            retrieved: r.retrieved,
            confidence: r.confidence,
            best_distance: r.best_distance,
          },
        },
      ])
    } catch (err) {
      setMessages((m) => [
        ...m,
        {
          role: 'assistant',
          content: `**Error:** ${err instanceof Error ? err.message : 'Request failed'}`,
        },
      ])
    } finally {
      setQueryLoading(false)
    }
  }

  return (
    <div className="app">
      <header className="header">
        <div className="brand">
          <div className="brand-mark" aria-hidden />
          <div>
            <h1 className="brand-title">3I-RAG</h1>
            <p className="brand-sub">Local Ollama · Chroma · your files</p>
          </div>
        </div>
        <div className="header-right">
          <div className="api-pill" title="API base URL">
            <span className="mono">{apiBase()}</span>
          </div>
          <div className="health-strip">
            {healthErr ? (
              <span className="health-badge health-badge--err">{healthErr}</span>
            ) : health ? (
              <>
                <span className="health-badge">
                  <StatusDot ok={health.ollama_reachable} />
                  Ollama
                </span>
                <span className="health-badge">
                  <StatusDot ok={health.chroma_ok} />
                  Chroma
                </span>
                <span className="health-badge health-badge--muted">
                  {health.indexed_chunks ?? '—'} chunks
                </span>
              </>
            ) : (
              <span className="health-badge health-badge--muted">…</span>
            )}
          </div>
        </div>
      </header>

      <div className="layout">
        <aside className="sidebar">
          <section className="panel">
            <h2 className="panel-title">Index</h2>
            <p className="panel-desc">
              Files in <code className="mono">backend/data/raw</code> are embedded
              into Chroma. Run after adding or changing documents.
            </p>
            <label className="check">
              <input
                type="checkbox"
                checked={resetOnIngest}
                onChange={(e) => setResetOnIngest(e.target.checked)}
              />
              Clear index first (full reindex)
            </label>
            <button
              type="button"
              className="btn btn-primary"
              disabled={ingestLoading}
              onClick={handleIngest}
            >
              {ingestLoading ? 'Indexing…' : 'Run ingest'}
            </button>
            {ingestNote && <p className="ingest-note">{ingestNote}</p>}
          </section>

          <section className="panel">
            <h2 className="panel-title">Retrieval</h2>
            <label className="slider-label">
              Chunks to retrieve: <strong>{nResults}</strong>
            </label>
            <input
              type="range"
              min={1}
              max={24}
              value={nResults}
              onChange={(e) => setNResults(Number(e.target.value))}
              className="slider"
            />
          </section>
        </aside>

        <main className="main">
          <div className="chat-card">
            <div className="chat-header">
              <h2 className="chat-title">Ask your documents</h2>
            </div>
            <div className="chat-body">
              {messages.length === 0 && !queryLoading && (
                <div className="empty-state">
                  <p>
                    Ask anything that might be answered from your indexed{' '}
                    <code>.txt</code>, <code>.md</code>, or <code>.pdf</code>{' '}
                    files.
                  </p>
                  <p className="muted">
                    Example: “How do I define a function in Python?” (if your manual
                    is indexed)
                  </p>
                </div>
              )}
              <ul className="msg-list">
                {messages.map((msg, i) => (
                  <li
                    key={i}
                    className={`msg msg--${msg.role}`}
                  >
                    <span className="msg-role">
                      {msg.role === 'user' ? 'You' : 'Assistant'}
                    </span>
                    <div className="msg-bubble">
                      <div className="msg-text">{msg.content}</div>
                      {msg.role === 'assistant' && msg.meta && (
                        <div className="msg-meta">
                          {msg.meta.sources && msg.meta.sources.length > 0 && (
                            <div>
                              <span className="meta-label">Sources</span>
                              <ul className="source-list">
                                {msg.meta.sources.map((s) => (
                                  <li key={s} className="mono">
                                    {s}
                                  </li>
                                ))}
                              </ul>
                            </div>
                          )}
                          <div className="meta-row">
                            {msg.meta.retrieved != null && (
                              <span>Retrieved: {msg.meta.retrieved}</span>
                            )}
                            {msg.meta.confidence && (
                              <span
                                className={
                                  msg.meta.confidence === 'low'
                                    ? 'meta-warn'
                                    : ''
                                }
                              >
                                Confidence: {msg.meta.confidence}
                              </span>
                            )}
                            {msg.meta.best_distance != null &&
                              msg.meta.best_distance !== undefined && (
                                <span className="mono meta-dim">
                                  dist {msg.meta.best_distance.toFixed(2)}
                                </span>
                              )}
                          </div>
                        </div>
                      )}
                    </div>
                  </li>
                ))}
                {queryLoading && (
                  <li className="msg msg--assistant">
                    <span className="msg-role">Assistant</span>
                    <div className="msg-bubble msg-bubble--typing">
                      <span className="typing-dot" />
                      <span className="typing-dot" />
                      <span className="typing-dot" />
                    </div>
                  </li>
                )}
              </ul>
              <div ref={bottomRef} />
            </div>
            <form className="composer" onSubmit={handleSubmit}>
              <textarea
                className="composer-input"
                rows={2}
                placeholder="Ask a question…"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault()
                    handleSubmit(e)
                  }
                }}
              />
              <button
                type="submit"
                className="btn btn-send"
                disabled={queryLoading || !input.trim()}
              >
                Send
              </button>
            </form>
          </div>
        </main>
      </div>
    </div>
  )
}
