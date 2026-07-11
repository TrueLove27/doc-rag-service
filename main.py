"""Document RAG Service — portfolio Q&A API."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from rag.engine import TfidfRetriever

SAMPLE_DIR = Path(__file__).parent / "sample_docs"
retriever = TfidfRetriever()

app = FastAPI(title="Document RAG Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _bootstrap():
    docs = []
    for i, path in enumerate(sorted(SAMPLE_DIR.glob("*.txt"))):
        docs.append((f"sample-{i}", path.stem.replace("_", " ").title(), path.read_text(encoding="utf-8")))
    retriever.index_documents(docs)


_bootstrap()


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)
    top_k: int = Field(3, ge=1, le=10)


class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: list[dict]


@app.get("/api/health")
def health():
    return {"status": "ok", "indexed_chunks": retriever.chunk_count}


@app.get("/api/stats")
def stats():
    return {"indexed_chunks": retriever.chunk_count, "sample_docs": len(list(SAMPLE_DIR.glob("*.txt")))}


@app.post("/api/query", response_model=QueryResponse)
def query(req: QueryRequest):
    results = retriever.search(req.question, top_k=req.top_k)
    answer = retriever.generate_answer(req.question, results)
    sources = [
        {"doc_id": r.chunk.doc_id, "title": r.chunk.title, "score": r.score, "excerpt": r.chunk.text[:200]}
        for r in results
    ]
    return QueryResponse(question=req.question, answer=answer, sources=sources)


@app.post("/api/documents")
async def upload_document(file: UploadFile = File(...)):
    if not file.filename or not file.filename.endswith((".txt", ".md")):
        raise HTTPException(400, "Only .txt and .md files supported")
    content = (await file.read()).decode("utf-8", errors="replace")
    if len(content.strip()) < 20:
        raise HTTPException(400, "Document too short")
    doc_id = file.filename.rsplit(".", 1)[0]
    chunks = retriever.add_document(doc_id, doc_id.replace("_", " ").title(), content)
    return {"doc_id": doc_id, "chunks_added": chunks, "total_chunks": retriever.chunk_count}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8002)
