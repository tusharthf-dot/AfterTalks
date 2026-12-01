"""Sentence-aware chunking.

The original prototype cut the corpus into fixed 500-character windows. That is
simple, but it slices through the middle of words and sentences, so a retrieved
chunk often begins and ends mid-thought. Here we split the text into sentences
first and then pack whole sentences into chunks up to a target size, with a
configurable sentence-level overlap between neighbours. Retrieved chunks are
therefore always made of complete sentences, which reads better both to the
embedding model and to the LLM that receives them as context.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from coach.config import RagConfig

# Split on sentence-ending punctuation followed by whitespace. This is a
# pragmatic heuristic, not a full NLP sentence tokenizer: it is cheap, has no
# dependencies, and is good enough for prose. It intentionally keeps the
# terminating punctuation attached to the sentence.
_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+")


@dataclass(frozen=True)
class Chunk:
    """A unit of retrievable text plus enough metadata to cite where it came from."""

    text: str
    source: str  # filename the chunk was drawn from
    index: int   # position of the chunk within the whole corpus


def split_sentences(text: str) -> list[str]:
    """Split a block of text into trimmed, non-empty sentences."""
    # Collapse runs of whitespace/newlines so paragraph breaks don't create
    # spurious empty sentences, then split on sentence boundaries.
    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []
    return [s.strip() for s in _SENTENCE_BOUNDARY.split(normalized) if s.strip()]


def chunk_text(text: str, source: str, config: RagConfig, start_index: int = 0) -> list[Chunk]:
    """Chunk a single document's text into sentence-aligned :class:`Chunk` objects.

    Sentences are packed greedily until the next sentence would push the chunk
    past ``max_chunk_chars``. The last ``overlap_sentences`` sentences of each
    chunk are carried into the start of the next one. Very short trailing chunks
    (below ``min_chunk_chars``) are merged back into the previous chunk so we
    don't emit stubs.
    """
    sentences = split_sentences(text)
    if not sentences:
        return []

    chunks: list[Chunk] = []
    current: list[str] = []
    current_len = 0
    index = start_index

    def flush() -> list[str]:
        """Emit the current buffer as a chunk and return the overlap tail."""
        nonlocal current_len, index
        if not current:
            return []
        chunk_str = " ".join(current)
        chunks.append(Chunk(text=chunk_str, source=source, index=index))
        index += 1
        tail = current[-config.overlap_sentences:] if config.overlap_sentences else []
        current_len = sum(len(s) + 1 for s in tail)
        return list(tail)

    for sentence in sentences:
        # A single sentence longer than the max becomes its own chunk.
        if len(sentence) >= config.max_chunk_chars:
            current = flush()  # close whatever we were building
            chunks.append(Chunk(text=sentence, source=source, index=index))
            index += 1
            current, current_len = [], 0
            continue

        if current_len + len(sentence) > config.max_chunk_chars and current:
            current = flush()
        current.append(sentence)
        current_len += len(sentence) + 1

    # Flush the remainder. If it is a tiny stub and we already have a chunk,
    # fold it into the previous chunk instead of emitting a fragment.
    if current:
        remainder = " ".join(current)
        if len(remainder) < config.min_chunk_chars and chunks:
            prev = chunks[-1]
            chunks[-1] = Chunk(text=f"{prev.text} {remainder}", source=prev.source, index=prev.index)
        else:
            chunks.append(Chunk(text=remainder, source=source, index=index))

    return chunks
