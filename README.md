# RAG Service

Voice Analytics Platform knowledge layer. Ingests **call-corpus-service** and **agent-playbook-service**, indexes into Chroma with Ollama embeddings, and serves cited Q&A to conversation-insights.

## Stack

- **Vector DB:** Chroma (persistent at `data/chroma/`)
- **Embeddings:** Ollama `nomic-embed-text` (hash fallback if Ollama down)
- **Generation:** Ollama `llama3.2` → Groq API fallback

## Quick start

```powershell
# Requires corpus (:8004) and playbooks (:8005) running first
cd portfolio-projects/doc-rag-service
py -m pip install -r requirements.txt
py -m uvicorn app.main:app --reload --port 8002
```

API docs: http://localhost:8002/docs

## First-time sync

```powershell
curl -X POST http://localhost:8002/api/v1/sync/all
```

## Key endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/sync/all` | Index corpus + playbooks |
| POST | `/api/v1/query/playbook` | Ask playbooks with citations |
| POST | `/api/v1/query/corpus` | Ask over call patterns |
| POST | `/api/v1/search/transcripts` | Semantic search only |
| POST | `/api/v1/context/for-analysis` | Context bundle for analyze |
| GET | `/api/v1/status` | Chroma size, Ollama/Groq health |

## Environment

Copy `.env.example` to `.env`. See `portfolio-projects/PLATFORM.md` for full platform orchestration.
