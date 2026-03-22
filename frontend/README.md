# 3I-RAG frontend

Full project setup: see the [root README](../README.md).

**Dev:** start Flask (`python app.py` in `backend/`), then:

```bash
npm install
npm run dev
```

Open the URL Vite prints (usually `http://localhost:5173`). API calls use the Vite proxy `/api` → `http://127.0.0.1:5000`.

**Production build** (UI only; point API at your server):

```bash
npm run build
```

Serve `dist/` behind your web server. Set `VITE_API_URL` when building if the API is not same-origin, e.g.:

```bash
VITE_API_URL=http://127.0.0.1:5000 npm run build
```

Flask must allow CORS (already enabled in `backend/app.py`).
