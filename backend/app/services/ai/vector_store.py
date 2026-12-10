"""Lightweight JSON + NumPy cosine-similarity vector store for RAG."""

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from app.services.ai.embedding_service import EmbeddingService

DEFAULT_INDEX_PATH = (
    Path(__file__).resolve().parents[2] / "models_store" / "knowledge_index.json"
)


@dataclass(frozen=True)
class KnowledgeChunk:
    chunk_id: str
    source_title: str
    content: str
    embedding: list[float]


@dataclass(frozen=True)
class SearchResult:
    chunk_id: str
    source_title: str
    content: str
    relevance_score: float


class VectorStore:
    """Stores knowledge base chunks and performs cosine similarity search."""

    def __init__(
        self,
        index_path: Path | str | None = None,
        embedding_service: EmbeddingService | None = None,
    ) -> None:
        self.index_path = Path(index_path) if index_path else DEFAULT_INDEX_PATH
        self.embedding_service = embedding_service or EmbeddingService()
        self._chunks: list[KnowledgeChunk] = []

    @property
    def is_loaded(self) -> bool:
        return bool(self._chunks)

    def count(self) -> int:
        return len(self._chunks)

    def add_documents(self, documents: list[dict[str, str]]) -> int:
        """Embed and store raw documents with keys chunk_id, source_title, content."""
        if not documents:
            self._chunks = []
            return 0

        texts = [f"{doc['source_title']}\n{doc['content']}" for doc in documents]
        vectors = self.embedding_service.embed_batch(texts)

        self._chunks = [
            KnowledgeChunk(
                chunk_id=doc["chunk_id"],
                source_title=doc["source_title"],
                content=doc["content"],
                embedding=vector,
            )
            for doc, vector in zip(documents, vectors, strict=True)
        ]
        return len(self._chunks)

    def save(self, path: Path | str | None = None) -> Path:
        """Persist chunks and embeddings as JSON."""
        target = Path(path) if path else self.index_path
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = [asdict(chunk) for chunk in self._chunks]
        target.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return target

    def load(self, path: Path | str | None = None) -> bool:
        """Load persisted chunks from disk if available."""
        target = Path(path) if path else self.index_path
        if not target.exists():
            return False
        raw = json.loads(target.read_text(encoding="utf-8"))
        self._chunks = [KnowledgeChunk(**item) for item in raw]
        return True

    def search(self, query: str, top_k: int = 3) -> list[SearchResult]:
        """Return top-k chunks ordered by cosine similarity in [0.0, 1.0]."""
        if not self._chunks or not (query or "").strip() or top_k <= 0:
            return []

        query_vec = np.asarray(
            self.embedding_service.embed_text(query), dtype=np.float32
        )
        query_norm = float(np.linalg.norm(query_vec))
        if query_norm <= 1e-12:
            return []

        scored: list[SearchResult] = []
        for chunk in self._chunks:
            chunk_vec = np.asarray(chunk.embedding, dtype=np.float32)
            if chunk_vec.shape != query_vec.shape:
                # Re-embed on dimension mismatch (e.g. index built offline vs API key added).
                chunk_vec = np.asarray(
                    self.embedding_service.embed_text(
                        f"{chunk.source_title}\n{chunk.content}"
                    ),
                    dtype=np.float32,
                )
            denom = query_norm * float(np.linalg.norm(chunk_vec))
            raw_sim = float(np.dot(query_vec, chunk_vec) / denom) if denom > 1e-12 else 0.0
            clamped = max(0.0, min(1.0, raw_sim))
            scored.append(
                SearchResult(
                    chunk_id=chunk.chunk_id,
                    source_title=chunk.source_title,
                    content=chunk.content,
                    relevance_score=round(clamped, 4),
                )
            )

        scored.sort(key=lambda item: item.relevance_score, reverse=True)
        return scored[:top_k]

