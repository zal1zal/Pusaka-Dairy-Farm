"""FAISS-backed vector store for RAG with lightweight NumPy fallback."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from app.services.ai.embedding_service import EmbeddingService

try:
    import faiss  # type: ignore[import-untyped]
except ImportError:  # pragma: no cover - fallback when faiss-cpu is unavailable
    faiss = None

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


def _normalize_matrix(matrix: np.ndarray) -> np.ndarray:
    """L2-normalize a 2D float32 matrix row-wise for inner-product cosine search."""
    arr = np.asarray(matrix, dtype=np.float32)
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    norms = np.where(norms > 1e-12, norms, 1.0)
    return np.ascontiguousarray(arr / norms, dtype=np.float32)


class VectorStore:
    """Stores knowledge base chunks and performs cosine similarity search via FAISS."""

    def __init__(
        self,
        index_path: Path | str | None = None,
        embedding_service: EmbeddingService | None = None,
    ) -> None:
        self.index_path = Path(index_path) if index_path else DEFAULT_INDEX_PATH
        self.embedding_service = embedding_service or EmbeddingService()
        self._chunks: list[KnowledgeChunk] = []
        self._faiss_index = None
        self._dim: int = 0

    @property
    def faiss_index_path(self) -> Path:
        return self.index_path.with_suffix(".faiss")

    @property
    def backend(self) -> str:
        return "faiss" if faiss is not None else "numpy"

    @property
    def is_loaded(self) -> bool:
        return bool(self._chunks)

    def count(self) -> int:
        return len(self._chunks)

    def _rebuild_faiss_index(self) -> None:
        if not self._chunks:
            self._faiss_index = None
            self._dim = 0
            return

        matrix = _normalize_matrix(
            np.asarray([chunk.embedding for chunk in self._chunks], dtype=np.float32)
        )
        self._dim = int(matrix.shape[1])

        if faiss is not None:
            index = faiss.IndexFlatIP(self._dim)
            index.add(matrix)
            self._faiss_index = index
        else:
            self._faiss_index = None

    def add_documents(self, documents: list[dict[str, str]]) -> int:
        """Embed and store raw documents with keys chunk_id, source_title, content."""
        if not documents:
            self._chunks = []
            self._faiss_index = None
            self._dim = 0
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
        self._rebuild_faiss_index()
        return len(self._chunks)

    def save(self, path: Path | str | None = None) -> Path:
        """Persist chunks metadata (JSON) and FAISS binary index (.faiss)."""
        target = Path(path) if path else self.index_path
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = [asdict(chunk) for chunk in self._chunks]
        target.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        if faiss is not None and self._faiss_index is not None:
            faiss.write_index(self._faiss_index, str(target.with_suffix(".faiss")))
        return target

    def load(self, path: Path | str | None = None) -> bool:
        """Load persisted chunks and FAISS index from disk if available."""
        target = Path(path) if path else self.index_path
        if not target.exists():
            return False
        raw = json.loads(target.read_text(encoding="utf-8"))
        self._chunks = [KnowledgeChunk(**item) for item in raw]

        faiss_file = target.with_suffix(".faiss")
        if faiss is not None and faiss_file.exists() and self._chunks:
            self._faiss_index = faiss.read_index(str(faiss_file))
            self._dim = int(self._faiss_index.d)
        else:
            self._rebuild_faiss_index()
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

        # Re-embed all chunks if embedding dimensionality changed (e.g. offline vs API).
        if self._dim != int(query_vec.shape[0]):
            refreshed_texts = [
                f"{chunk.source_title}\n{chunk.content}" for chunk in self._chunks
            ]
            refreshed_vectors = self.embedding_service.embed_batch(refreshed_texts)
            self._chunks = [
                KnowledgeChunk(
                    chunk_id=chunk.chunk_id,
                    source_title=chunk.source_title,
                    content=chunk.content,
                    embedding=vec,
                )
                for chunk, vec in zip(self._chunks, refreshed_vectors, strict=True)
            ]
            self._rebuild_faiss_index()

        k = min(top_k, len(self._chunks))
        normalized_query = _normalize_matrix(query_vec)

        if faiss is not None and self._faiss_index is not None:
            scores, indices = self._faiss_index.search(normalized_query, k)
            results: list[SearchResult] = []
            for raw_score, idx in zip(scores[0], indices[0], strict=True):
                if idx < 0 or idx >= len(self._chunks):
                    continue
                chunk = self._chunks[int(idx)]
                clamped = max(0.0, min(1.0, float(raw_score)))
                results.append(
                    SearchResult(
                        chunk_id=chunk.chunk_id,
                        source_title=chunk.source_title,
                        content=chunk.content,
                        relevance_score=round(clamped, 4),
                    )
                )
            return results

        # Lightweight NumPy fallback if faiss-cpu is not installed
        scored: list[SearchResult] = []
        q_flat = normalized_query[0]
        for chunk in self._chunks:
            chunk_vec = _normalize_matrix(np.asarray(chunk.embedding, dtype=np.float32))[0]
            raw_sim = float(np.dot(q_flat, chunk_vec))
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
        return scored[:k]
