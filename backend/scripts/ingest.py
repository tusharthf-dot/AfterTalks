"""Offline corpus ingestion.

Run from the repository root, after the Chroma service is up:

    python -m scripts.ingest

This chunks and embeds every .txt file under ``data/books`` and pushes the
result into the ChromaDB collection configured in ``coach/config.py``. It's
idempotent — chunk ids are stable, so re-running upserts rather than
duplicating. The API also runs this automatically on startup if it detects an
empty collection, but running it explicitly is the right move whenever the
corpus or chunking parameters change and you want the update to land before
anyone hits the API.
"""

from __future__ import annotations

import time

from coach.config import DEFAULT_CONFIG
from coach.rag.retriever import ingest_corpus


def main() -> None:
    print(f"Ingesting corpus from {DEFAULT_CONFIG.rag.books_dir} "
          f"into Chroma collection '{DEFAULT_CONFIG.rag.chroma_collection}' "
          f"at {DEFAULT_CONFIG.rag.chroma_host}:{DEFAULT_CONFIG.rag.chroma_port} ...")
    start = time.perf_counter()
    count = ingest_corpus(DEFAULT_CONFIG.rag)
    elapsed = time.perf_counter() - start
    print(f"Ingested {count} chunks in {elapsed:.1f}s.")


if __name__ == "__main__":
    main()
