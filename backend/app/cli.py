"""Interactive command-line reflection loop.

Run from the repository root with:  python -m app.cli

Sessions persist to Postgres and retrieval runs against Chroma, both configured
in ``coach/config.py``. Run ``python -m scripts.ingest`` once before the first
use so the vector store has data — this loop connects to it but does not
ingest, so retrieval will silently return nothing if the store is empty.
"""

from __future__ import annotations

from coach.coaching.advice import generate_advice
from coach.coaching.clarity import clarity_score
from coach.coaching.questions import generate_questions
from coach.coaching.scoring import score_dimensions
from coach.coaching.trend import compute_trend
from coach.config import DEFAULT_CONFIG, CoachConfig
from coach.db.repository import append_session, build_session, load_sessions, update_trend
from coach.db.session import init_db
from coach.llm import LlmClient
from coach.rag.retriever import Retriever, build_retriever


def _print_history(sessions: list[dict]) -> None:
    if not sessions:
        print("You have 0 past sessions.")
        return
    print(f"Welcome back — you have {len(sessions)} past reflection(s).")
    for i, s in enumerate(sessions, start=1):
        print(f"\nReflection {i}")
        print(f"  Situation: {s.get('Situation', 'N/A')}")
        print(f"  Response:  {s.get('Response', 'N/A')}")
        print(f"  Clarity:   {s.get('Clarity', 'N/A')} ({s.get('Label', 'N/A')})")


def run(config: CoachConfig = DEFAULT_CONFIG) -> None:
    """Run the interactive reflection session."""
    init_db()
    print("Connecting to the vector store (run `python -m scripts.ingest` first if this is a fresh setup)...")
    retriever: Retriever = build_retriever(config.rag)
    if retriever.store.count() == 0:
        print("Warning: the vector store is empty. Advice and questions will not be grounded until "
              "you run `python -m scripts.ingest`.")
    llm = LlmClient(config.llm)

    sessions = load_sessions()
    _print_history(sessions)

    print("\nEnter a Situation and Response, or type 'done' as the situation to finish.")
    while True:
        situation = input("\nSituation: ").strip()
        if situation.lower() == "done":
            print("Goodbye.")
            break

        response = input("Response: ").strip()

        clarity, label = clarity_score(response)
        if len(response.split()) < config.min_words_for_analysis or clarity < config.min_clarity_for_analysis:
            print("Your response isn't clear or long enough for analysis. Try expanding it.")
            continue
        print(f"Clarity: {clarity} ({label})")

        dimension_scores = score_dimensions(situation, response, llm, config)

        questions = generate_questions(situation, response, retriever, llm, config)
        print("\nReflect on these questions:")
        print(questions)

        reflection = input("\nYour reflection: ").strip()
        advice = generate_advice(situation, response, reflection, retriever, llm, config)
        print("\nCoaching:")
        print(advice)

        session = build_session(
            situation=situation,
            response=response,
            questions=questions,
            reflection=reflection,
            clarity=clarity,
            label=label,
            advice=advice,
            dimension_scores=dimension_scores,
        )
        saved = append_session(session)
        sessions.append(saved)
        trend = compute_trend(sessions, config)
        update_trend(saved["id"], trend)


if __name__ == "__main__":
    run()
