"""RAG-grounded coaching advice.

Retrieves relevant passages and asks the model to diagnose the exchange, propose a
better response, and name the applicable principle — explicitly instructing it to
stay grounded in the retrieved context and to say so when the context does not
support a principle, rather than inventing one. That grounding instruction is what
makes this retrieval-augmented rather than the model free-associating.
"""

from __future__ import annotations

from coach.config import DEFAULT_CONFIG, CoachConfig
from coach.llm import LlmClient
from coach.rag.retriever import Retriever

_PROMPT = """You are a communication coach. Provide practical communication advice grounded in the Relevant Wisdom/Context below.

Relevant Wisdom/Context:
{context}

Instructions:
- Use the provided wisdom as the primary source for your coaching.
- Analyze the Situation, Response, and Reflection together.
- Evaluate: (1) what is happening in the situation, (2) how effective the response was, (3) whether the reflection is accurate, useful, biased, incomplete, or contains blind spots.
- Do not invent communication principles that are not supported by the provided context.
- If the context does not contain enough relevant information to support a principle, say so explicitly rather than inventing one.
- Keep the coaching practical, actionable, and specific to the scenario. Be thorough but concise.

Situation:
{situation}

Response:
{response}

Reflection:
{reflection}

Output ONLY in this format:

Diagnosis:
[Your analysis of the situation, response, and reflection.]

Better Response:
[A revised response that is more effective and supported by the provided wisdom.]

Applicable Principle:
[The principle from the provided wisdom that best applies, or a statement that no clearly supported principle was found in the retrieved wisdom.]"""


def generate_advice(
    situation: str,
    response: str,
    reflection: str,
    retriever: Retriever,
    llm: LlmClient,
    config: CoachConfig = DEFAULT_CONFIG,
) -> str:
    """Return coaching advice grounded in retrieved communication wisdom."""
    context = "\n\n".join(retriever.retrieve_texts(f"{situation} {response}"))
    prompt = _PROMPT.format(
        context=context, situation=situation, response=response, reflection=reflection
    )
    return llm.chat(prompt, temperature=config.llm.generation_temperature)
