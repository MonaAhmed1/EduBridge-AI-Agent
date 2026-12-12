"""Application configuration loaded from environment variables."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent


def _positive_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        parsed = int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer.") from exc
    if parsed <= 0:
        raise ValueError(f"{name} must be greater than zero.")
    return parsed


@dataclass(frozen=True)
class Settings:
    google_api_key: str
    gemini_model: str
    embedding_model: str
    chunk_size: int
    chunk_overlap: int
    retrieval_top_k: int
    relevance_threshold: float
    max_output_tokens: int
    history_messages: int
    vector_db_dir: Path
    uploads_dir: Path

    @classmethod
    def from_env(cls) -> "Settings":
        chunk_size = _positive_int("CHUNK_SIZE", 1000)
        chunk_overlap = _positive_int("CHUNK_OVERLAP", 150)
        if chunk_overlap >= chunk_size:
            raise ValueError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE.")

        threshold = float(os.getenv("RELEVANCE_THRESHOLD", "0.65"))
        if not 0 <= threshold <= 2:
            raise ValueError("RELEVANCE_THRESHOLD must be between 0 and 2.")

        return cls(
            google_api_key=os.getenv("GOOGLE_API_KEY", "").strip(),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip(),
            embedding_model=os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2").strip(),
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            retrieval_top_k=_positive_int("RETRIEVAL_TOP_K", 3),
            relevance_threshold=threshold,
            max_output_tokens=_positive_int("MAX_OUTPUT_TOKENS", 700),
            history_messages=_positive_int("HISTORY_MESSAGES", 6),
            vector_db_dir=Path(
                os.getenv("VECTOR_DB_DIR", str(PROJECT_ROOT / "data" / "vector_db"))
            ),
            uploads_dir=Path(
                os.getenv("UPLOADS_DIR", str(PROJECT_ROOT / "data" / "uploads"))
            ),
        )
