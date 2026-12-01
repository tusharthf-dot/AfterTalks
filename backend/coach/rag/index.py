"""In-memory vector index over the corpus chunks.

The prototype scored the query against every chunk in a Python ``for`` loop and
re-derived both vector norms on every comparison. Here the chunk vectors are
stored pre-normalised as a single matrix, so a search is one vectorised
matrix-vector product and cosine similarity is just the dot product. At this
corpus size (a few thousand chunks) that is effectively instant; the same shape
of code also makes the "when would you swap in FAISS/HNSW?" answer concrete —
you'd do it when this dense matmul stops fitting in memory or in your latency
budget, not before.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from coach.rag.chunking import Chunk


@dataclass(frozen=True)
class RetrievedChunk:
    """A chunk returned from a search, together with its similarity score."""

    chunk: Chunk
    score: float


class VectorIndex:
    """Holds corpus chunks and their normalised embeddings for cosine search."""

    def __init__(self, chunks: list[Chunk], vectors: np.ndarray) -> None:
        if len(chunks) != len(vectors):
            raise ValueError(
                f"chunks ({len(chunks)}) and vectors ({len(vectors)}) length mismatch"
            )
        self._chunks = chunks
        self._vectors = vectors  # assumed L2-normalised (rows are unit vectors)

    def __len__(self) -> int:
        return len(self._chunks)

    def search(self, query_vector: np.ndarray, top_k: int) -> list[RetrievedChunk]:
        """Return the ``top_k`` most similar chunks to a (normalised) query vector."""
        if len(self._chunks) == 0:
            return []
        # Rows are unit vectors, so the matrix-vector product is the cosine
        # similarity of the query against every chunk at once.
        scores = self._vectors @ query_vector
        k = min(top_k, len(scores))
        # argpartition finds the top-k without fully sorting the whole array,
        # then we sort just those k by score descending.
        top_idx = np.argpartition(-scores, k - 1)[:k]
        top_idx = top_idx[np.argsort(-scores[top_idx])]
        return [RetrievedChunk(self._chunks[i], float(scores[i])) for i in top_idx]

    @property
    def chunks(self) -> list[Chunk]:
        return self._chunks
