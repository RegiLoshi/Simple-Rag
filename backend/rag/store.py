import chromadb
import httpx
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction

from rag.config import CHROMA_DIR, COLLECTION_NAME, EMBED_MODEL, OLLAMA_BASE_URL

# Chroma's built-in OllamaEmbeddingFunction uses httpx.Client() with a short default
# timeout. First-time Ollama loads (embed model) often exceed that and return "timed out".
_EMBED_HTTP_TIMEOUT_S = 300.0


class OllamaEmbeddingFunctionWithTimeout(OllamaEmbeddingFunction):
    def __init__(self, url: str, model_name: str) -> None:
        self._api_url = url
        self._model_name = model_name
        self._session = httpx.Client(
            timeout=httpx.Timeout(_EMBED_HTTP_TIMEOUT_S, connect=60.0)
        )


def _embeddings_url() -> str:
    return f"{OLLAMA_BASE_URL.rstrip('/')}/api/embeddings"


def embedding_function() -> OllamaEmbeddingFunctionWithTimeout:
    return OllamaEmbeddingFunctionWithTimeout(
        url=_embeddings_url(),
        model_name=EMBED_MODEL,
    )


def chroma_client() -> chromadb.PersistentClient:
    return chromadb.PersistentClient(path=CHROMA_DIR)


def collection():
    return chroma_client().get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_function(),
    )


def reset_collection() -> None:
    client = chroma_client()
    names = {c.name for c in client.list_collections()}
    if COLLECTION_NAME in names:
        client.delete_collection(COLLECTION_NAME)
