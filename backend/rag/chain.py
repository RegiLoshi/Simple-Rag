from ollama import Client

from rag.config import (
    CHAT_MODEL,
    DEFAULT_N_RESULTS,
    OLLAMA_BASE_URL,
    RAG_DISTANCE_THRESHOLD,
)
from rag.store import collection


def _client() -> Client:
    return Client(host=OLLAMA_BASE_URL.rstrip("/"))


def rag_query(question: str, n_results: int | None = None) -> dict:
    """
    Retrieve top chunks from Chroma, then answer with Ollama chat model.
    """
    col = collection()
    count = col.count()
    if count == 0:
        return {
            "answer": "The index is empty. Add files under DATA_DIR and call POST /ingest.",
            "sources": [],
            "retrieved": 0,
            "confidence": "none",
            "best_distance": None,
        }

    if n_results is None:
        n_results = DEFAULT_N_RESULTS
    n_results = min(max(1, n_results), min(count, 30))
    res = col.query(
        query_texts=[question],
        n_results=n_results,
        include=["metadatas", "documents", "distances"],
    )
    docs = res["documents"][0] if res.get("documents") else []
    metas = res["metadatas"][0] if res.get("metadatas") else []
    dists = res["distances"][0] if res.get("distances") else None

    best_distance: float | None = None
    if dists:
        best_distance = min(float(d) for d in dists)

    low_confidence = False
    if (
        RAG_DISTANCE_THRESHOLD is not None
        and best_distance is not None
        and best_distance > RAG_DISTANCE_THRESHOLD
    ):
        low_confidence = True

    context_parts = []
    sources = []
    for i, (doc, meta) in enumerate(zip(docs, metas), start=1):
        src = meta.get("source", "") if meta else ""
        context_parts.append(f"[{i}] {src}\n{doc}")
        if src and src not in sources:
            sources.append(src)

    context = "\n\n---\n\n".join(context_parts)
    caution = ""
    if low_confidence:
        caution = (
            f"NOTE: Vector retrieval match is weak (best L2 distance {best_distance:.4f}, "
            f"threshold {RAG_DISTANCE_THRESHOLD}). Answer only what the excerpts support; "
            "if they do not address the question, say there is insufficient evidence.\n\n"
        )

    prompt = (
        "You are a retrieval assistant. Use ONLY the numbered excerpts below.\n\n"
        f"{caution}"
        "Each [n] block is literal text from an indexed file—that text IS the document content. "
        'Questions like "what is in the documents?" mean: summarize what those excerpts actually say '
        "(topics, instructions, names, paths). Do not claim the excerpts omit content when they "
        "contain full sentences about the subject.\n"
        "Cite facts as [n] (filepath). Paraphrase closely; do not invent. "
        "Say you lack evidence only if every excerpt is empty or unrelated.\n\n"
        f"Context:\n{context}\n\nQuestion: {question}"
    )

    out = _client().chat(
        model=CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": 0.0},
    )
    answer = (out.message.content or "") if getattr(out, "message", None) else ""

    return {
        "answer": answer,
        "sources": sources,
        "retrieved": len(docs),
        "confidence": "low" if low_confidence else "ok",
        "best_distance": best_distance,
    }
