"""Integration tests for ChromaVectorStore, run against a real Chroma server.

These are the only tests in the suite that need a live service; they're skipped
(not failed) if one isn't reachable, via the ``chroma_available`` fixture. Each
test uses its own throwaway collection name so runs don't interfere with each
other or with the corpus collection the app actually serves from.
"""

import uuid

import numpy as np
import pytest

from coach.config import RagConfig
from coach.rag.chunking import Chunk
from coach.rag.chroma_store import ChromaVectorStore


@pytest.fixture
def store(chroma_available):
    config = RagConfig(
        chroma_host=chroma_available["host"],
        chroma_port=chroma_available["port"],
        chroma_collection=f"test_{uuid.uuid4().hex[:8]}",
    )
    s = ChromaVectorStore(config)
    yield s
    try:
        s.reset()
    except Exception:
        pass  # already cleaned up or never created — fine


def test_empty_store_returns_no_results(store):
    assert store.count() == 0
    query = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    assert store.search(query, top_k=3) == []


def test_upsert_then_search_ranks_correctly(store):
    chunks = [
        Chunk("about confidence", "s.txt", 0),
        Chunk("about persuasion", "s.txt", 1),
        Chunk("about empathy", "s.txt", 2),
    ]
    vectors = np.eye(3, dtype=np.float32)  # orthonormal rows
    store.upsert(chunks, vectors)
    assert store.count() == 3

    query = np.array([0.0, 1.0, 0.0], dtype=np.float32)
    results = store.search(query, top_k=1)
    assert len(results) == 1
    assert results[0].chunk.text == "about persuasion"
    assert results[0].score == pytest.approx(1.0, abs=1e-4)


def test_upsert_is_idempotent_on_id(store):
    chunks = [Chunk("original text", "s.txt", 0)]
    vectors = np.array([[1.0, 0.0]], dtype=np.float32)
    store.upsert(chunks, vectors)
    assert store.count() == 1

    # Re-upsert the same (source, index) id with different text: should update,
    # not add a second row.
    updated_chunks = [Chunk("updated text", "s.txt", 0)]
    store.upsert(updated_chunks, vectors)
    assert store.count() == 1

    results = store.search(np.array([1.0, 0.0], dtype=np.float32), top_k=1)
    assert results[0].chunk.text == "updated text"


def test_search_top_k_larger_than_corpus_does_not_error(store):
    chunks = [Chunk("only one chunk", "s.txt", 0)]
    vectors = np.array([[1.0, 0.0]], dtype=np.float32)
    store.upsert(chunks, vectors)

    results = store.search(np.array([1.0, 0.0], dtype=np.float32), top_k=50)
    assert len(results) == 1
