import os
from pathlib import Path

from dotenv import load_dotenv

# Paths in .env are relative to the backend/ directory (where app.py lives), not the shell cwd.
_BACKEND_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_BACKEND_ROOT / ".env")


def _resolved_path(env_key: str, default: str) -> str:
    raw = os.getenv(env_key, default)
    p = Path(raw)
    if p.is_absolute():
        return str(p)
    return str((_BACKEND_ROOT / p).resolve())


CHROMA_DIR = _resolved_path("CHROMA_DIR", "data/chroma")
DATA_DIR = _resolved_path("DATA_DIR", "data/raw")

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
CHAT_MODEL = os.getenv("CHAT_MODEL", "llama3.2:3b")
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")

COLLECTION_NAME = os.getenv("COLLECTION_NAME", "rag_collection")

# Ingest: chunking (tune for longer PDFs / code)
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1200"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))

# Query: default top-k (overridable per request)
DEFAULT_N_RESULTS = int(os.getenv("DEFAULT_N_RESULTS", "6"))


def _optional_float(key: str) -> float | None:
    raw = os.getenv(key)
    if raw is None or str(raw).strip() == "":
        return None
    return float(raw)


# Optional: Chroma default space is L2 — smaller distance = closer match.
# Raw values (e.g. hundreds) depend on embedding dim/model—tune using /query best_distance on your data.
# If set and the best hit exceeds this, we flag low confidence (see chain.py).
RAG_DISTANCE_THRESHOLD = _optional_float("RAG_DISTANCE_THRESHOLD")
