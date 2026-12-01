"""The retriever ties embedding and vector search together behind one small interface.

This is deliberately split into two concerns that used to be one function:

- **Ingestion** (``ingest_corpus``) is the offline, one-time job: read the corpus,
  chunk it, embed it, and push it into the vector store. It's slow (it calls the
  embedding model once per chunk) and is meant to be run deliberately — via
  ``scripts/ingest.py`` or automatically on first API startup if the store is
  still empty — not on every process start.
- **Serving** (``build_retriever``) is what the CLI and API actually use on every
  request: it connects to the already-populated vector store and embeds only the
  query. That's fast, so there's no start-up penalty for the thing people are
  waiting on.

Both the in-memory :class:`~coach.rag.index.VectorIndex` (used directly in fast
unit tests) and the production :class:`~coach.rag.chroma_store.ChromaVectorStore`
satisfy the same ``search(query_vector, top_k)`` interface, so ``Retriever``
doesn't need to know or care which one it's holding.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np

from coach.config import DEFAULT_CONFIG, RagConfig
from coach.rag.chunking import Chunk, chunk_text
from coach.rag.embeddings import Embedder
from coach.rag.index import RetrievedChunk


class VectorStore(Protocol):
    """The minimal interface Retriever needs: rank chunks against a query vector."""

    def search(self, query_vector: np.ndarray, top_k: int) -> list[RetrievedChunk]: ...


@dataclass
class Retriever:
    """Retrieves relevant corpus chunks for a query. Build one via ``build_retriever``."""

    store: VectorStore
    embedder: Embedder
    config: RagConfig

    def retrieve(self, query: str, top_k: int | None = None) -> list[RetrievedChunk]:
        k = top_k if top_k is not None else self.config.top_k
        query_vector = self.embedder.embed_query(query)
        return self.store.search(query_vector, k)

    def retrieve_texts(self, query: str, top_k: int | None = None) -> list[str]:
        """Convenience wrapper returning just the chunk texts, for prompt building."""
        return [r.chunk.text for r in self.retrieve(query, top_k)]


def load_corpus_chunks(config: RagConfig) -> list[Chunk]:
    """Read every .txt file in the books directory and chunk it."""
    chunks: list[Chunk] = []
    if not config.books_dir.exists():
        raise FileNotFoundError(f"Books directory not found: {config.books_dir}")

    # Sort for deterministic ordering, which keeps ids and the embedding cache stable.
    for path in sorted(config.books_dir.glob("*.txt")):
        text = path.read_text(encoding="utf-8")
        chunks.extend(chunk_text(text, source=path.name, config=config, start_index=len(chunks)))

    if not chunks:
        raise ValueError(f"No .txt corpus files found in {config.books_dir}")
    return chunks


def ingest_corpus(config: RagConfig = DEFAULT_CONFIG.rag) -> int:
    """Chunk, embed, and upsert the entire corpus into the vector store. Returns chunk count.

    This is the offline/batch half of the pipeline. It's safe to re-run: chunk
    ids are stable (source filename + position), so re-ingesting the same corpus
    upserts in place rather than duplicating rows. Embeddings are cached to disk
    (keyed on model + chunk params + content), so re-running after a restart
    doesn't recompute them unless the corpus or chunking actually changed.
    """
    from coach.rag.chroma_store import ChromaVectorStore  # local import: only needed for ingestion

    chunks = load_corpus_chunks(config)
    embedder = Embedder(config)
    fingerprint = _fingerprint(chunks, config)
    vectors = embedder.embed_corpus_cached([c.text for c in chunks], fingerprint)

    store = ChromaVectorStore(config)
    store.upsert(chunks, vectors)
    return len(chunks)


def build_retriever(config: RagConfig = DEFAULT_CONFIG.rag) -> Retriever:
    """Build a retriever connected to the (already-ingested) production vector store.

    This does not embed the corpus — it assumes ``ingest_corpus`` has already
    run and simply connects. That keeps every CLI/API startup fast regardless of
    corpus size.
    """
    from coach.rag.chroma_store import ChromaVectorStore

    store = ChromaVectorStore(config)
    embedder = Embedder(config)
    return Retriever(store=store, embedder=embedder, config=config)


def _fingerprint(chunks: list[Chunk], config: RagConfig) -> str:
    import hashlib

    hasher = hashlib.sha256()
    hasher.update(f"{config.max_chunk_chars}|{config.min_chunk_chars}|{config.overlap_sentences}".encode())
    for chunk in chunks:
        hasher.update(chunk.text.encode("utf-8"))
    return hasher.hexdigest()[:16]
