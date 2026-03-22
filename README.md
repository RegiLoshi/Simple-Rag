# 3I-RAG

A **local retrieval-augmented generation (RAG)** app: you put documents in a folder, index them into a vector database with **Ollama** embeddings, then ask questions answered by a **local LLM** grounded in those chunks. Includes a **Flask REST API** and a **React** web UI.

### Screenshots

**Start screen** — empty chat, sidebar (ingest + chunk slider), and live **Ollama** / **Chroma** / chunk count in the header.

![3I-RAG — start screen](images/start.png)

**Sample output** — assistant reply with **Sources**, **Confidence**, **Retrieved**, and **best distance** from vector search.

![3I-RAG — sample query output](images/sample_output.png)

---

## What this project does

1. **Ingest** — Walks `backend/data/raw`, reads `.txt`, `.md`, and `.pdf`, splits text into overlapping chunks, and stores each chunk in **Chroma** with metadata (`source` = path under `data/raw` so you keep folder structure).
2. **Embed** — Uses **Ollama** (`nomic-embed-text` by default) so vectors never leave your machine (unless you point Ollama elsewhere).
3. **Query** — Embeds your question, retrieves the nearest chunks from Chroma, builds a prompt with numbered excerpts, and calls **Ollama chat** (`llama3.2:3b` by default) with low temperature and citation-style instructions.
4. **Operate** — Optional **distance-based confidence** flag, **health** endpoint, **CORS** for the frontend, and **long HTTP timeouts** for slow first-time model loads on Apple Silicon.

---

## Tech stack

| Layer | Choice |
|--------|--------|
| **API** | Python 3.11+, **Flask** |
| **Vector DB** | **Chroma** (persistent, on-disk under `data/chroma`) |
| **Embeddings & LLM** | **Ollama** (HTTP API + `ollama` Python client) |
| **Chunking** | **LangChain** `RecursiveCharacterTextSplitter` |
| **PDFs** | **pypdf** |
| **Frontend** | **Vite**, **React 19**, **TypeScript** |
| **Config** | **`python-dotenv`** (`backend/.env`); paths resolved relative to `backend/` |

---

## Repository layout

```
3I-RAG/
├── images/                 # README screenshots
├── backend/
│   ├── app.py              # Flask: /health, /ingest, /query
│   ├── requirements.txt
│   ├── .env                # secrets & model names (create from example below)
│   ├── data/
│   │   ├── raw/            # YOUR documents go here
│   │   └── chroma/         # vector index (generated)
│   └── rag/
│       ├── config.py       # env → settings
│       ├── store.py        # Chroma + Ollama embedding client (with long timeout)
│       ├── ingest.py       # file walk, chunk, upsert
│       └── chain.py        # retrieve + Ollama chat
└── frontend/
    ├── src/                # React app (chat + ingest controls)
    ├── vite.config.ts      # dev proxy /api → localhost:5000
    └── README.md           # frontend-only notes
```

**Git:** `.gitignore` keeps `backend/.env`, virtualenvs, `frontend/node_modules`/`dist`, `data/chroma/`, and everything under `data/raw/` out of the repo (only `data/raw/.gitkeep` is tracked). Add your own docs locally; use `git add -f path` only if you intentionally want to commit a file.

---

## Prerequisites

- **Python 3.11+**
- **Node.js 20+** (for the UI)
- **[Ollama](https://ollama.com/)** installed and running
- Models pulled (names must match `.env`):

  ```bash
  ollama pull llama3.2:3b          # or another CHAT_MODEL you configure
  ollama pull nomic-embed-text     # EMBED_MODEL
  ```

---

## Backend setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create **`backend/.env`** (paths are relative to the `backend/` directory):

```env
CHROMA_DIR=./data/chroma
DATA_DIR=./data/raw
OLLAMA_BASE_URL=http://localhost:11434
CHAT_MODEL=llama3.2:3b
EMBED_MODEL=nomic-embed-text
COLLECTION_NAME=rag_collection

# Optional tuning:
# CHUNK_SIZE=1200
# CHUNK_OVERLAP=200
# DEFAULT_N_RESULTS=6
# RAG_DISTANCE_THRESHOLD=     # L2 gate; tune using /query best_distance
```

Run the API:

```bash
cd backend
source .venv/bin/activate
python app.py
```

Default: **http://127.0.0.1:5000**

### API quick reference

| Method | Path | Body / notes |
|--------|------|----------------|
| `GET` | `/health` | `{ ollama_reachable, chroma_ok, indexed_chunks }` |
| `POST` | `/ingest` | `{ "reset": true }` — full reindex; `false` upserts by chunk id |
| `POST` | `/query` | `{ "question": "…", "n_results": 8 }` — returns `answer`, `sources`, `retrieved`, `confidence`, `best_distance` |

Example:

```bash
curl -s http://127.0.0.1:5000/health | python3 -m json.tool
curl -s -X POST http://127.0.0.1:5000/ingest -H 'Content-Type: application/json' -d '{"reset": true}'
curl -s -X POST http://127.0.0.1:5000/query -H 'Content-Type: application/json' \
  -d '{"question": "Your question here", "n_results": 8}' | python3 -m json.tool
```

---

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (usually **http://localhost:5173**). The dev server **proxies** `/api` → `http://127.0.0.1:5000`, so keep Flask running on port 5000.

**Production build** (UI talks to Flask by URL + CORS):

```bash
cd frontend
VITE_API_URL=http://127.0.0.1:5000 npm run build
```

Serve the `frontend/dist/` folder; Flask already sends permissive CORS headers for browser access.

---

## Day-to-day usage

1. Copy or save documents under **`backend/data/raw/`** (subfolders allowed).
2. **Re-index** after adding or changing files: UI **“Run ingest”** with *Clear index first* checked, or `POST /ingest` with `"reset": true`.
3. **Ask questions** in the UI or via `POST /query`; use higher **`n_results`** for long manuals (e.g. 8–12).
4. Watch **`sources`** and **`best_distance`** in responses; set **`RAG_DISTANCE_THRESHOLD`** only after you’ve seen typical distances on your corpus.

---

## Troubleshooting

| Issue | What to try |
|--------|-------------|
| Ingest **times out** | First Ollama embed load is slow; `store.py` uses extended httpx timeouts. Warm up: `ollama run nomic-embed-text ""` then ingest again. |
| **No files found** | Only `.txt` / `.md` / `.pdf`; hidden path segments (e.g. `.git`) are skipped. |
| **Empty PDF text** | Likely scanned images; needs OCR outside this project. |
| **RAM / freezes on Mac** | Use a smaller **`CHAT_MODEL`** (e.g. `llama3.2:1b`) or close other apps. |
| UI can’t reach API | Flask on 5000? For built UI, set **`VITE_API_URL`** and rebuild. |

---

## License

Use and modify for your own projects; attribute third-party docs (e.g. Python manual, Gutenberg texts) per their licenses.
