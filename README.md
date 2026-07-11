# Document RAG Service

A lightweight **Retrieval-Augmented Generation (RAG)** API that answers questions over a document corpus using TF-IDF retrieval. Original portfolio project — no external LLM or embedding API keys required.

## Features

- **Pre-loaded sample docs** on RAG, FastAPI, and vector search
- **Upload `.txt` / `.md`** files to expand the knowledge base
- **Query endpoint** returns retrieved chunks + synthesized answer
- **Fully local** — scikit-learn TF-IDF, no cloud dependencies

## Tech Stack

- Python 3.11+, FastAPI, scikit-learn
- TF-IDF + cosine similarity retriever
- Pydantic request/response models

## Quick Start

```bash
pip install -r requirements.txt
uvicorn main:app --reload --port 8002
```

API docs: http://localhost:8002/docs

## Example

```bash
curl -X POST http://localhost:8002/api/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What is RAG and why use it?"}'
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health + chunk count |
| GET | `/api/stats` | Index statistics |
| POST | `/api/query` | Ask a question |
| POST | `/api/documents` | Upload a text document |

## Skills Demonstrated

- RAG pipeline design (chunk → index → retrieve → generate)
- Document ingestion & chunking strategies
- Semantic/keyword search with TF-IDF
- Production-style FastAPI service architecture

## License

MIT — portfolio use.
