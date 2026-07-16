"""Prompt construction and citation validation.

The model is given the retrieved passages numbered ``[1]``, ``[2]``, ... and is
asked to cite each claim with the matching bracketed number. After the model
responds we parse every ``[n]`` it emitted and check it maps to a real retrieved
passage. Any citation outside that range is a fabricated citation and is flagged.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .retrieve import RetrievedChunk

CITATION_RE = re.compile(r"\[(\d+)\]")

SYSTEM_PROMPT = (
    "You are a documentation assistant for a product called Lumina Analytics. "
    "Answer the user's question using ONLY the numbered context passages that "
    "follow. Cite every claim with the bracketed number of the passage it comes "
    "from, e.g. [1]. If the passages do not contain the answer, say so plainly "
    "and do not invent facts. Never cite a passage number that was not provided."
)


@dataclass
class Answer:
    """The model's answer plus the outcome of citation validation."""

    text: str
    question: str
    sources: list[RetrievedChunk]
    cited: list[int] = field(default_factory=list)
    fabricated: list[int] = field(default_factory=list)

    @property
    def has_fabricated_citations(self) -> bool:
        return bool(self.fabricated)


def build_prompt(question: str, retrieved: list[RetrievedChunk]) -> tuple[str, str]:
    """Build the ``(system, user)`` prompt with numbered context passages."""
    lines = ["Context passages:", ""]
    for result in retrieved:
        chunk = result.chunk
        lines.append(
            f'[{result.rank}] source: {chunk.chunk_id} (heading: "{chunk.heading}")'
        )
        lines.append(chunk.text)
        lines.append("")
    lines.append(f"Question: {question}")
    lines.append("")
    lines.append("Answer using only the passages above, citing each claim as [n].")
    return SYSTEM_PROMPT, "\n".join(lines)


def parse_citations(text: str) -> list[int]:
    """Return the citation numbers in ``text`` in first-seen order, deduplicated."""
    seen: list[int] = []
    for match in CITATION_RE.finditer(text):
        number = int(match.group(1))
        if number not in seen:
            seen.append(number)
    return seen


def validate_citations(text: str, num_sources: int) -> tuple[list[int], list[int]]:
    """Split cited numbers into ``(valid, fabricated)`` lists.

    A citation is valid when it refers to a passage in ``1..num_sources``.
    """
    cited: list[int] = []
    fabricated: list[int] = []
    for number in parse_citations(text):
        if 1 <= number <= num_sources:
            cited.append(number)
        else:
            fabricated.append(number)
    return cited, fabricated


def answer_question(question, retrieved, client) -> Answer:
    """Prompt ``client`` with the retrieved passages and validate the citations.

    ``client`` is any object with a ``complete(system, user) -> str`` method
    (see :mod:`rag.llm`).
    """
    system, user = build_prompt(question, retrieved)
    text = client.complete(system, user).strip()
    cited, fabricated = validate_citations(text, len(retrieved))
    return Answer(
        text=text,
        question=question,
        sources=retrieved,
        cited=cited,
        fabricated=fabricated,
    )
