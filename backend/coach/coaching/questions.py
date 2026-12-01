"""RAG-grounded Socratic question generation.

Retrieves relevant passages from the communication corpus and asks the model to
produce a small number of reflective questions informed by that context. The
retrieval query is the situation plus the response, so the questions are grounded
in wisdom relevant to what actually happened rather than to the situation alone.
"""

from __future__ import annotations

from coach.config import DEFAULT_CONFIG, CoachConfig
from coach.llm import LlmClient
from coach.rag.retriever import Retriever

_PROMPT = """You are a Socratic communication coach. Generate 2-3 questions (depending on how complex the input is) that help the person reflect on what they said. The questions should be emotionally resonant and specific to this input.

Relevant wisdom from communication texts (use this to inform your questions where relevant):
{context}

From the four categories below, choose the 2-3 most relevant to this specific situation and ask one question from each chosen category:
1. Probing an assumption the user might have made.
2. The reasons or evidence behind their specific response.
3. The other person's perspective - how they might have interpreted the response, and what they might have inferred about the user from it.
4. The implications or results of the response, read from a third person's point of view.

Constraints:
- Do not give advice.
- Stay in question form.
- Do not be generic.
- Keep each question concise but complete - one natural, well-phrased sentence each.
- One question per category; no compound or multi-part questions.
- Do not show category names or numbers - just the questions.

Situation: {situation}
Response: {response}"""


def generate_questions(
    situation: str,
    response: str,
    retriever: Retriever,
    llm: LlmClient,
    config: CoachConfig = DEFAULT_CONFIG,
) -> str:
    """Return newline-separated Socratic questions grounded in retrieved context."""
    context = "\n\n".join(retriever.retrieve_texts(f"{situation} {response}"))
    prompt = _PROMPT.format(context=context, situation=situation, response=response)
    return llm.chat(prompt, temperature=config.llm.generation_temperature)
