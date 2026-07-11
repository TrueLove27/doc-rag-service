from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Doc RAG Service"
    app_version: str = "1.0.0"
    debug: bool = False

    api_prefix: str = "/api/v1"
    cors_origins: list[str] = ["http://localhost:5175", "http://127.0.0.1:5175", "http://localhost:3001", "http://frontend:80"]

    base_dir: Path = Path(__file__).resolve().parents[2]
    data_dir: Path = base_dir / "data"
    documents_dir: Path = data_dir / "documents"
    metadata_file: Path = data_dir / "metadata.json"
    index_file: Path = data_dir / "index.json"
    sample_docs_dir: Path = base_dir / "sample_docs"

    chunk_size: int = 500
    chunk_overlap: int = 50
    top_k: int = 5
    min_score: float = 0.01

    allowed_extensions: set[str] = {".txt", ".md", ".csv"}


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.documents_dir.mkdir(parents=True, exist_ok=True)
    return settings
