# Doc RAG Service

A full-stack **Retrieval-Augmented Generation (RAG)** portfolio application built with **FastAPI** and **React**. Documents are chunked, indexed with **TF-IDF**, and queried via cosine similarity — no external API keys or LLM services required.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)
![React](https://img.shields.io/badge/React-18-61dafb)
![TF--IDF](https://img.shields.io/badge/Retrieval-TF--IDF-orange)

---

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [RAG Pipeline](#rag-pipeline)
- [Project Structure](#project-structure)
- [Quick Start](#quick-start)
- [API Reference](#api-reference)
- [Configuration](#configuration)
- [Development](#development)
- [Docker Deployment](#docker-deployment)
- [Design Decisions](#design-decisions)

---

## Features

- **Document ingestion** — upload `.txt`, `.md`, or `.csv` files or create documents via JSON API
- **Automatic chunking** — fixed-size overlapping text segments
- **TF-IDF indexing** — scikit-learn vectorizer with cosine similarity retrieval
- **Query interface** — ask questions, view synthesized answers and source chunks with scores
- **Dashboard** — document counts, index status, query statistics, tag distribution
- **Index management** — rebuild or clear the search index on demand
- **Sample corpus** — three bundled documents auto-imported on first startup
- **Layered backend** — clean separation of API, services, repositories, and RAG engine
- **Docker-ready** — multi-container deployment with persistent data volume

---

## Architecture

The application follows a **multi-layer architecture** with unidirectional data flow:

```
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND (React)                         │
│  Dashboard │ Documents │ Query │ Index Status                   │
│                     src/api/client.ts                           │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP /api/v1
┌────────────────────────────▼────────────────────────────────────┐
│                      API LAYER (FastAPI)                        │
│  health.py │ documents.py │ query.py │ index.py                 │
└────────────────────────────┬────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────┐
│                      SERVICE LAYER                              │
│  IngestionService │ ChunkingService │ IndexingService           │
│  RetrievalService │ QueryService                                │
└──────────────┬─────────────────────────────┬────────────────────┘
               │                             │
┌──────────────▼──────────────┐  ┌───────────▼────────────────────┐
│    REPOSITORY LAYER         │  │       RAG ENGINE               │
│  DocumentRepository         │  │  TfidfRetriever (engine.py)    │
│  JSON metadata + file I/O   │  │  TF-IDF matrix + cosine search │
└──────────────┬──────────────┘  └────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────────────────────┐
│                      DATA LAYER                                 │
│  data/metadata.json │ data/index.json │ data/documents/*        │
└─────────────────────────────────────────────────────────────────┘
```

### Layer Responsibilities

| Layer | Module | Responsibility |
|-------|--------|----------------|
| **API** | `app/api/routes/` | HTTP routing, request validation, response serialization |
| **Service** | `app/services/` | Business logic orchestration, pipeline coordination |
| **Repository** | `app/repositories/` | Persistence — JSON metadata and raw file storage |
| **RAG Engine** | `app/rag/engine.py` | TF-IDF vectorization, index build, similarity search |
| **Models** | `app/models/schemas.py` | Pydantic request/response contracts |
| **Core** | `app/core/config.py` | Environment settings and path configuration |

---

## RAG Pipeline

```
  ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
  │  Upload  │───▶│  Store   │───▶│  Chunk   │───▶│  Index   │───▶│  Query   │
  │ Document │    │  to Disk │    │  Text    │    │ (TF-IDF) │    │  Engine  │
  └──────────┘    └──────────┘    └──────────┘    └──────────┘    └────┬─────┘
                                                                        │
                     ┌──────────────────────────────────────────────────┘
                     ▼
              ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
              │  Tokenize   │───▶│  Retrieve   │───▶│  Synthesize │
              │   Query     │    │  Top-K      │    │   Answer    │
              └─────────────┘    │  Chunks     │    └─────────────┘
                                 └─────────────┘
```

### Pipeline Stages

1. **Ingestion** — `IngestionService` validates file type, stores raw content in `data/documents/`, and writes metadata to `data/metadata.json`.

2. **Chunking** — `ChunkingService` splits documents into 500-character segments with 50-character overlap to preserve context at boundaries.

3. **Indexing** — `IndexingService` collects all chunks and passes them to `TfidfRetriever.build()`, which:
   - Tokenizes and normalizes text (lowercase, alphanumeric)
   - Fits a `TfidfVectorizer` (English stop words, 1–2 gram features, max 10k vocabulary)
   - Builds a sparse TF-IDF matrix
   - Persists chunk metadata to `data/index.json`

4. **Retrieval** — On query, the question is vectorized with the same vectorizer. Cosine similarity ranks all chunks; top-K results above the minimum score threshold are returned.

5. **Answer Synthesis** — `QueryService` extracts the most relevant sentences from retrieved chunks (keyword overlap scoring) and composes a grounded answer with source citations. No external LLM is used.

---

## Project Structure

```
doc-rag-service/
├── app/
│   ├── main.py                          # FastAPI app factory & lifespan
│   ├── core/config.py                   # Settings & paths
│   ├── models/schemas.py                # Pydantic models
│   ├── repositories/document_repository.py
│   ├── services/
│   │   ├── chunking_service.py
│   │   ├── indexing_service.py
│   │   ├── retrieval_service.py
│   │   ├── query_service.py
│   │   └── ingestion_service.py
│   ├── rag/engine.py                    # TfidfRetriever class
│   └── api/routes/
│       ├── health.py
│       ├── documents.py
│       ├── query.py
│       └── index.py
├── frontend/
│   ├── src/
│   │   ├── api/client.ts
│   │   ├── components/Layout.tsx
│   │   └── pages/
│   │       ├── Dashboard.tsx
│   │       ├── Documents.tsx
│   │       ├── Query.tsx
│   │       └── IndexStatus.tsx
│   ├── Dockerfile
│   └── nginx.conf
├── sample_docs/                         # Bundled knowledge base
│   ├── rag_intro.txt
│   ├── fastapi_guide.txt
│   └── vector_search.txt
├── data/                                # Runtime data (gitignored)
│   ├── metadata.json
│   ├── index.json
│   └── documents/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## Quick Start

### Option 1: Docker Compose (Recommended)

```bash
docker compose up --build
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| Swagger Docs | http://localhost:8000/docs |

On first startup, sample documents are auto-imported and indexed.

### Option 2: Local Development

**Backend:**

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 — the Vite dev server proxies `/api` to the backend.

---

## API Reference

Base URL: `/api/v1`

### Health

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Service health and version |

### Documents

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/documents` | List all documents |
| `POST` | `/documents` | Create document from JSON body |
| `POST` | `/documents/upload` | Upload file (multipart form) |
| `POST` | `/documents/import-samples` | Import bundled sample docs |
| `DELETE` | `/documents/{id}` | Delete document and rebuild index |

**Create document body:**

```json
{
  "filename": "notes.txt",
  "content": "Your document text here...",
  "tags": ["tutorial", "notes"]
}
```

### Query

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/query` | Ask a question against the index |

**Request:**

```json
{
  "question": "What is TF-IDF retrieval?",
  "top_k": 5
}
```

**Response:**

```json
{
  "question": "What is TF-IDF retrieval?",
  "answer": "Based on 3 retrieved chunk(s) from vector_search.txt: ...",
  "sources": [
    {
      "chunk_id": "uuid",
      "document_id": "uuid",
      "document_name": "vector_search.txt",
      "text": "TF-IDF produces sparse vectors...",
      "score": 0.4521,
      "chunk_index": 2
    }
  ],
  "retrieval_time_ms": 12.5,
  "total_time_ms": 15.3
}
```

### Index & Stats

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/index/status` | Index build status and metrics |
| `POST` | `/index/build` | Rebuild TF-IDF index from all documents |
| `DELETE` | `/index` | Clear the search index |
| `GET` | `/stats` | Dashboard statistics |

---

## Configuration

Settings are defined in `app/core/config.py` and can be overridden via environment variables or a `.env` file:

| Variable | Default | Description |
|----------|---------|-------------|
| `CHUNK_SIZE` | `500` | Characters per chunk |
| `CHUNK_OVERLAP` | `50` | Overlap between consecutive chunks |
| `TOP_K` | `5` | Default number of retrieved chunks |
| `MIN_SCORE` | `0.01` | Minimum cosine similarity threshold |
| `DEBUG` | `false` | Enable debug mode |

---

## Development

### Run Backend Tests Manually

```bash
# Health check
curl http://localhost:8000/api/v1/health

# Import samples
curl -X POST http://localhost:8000/api/v1/documents/import-samples

# Query
curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d "{\"question\": \"What is RAG?\"}"

# Index status
curl http://localhost:8000/api/v1/index/status
```

### Adding New Document Types

1. Add the extension to `allowed_extensions` in `config.py`
2. Update the frontend file input `accept` attribute
3. Rebuild Docker images if deployed

---

## Docker Deployment

```bash
# Build and start
docker compose up --build -d

# View logs
docker compose logs -f

# Stop
docker compose down

# Stop and remove data volume
docker compose down -v
```

The `rag-data` volume persists documents and index between restarts.

---

## Design Decisions

| Decision | Rationale |
|----------|-----------|
| **TF-IDF over embeddings** | Zero external dependencies, fast, interpretable — ideal for portfolio demos |
| **JSON file storage** | Simple persistence without a database; easy to inspect and debug |
| **Auto-index on mutation** | Documents are searchable immediately after upload/delete |
| **Layered architecture** | Demonstrates separation of concerns for backend portfolio reviews |
| **Extractive answer synthesis** | Grounds responses in retrieved text without requiring an LLM API |
| **Sample doc auto-import** | Zero-config first-run experience for evaluators |

---

## License

MIT — free to use for portfolio and learning purposes.
