from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "RAG Service"
    app_version: str = "2.0.0"
    debug: bool = False

    api_prefix: str = "/api/v1"
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://localhost:5175",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5175",
        "http://localhost:3001",
        "http://localhost:8000",
        "http://frontend:80",
    ]

    base_dir: Path = Path(__file__).resolve().parents[2]
    data_dir: Path = base_dir / "data"
    chroma_dir: Path = base_dir / "data" / "chroma"

    chunk_size: int = 500
    chunk_overlap: int = 50
    top_k: int = 5
    min_score: float = 0.01

    # Resource services
    corpus_service_url: str = "http://localhost:8004"
    playbook_service_url: str = "http://localhost:8005"

    # LLM / embeddings
    ollama_base_url: str = "http://localhost:11434"
    embed_model: str = "nomic-embed-text"
    llm_model: str = "llama3.2"
    groq_api_key: str | None = None
    groq_model: str = "llama-3.3-70b-versatile"
    embed_fallback_dims: int = 384

    collection_corpus: str = "corpus_chunks"
    collection_playbooks: str = "playbook_chunks"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.chroma_dir.mkdir(parents=True, exist_ok=True)
    return settings
