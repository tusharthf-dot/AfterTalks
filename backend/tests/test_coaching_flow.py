"""Integration-style tests for the RAG-grounded coaching functions.

These verify the orchestration — retrieve context, inject it into the prompt,
call the model — using a fake retriever and fake LLM, so no embedding model or
network is needed. The fake LLM echoes back the prompt it received, letting us
assert that the retrieved context actually reached the model.
"""

from coach.coaching.advice import generate_advice
from coach.coaching.questions import generate_questions
from coach.db.repository import build_session


class FakeRetriever:
    def __init__(self, texts):
        self._texts = texts

    def retrieve_texts(self, query, top_k=None):
        return self._texts


class EchoLlm:
    """Records the prompt and returns it, so tests can inspect what was sent."""

    def __init__(self):
        self.last_prompt = None

    def chat(self, prompt, temperature=None):
        self.last_prompt = prompt
        return "MODEL_OUTPUT"


def test_generate_questions_injects_retrieved_context():
    retriever = FakeRetriever(["WISDOM_CHUNK_A", "WISDOM_CHUNK_B"])
    llm = EchoLlm()
    out = generate_questions("a tense situation", "a blunt response", retriever, llm)

    assert out == "MODEL_OUTPUT"
    assert "WISDOM_CHUNK_A" in llm.last_prompt      # context reached the model
    assert "a tense situation" in llm.last_prompt
    assert "a blunt response" in llm.last_prompt


def test_generate_advice_injects_context_and_reflection():
    retriever = FakeRetriever(["GROUNDING_TEXT"])
    llm = EchoLlm()
    out = generate_advice("situation", "response", "my reflection", retriever, llm)

    assert out == "MODEL_OUTPUT"
    assert "GROUNDING_TEXT" in llm.last_prompt
    assert "my reflection" in llm.last_prompt


def test_build_session_has_stable_schema():
    session = build_session(
        situation="s", response="r", questions="q", reflection="x",
        clarity=82.0, label="clear", advice="a",
        dimension_scores={"Confidence": 8, "Persuasiveness": 5, "Structure": 7, "Empathy": 4},
    )
    for key in ("Situation", "Response", "Questions", "Reflection", "Clarity",
                "Label", "Advice", "Confidence", "Empathy", "Trend"):
        assert key in session
    assert session["Trend"] is None
