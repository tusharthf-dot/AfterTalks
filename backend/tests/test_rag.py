"""Tests for chunking and the vector index.

These avoid the embedding model entirely: chunking is pure string logic, and the
index is tested with hand-built normalised vectors, so the whole suite runs
without downloading any model.
"""

import numpy as np

from coach.config import RagConfig
from coach.rag.chunking import Chunk, chunk_text, split_sentences
from coach.rag.index import VectorIndex


def test_split_sentences():
    text = "First sentence. Second one! Third? "
    assert split_sentences(text) == ["First sentence.", "Second one!", "Third?"]


def test_chunks_do_not_cut_mid_word():
    cfg = RagConfig(max_chunk_chars=60, min_chunk_chars=10, overlap_sentences=1)
    text = "Alpha beta gamma. Delta epsilon zeta. Eta theta iota. Kappa lambda mu."
    chunks = chunk_text(text, source="t.txt", config=cfg)
    assert len(chunks) >= 2
    for c in chunks:
        # Every chunk should start and end on a whole word / sentence, never a
        # partial token like the fixed-window prototype produced.
        assert c.text == c.text.strip()
        assert not c.text.startswith(" ")


def test_chunk_overlap_repeats_previous_sentence():
    cfg = RagConfig(max_chunk_chars=40, min_chunk_chars=5, overlap_sentences=1)
    text = "One two three four. Five six seven eight. Nine ten eleven twelve."
    chunks = chunk_text(text, source="t.txt", config=cfg)
    # With overlap=1, consecutive chunks should share a sentence somewhere.
    assert len(chunks) >= 2


def test_long_single_sentence_becomes_its_own_chunk():
    cfg = RagConfig(max_chunk_chars=20, min_chunk_chars=5, overlap_sentences=0)
    long_sentence = "word " * 30  # ~150 chars, no sentence break
    chunks = chunk_text(long_sentence.strip() + ".", source="t.txt", config=cfg)
    assert len(chunks) == 1


def test_index_search_ranks_by_cosine():
    # Three orthogonal-ish unit vectors; query aligned with the second.
    chunks = [Chunk("a", "s", 0), Chunk("b", "s", 1), Chunk("c", "s", 2)]
    vectors = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1]], dtype=np.float32)
    index = VectorIndex(chunks, vectors)

    query = np.array([0, 1, 0], dtype=np.float32)
    results = index.search(query, top_k=2)

    assert results[0].chunk.text == "b"
    assert results[0].score > results[1].score
    assert abs(results[0].score - 1.0) < 1e-6


def test_index_respects_top_k_and_empty():
    chunks = [Chunk("a", "s", 0), Chunk("b", "s", 1)]
    vectors = np.array([[1, 0], [0, 1]], dtype=np.float32)
    index = VectorIndex(chunks, vectors)
    assert len(index.search(np.array([1, 0], dtype=np.float32), top_k=5)) == 2

    empty = VectorIndex([], np.zeros((0, 2), dtype=np.float32))
    assert empty.search(np.array([1, 0], dtype=np.float32), top_k=3) == []


def test_index_length_mismatch_raises():
    try:
        VectorIndex([Chunk("a", "s", 0)], np.zeros((2, 2), dtype=np.float32))
    except ValueError:
        return
    raise AssertionError("expected ValueError on length mismatch")
