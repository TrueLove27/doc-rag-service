from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.routes import documents, health, index, query
from app.core.config import get_settings
from app.services.ingestion_service import IngestionService


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    ingestion = IngestionService()

    docs = ingestion.list_documents()
    if not docs and settings.sample_docs_dir.exists():
        ingestion.import_samples(auto_index=True)

    yield


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description="TF-IDF based Retrieval-Augmented Generation service for text documents.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    prefix = settings.api_prefix
    app.include_router(health.router, prefix=prefix)
    app.include_router(documents.router, prefix=prefix)
    app.include_router(query.router, prefix=prefix)
    app.include_router(index.router, prefix=prefix)

    @app.get("/")
    def root() -> dict:
        return {
            "service": settings.app_name,
            "version": __version__,
            "docs": "/docs",
            "health": f"{prefix}/health",
        }

    return app


app = create_app()
