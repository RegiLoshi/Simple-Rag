import json
from urllib.error import URLError
from urllib.request import urlopen

from flask import Flask, Response, jsonify, make_response, request

from rag.chain import rag_query
from rag.config import DEFAULT_N_RESULTS, OLLAMA_BASE_URL
from rag.ingest import ingest
from rag.store import collection

app = Flask(__name__)


@app.before_request
def _cors_preflight():
    if request.method == "OPTIONS":
        r = make_response("", 204)
        r.headers["Access-Control-Allow-Origin"] = "*"
        r.headers["Access-Control-Allow-Headers"] = "Content-Type"
        r.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        return r


@app.after_request
def _cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


def _json_response(data: dict, status: int = 200) -> Response:
    """Single JSON body (no streaming); avoids ambiguous display with some terminals."""
    return Response(
        json.dumps(data, ensure_ascii=False),
        status=status,
        mimetype="application/json; charset=utf-8",
    )


@app.get("/")
def hello():
    return jsonify(
        {
            "service": "3I-RAG",
            "endpoints": {
                "GET /health": "Ollama + Chroma status",
                "POST /ingest": "Index files under DATA_DIR (JSON: reset optional bool)",
                "POST /query": "Ask a question (JSON: question, n_results optional)",
            },
        }
    )


@app.get("/health")
def health():
    ollama_ok = False
    try:
        urlopen(f"{OLLAMA_BASE_URL.rstrip('/')}/api/tags", timeout=3)
        ollama_ok = True
    except (URLError, OSError, TimeoutError):
        pass
    chroma_ok = False
    indexed = None
    try:
        indexed = collection().count()
        chroma_ok = True
    except Exception:
        pass
    return _json_response(
        {
            "ollama_reachable": ollama_ok,
            "chroma_ok": chroma_ok,
            "indexed_chunks": indexed,
        }
    )


@app.post("/ingest")
def route_ingest():
    body = request.get_json(silent=True) or {}
    reset = bool(body.get("reset", False))
    try:
        result = ingest(reset=reset)
        return _json_response(result), 200
    except Exception as e:
        return _json_response({"error": str(e)}, 500)


@app.post("/query")
def route_query():
    body = request.get_json(silent=True) or {}
    question = (body.get("question") or "").strip()
    if not question:
        return _json_response({"error": "Missing 'question' in JSON body."}, 400)
    n_results = int(body.get("n_results", DEFAULT_N_RESULTS))
    try:
        result = rag_query(question=question, n_results=n_results)
        return _json_response(result), 200
    except Exception as e:
        return _json_response({"error": str(e)}, 500)


if __name__ == "__main__":
    app.run(debug=True)
