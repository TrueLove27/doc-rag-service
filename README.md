# Doc RAG Service

**Document Q&A service** with a TF-IDF retrieval pipeline. Upload text, index chunks, and query with scored source citations — no external LLM API required.

## Highlights

- Document upload (`.txt`, `.md`, `.csv`) and management UI
- Automatic chunking and TF-IDF indexing
- Query interface with answer + source excerpts
- Index rebuild and status dashboard
- Sample corpus included for quick evaluation

## Stack

| Layer | Tech |
|-------|------|
| Backend | Python, FastAPI, scikit-learn |
| Frontend | React, TypeScript, Vite |
| Retrieval | TF-IDF + cosine similarity |

## Getting started

**With Docker**

```bash
docker compose up --build
```

- App: http://localhost:3000  
- API docs: http://localhost:8000/docs  

**Local development**

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

cd frontend && npm install && npm run dev
```

## API overview

| Endpoint | Description |
|----------|-------------|
| `GET /api/v1/documents` | List documents |
| `POST /api/v1/documents/upload` | Upload a file |
| `POST /api/v1/query` | Ask a question |
| `GET /api/v1/index/status` | Index metrics |
| `POST /api/v1/index/build` | Rebuild index |

## How retrieval works

1. Documents are chunked with overlap  
2. Chunks are vectorized with TF-IDF  
3. Queries retrieve top-K chunks by cosine similarity  
4. Answers are composed from retrieved passages with citations  

## License

MIT
