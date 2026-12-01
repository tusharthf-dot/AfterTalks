"""Embedding model wrapper with a disk cache.

Two things the prototype did not do, both of which matter here:

1. The embedding model is loaded lazily and only once. Importing this module is
   cheap; the (heavy) model is materialised the first time embeddings are
   actually requested.
2. Corpus embeddings are cached to disk, keyed on a fingerprint of the model
   name, the chunking parameters, and the corpus content. Recomputing the
   embeddings for every process start was the single slowest thing the original
   did; with the cache, only the first run pays that cost.

Embeddings are L2-normalised on the way out so that cosine similarity reduces to
a dot product downstream.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

from coach.config import RagConfig


class Embedder:
    """Lazily-loaded sentence-transformer with normalised output and a disk cache."""

    def __init__(self, config: RagConfig) -> None:
        self._config = config
        self._model = None  # loaded on first use

    def _load_model(self):
        if self._model is None:
            # Imported here, not at module top, so that importing this module
            # (e.g. in tests that stub the embedder) doesn't drag in torch.
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self._config.embedding_model)
        return self._model

    def embed_texts(self, texts: list[str]) -> np.ndarray:
        """Embed a list of texts into an (n, dim) array of unit vectors."""
        model = self._load_model()
        vectors = model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
        return _normalize(np.asarray(vectors, dtype=np.float32))

    def embed_query(self, text: str) -> np.ndarray:
        """Embed a single query string into a 1-D unit vector."""
        return self.embed_texts([text])[0]

    def embed_corpus_cached(self, texts: list[str], fingerprint: str) -> np.ndarray:
        """Embed corpus chunks, using an on-disk cache keyed by ``fingerprint``.

        The fingerprint should incorporate anything that would change the
        embeddings — model name, chunk params, corpus content — so a stale cache
        is never silently reused.
        """
        cache_dir = self._config.cache_dir
        cache_dir.mkdir(parents=True, exist_ok=True)
        key = _hash(f"{self._config.embedding_model}|{fingerprint}")
        cache_file = cache_dir / f"embeddings_{key}.npy"

        if cache_file.exists():
            return np.load(cache_file)

        vectors = self.embed_texts(texts)
        np.save(cache_file, vectors)
        return vectors


def _normalize(matrix: np.ndarray) -> np.ndarray:
    """L2-normalise rows, guarding against division by zero."""
    if matrix.ndim == 1:
        norm = np.linalg.norm(matrix)
        return matrix / norm if norm else matrix
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return matrix / norms


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
