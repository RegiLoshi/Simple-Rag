from pathlib import Path

from langchain.text_splitter import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from rag.config import CHUNK_OVERLAP, CHUNK_SIZE, DATA_DIR
from rag.store import collection, reset_collection

TEXT_SUFFIXES = {".txt", ".md", ".markdown"}
PDF_SUFFIXES = {".pdf"}


def _splitter() -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        length_function=len,
    )


def _read_text_file(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _read_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    parts = []
    for page in reader.pages:
        t = page.extract_text()
        if t:
            parts.append(t)
    return "\n\n".join(parts)


def _load_file(path: Path) -> str | None:
    suf = path.suffix.lower()
    if suf in TEXT_SUFFIXES:
        return _read_text_file(path)
    if suf in PDF_SUFFIXES:
        return _read_pdf(path)
    return None


def _iter_source_files(root: Path):
    root = root.resolve()
    if not root.is_dir():
        return
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(p.startswith(".") for p in path.relative_to(root).parts):
            continue
        if path.suffix.lower() in TEXT_SUFFIXES | PDF_SUFFIXES:
            yield path


def ingest(reset: bool = False) -> dict:
    """
    Load files under DATA_DIR, chunk, embed with Ollama, store in Chroma.
    Metadata preserves relative path so answers can cite file structure.
    """
    root = Path(DATA_DIR)
    if not root.is_dir():
        root.mkdir(parents=True, exist_ok=True)

    if reset:
        reset_collection()

    col = collection()
    ids: list[str] = []
    documents: list[str] = []
    metadatas: list[dict] = []

    for path in _iter_source_files(root):
        rel = path.relative_to(root).as_posix()
        text = _load_file(path)
        if not text or not text.strip():
            continue
        chunks = _splitter().split_text(text)
        for i, chunk in enumerate(chunks):
            ids.append(f"{rel}#{i}")
            documents.append(chunk)
            metadatas.append(
                {
                    "source": rel,
                    "chunk_index": i,
                }
            )

    if not ids:
        return {"indexed_chunks": 0, "files_seen": 0, "message": "No text/pdf files found."}

    # Chroma add in batches to avoid huge payloads
    batch = 64
    for start in range(0, len(ids), batch):
        end = start + batch
        col.upsert(
            ids=ids[start:end],
            documents=documents[start:end],
            metadatas=metadatas[start:end],
        )

    files_seen = len({m["source"] for m in metadatas})
    return {"indexed_chunks": len(ids), "files_seen": files_seen}
