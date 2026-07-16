"""LLM clients: a thin Anthropic SDK wrapper and an offline mock.

Both clients expose the same ``complete(system, user) -> str`` method so the
rest of the pipeline never depends on which one is in use. ``MockClient`` makes
every demo and test runnable with ``--mock`` and no API key.
"""

from __future__ import annotations

import os
import re

DEFAULT_MODEL = "claude-sonnet-5"

# Matches the first "[n] source: ...\n<body>" block in a built prompt so the
# mock can quote a real passage instead of inventing content.
_FIRST_PASSAGE_RE = re.compile(
    r"\[(\d+)\] source:[^\n]*\n(.+?)(?:\n\n\[\d+\] source:|\n\nQuestion:|\Z)",
    re.S,
)
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


class MissingAPIKeyError(RuntimeError):
    """Raised when a live answer is requested but no API key is configured."""


class MockClient:
    """Offline stand-in for the Anthropic client.

    It reads the numbered passages out of the prompt and answers from the
    highest-ranked one, citing it as ``[n]``. This keeps the citation validator
    honest (the mock only ever cites a real passage) while needing no network.
    """

    def complete(self, system: str, user: str) -> str:
        match = _FIRST_PASSAGE_RE.search(user)
        if not match:
            return "I could not find any relevant passages to answer that question."
        number = match.group(1)
        body = " ".join(match.group(2).split())
        first_sentence = _SENTENCE_SPLIT_RE.split(body)[0].strip()
        return (
            f"Based on the Lumina Analytics documentation, {first_sentence} "
            f"[{number}]"
        )


class AnthropicClient:
    """Wraps the ``anthropic`` SDK's Messages API.

    The model is taken from ``ANTHROPIC_MODEL`` (default ``claude-sonnet-5``).
    The ``anthropic`` package is imported lazily so mock-mode and the test suite
    never require it to be installed.
    """

    def __init__(self, model: str | None = None, max_tokens: int = 1024) -> None:
        self.model = model or os.environ.get("ANTHROPIC_MODEL", DEFAULT_MODEL)
        self.max_tokens = max_tokens
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise MissingAPIKeyError(
                "ANTHROPIC_API_KEY is not set. Export your key, or re-run with "
                "--mock to use the offline mock client (no API key required)."
            )
        try:
            import anthropic
        except ImportError as exc:  # pragma: no cover - depends on optional dep
            raise RuntimeError(
                "The 'anthropic' package is required for live answers. Install it "
                "with 'pip install anthropic', or re-run with --mock."
            ) from exc
        self._client = anthropic.Anthropic()

    def complete(self, system: str, user: str) -> str:
        message = self._client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(
            block.text for block in message.content if block.type == "text"
        ).strip()


def build_client(mock: bool = False, model: str | None = None):
    """Return a mock or live client depending on ``mock``."""
    return MockClient() if mock else AnthropicClient(model=model)
