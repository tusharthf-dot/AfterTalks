"""Evaluate retrieval quality against the hand-labeled query set.

Run from the repository root:

    python -m eval.evaluate_retrieval            # default k from config
    python -m eval.evaluate_retrieval --top-k 3  # sweep a specific k

For each labeled query we retrieve the top-k chunks and check whether any of them
contains one of the query's relevance markers. From that we report two standard
retrieval metrics:

  hit_rate@k : fraction of queries where at least one relevant chunk is in the
               top k. Answers "does the right passage show up at all?"
  MRR@k      : mean reciprocal rank of the first relevant chunk. Answers "how
               near the top does it show up?" (1.0 = always rank 1.)

Both are appropriate here because each query has essentially one target passage.
The per-query table makes failures legible so you can see *which* queries miss
and tune chunking / k / the corpus accordingly, rather than staring at a single
aggregate number.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from coach.config import DEFAULT_CONFIG
from coach.rag.retriever import build_retriever, ingest_corpus

LABELS_PATH = Path(__file__).resolve().parent / "labeled_queries.json"


def _is_relevant(chunk_text: str, markers: list[str]) -> bool:
    lowered = chunk_text.lower()
    return any(m.lower() in lowered for m in markers)


def evaluate(top_k: int) -> None:
    labels = json.loads(LABELS_PATH.read_text(encoding="utf-8"))
    queries = labels["queries"]

    print(f"Connecting to vector store (top_k={top_k})...")
    retriever = build_retriever(DEFAULT_CONFIG.rag)

    if retriever.store.count() == 0:
        print("Vector store is empty — running ingestion first (python -m scripts.ingest logic)...")
        ingest_corpus(DEFAULT_CONFIG.rag)

    print(f"Corpus indexed: {retriever.store.count()} chunks\n")

    hits = 0
    reciprocal_ranks: list[float] = []

    header = f"{'#':>2}  {'hit':>3}  {'rank':>4}  query"
    print(header)
    print("-" * len(header))

    for i, item in enumerate(queries, start=1):
        retrieved = retriever.retrieve(item["query"], top_k=top_k)
        first_rank = 0
        for rank, r in enumerate(retrieved, start=1):
            if _is_relevant(r.chunk.text, item["relevant_contains"]):
                first_rank = rank
                break

        if first_rank:
            hits += 1
            reciprocal_ranks.append(1.0 / first_rank)
        else:
            reciprocal_ranks.append(0.0)

        hit_mark = "Y" if first_rank else "-"
        rank_str = str(first_rank) if first_rank else "-"
        query_preview = item["query"] if len(item["query"]) <= 60 else item["query"][:57] + "..."
        print(f"{i:>2}  {hit_mark:>3}  {rank_str:>4}  {query_preview}")

    n = len(queries)
    hit_rate = hits / n
    mrr = sum(reciprocal_ranks) / n

    print("\n" + "=" * 40)
    print(f"Queries        : {n}")
    print(f"hit_rate@{top_k}     : {hit_rate:.3f}  ({hits}/{n})")
    print(f"MRR@{top_k}          : {mrr:.3f}")
    print("=" * 40)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate retrieval quality.")
    parser.add_argument("--top-k", type=int, default=DEFAULT_CONFIG.rag.top_k)
    args = parser.parse_args()
    evaluate(args.top_k)


if __name__ == "__main__":
    main()
