"""ChromaDB-backed vector store.

This is the production retrieval backend, replacing the in-memory
:class:`~coach.rag.index.VectorIndex` used in early development and still used
directly in unit tests. Both expose the same shape — ``search(query_vector,
top_k) -> list[RetrievedChunk]`` — which is what lets :class:`~coach.rag.retriever.Retriever`
depend on either one without caring which: the ranking logic gets tested fast
against synthetic vectors and an in-memory index, while production runs against
a real Chroma deployment reachable over HTTP, without either side of that split
knowing about the other.

Embeddings are still computed by our own :class:`~coach.rag.embeddings.Embedder`
(sentence-transformers), not by Chroma's built-in embedding function — Chroma is
used purely as the vector index/store here, which keeps the embedding model an
explicit, swappable choice rather than something implicit in the database.

The collection is configured for cosine similarity. Chroma returns a
*distance*, not a similarity; for cosine space that distance is ``1 -
cosine_similarity``, so we convert it back on the way out to keep the score
semantics identical to the in-memory index (higher = more similar).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from coach.config import RagConfig
from coach.rag.chunking import Chunk
from coach.rag.index import RetrievedChunk


class ChromaVectorStore:
    """A Chroma collection accessed over HTTP, exposing the same search interface as VectorIndex."""

    def __init__(self, config: RagConfig) -> None:
        self._config = config
        self._client = None
        self._collection = None

    def _get_collection(self):
        if self._collection is None:
            # Imported lazily so importing this module doesn't require the
            # chromadb package to be installed unless it's actually used.
            import chromadb

            self._client = chromadb.HttpClient(host=self._config.chroma_host, port=self._config.chroma_port)
            self._collection = self._client.get_or_create_collection(
                name=self._config.chroma_collection,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    def count(self) -> int:
        """Number of chunks currently stored (0 means the corpus hasn't been ingested yet)."""
        return self._get_collection().count()

    def upsert(self, chunks: list[Chunk], vectors: np.ndarray) -> None:
        """Insert or update chunks and their embeddings. Batches to stay under Chroma limits."""
        if len(chunks) != len(vectors):
            raise ValueError(f"chunks ({len(chunks)}) and vectors ({len(vectors)}) length mismatch")

        collection = self._get_collection()
        batch_size = 512
        for start in range(0, len(chunks), batch_size):
            batch = chunks[start : start + batch_size]
            batch_vectors = vectors[start : start + batch_size]
            collection.upsert(
                ids=[_chunk_id(c) for c in batch],
                documents=[c.text for c in batch],
                embeddings=batch_vectors.tolist(),
                metadatas=[{"source": c.source, "index": c.index} for c in batch],
            )

    def search(self, query_vector: np.ndarray, top_k: int) -> list[RetrievedChunk]:
        """Return the ``top_k`` most similar chunks to a (normalised) query vector."""
        collection = self._get_collection()
        if collection.count() == 0:
            return []

        result = collection.query(
            query_embeddings=[query_vector.tolist()],
            n_results=min(top_k, collection.count()),
        )

        documents = result["documents"][0]
        metadatas = result["metadatas"][0]
        distances = result["distances"][0]

        retrieved = []
        for doc, meta, dist in zip(documents, metadatas, distances):
            chunk = Chunk(text=doc, source=meta["source"], index=meta["index"])
            similarity = 1.0 - dist  # cosine space: distance = 1 - cosine_similarity
            retrieved.append(RetrievedChunk(chunk=chunk, score=similarity))
        return retrieved

    def reset(self) -> None:
        """Delete the collection entirely. Used by tests and re-ingestion tooling."""
        if self._client is None:
            self._get_collection()
        self._client.delete_collection(name=self._config.chroma_collection)
        self._collection = None


def _chunk_id(chunk: Chunk) -> str:
    """A stable, human-legible id: source filename plus position within it."""
    return f"{chunk.source}::{chunk.index}"
