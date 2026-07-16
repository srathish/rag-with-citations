"""Heading-aware chunking for Markdown and plain-text documents.

A document is split on Markdown headings first, so each chunk stays within one
logical section. Sections longer than ``max_tokens`` (a whitespace-word proxy
for tokens) are further split into overlapping windows. Chunks get stable IDs of
the form ``"guide.md#3"`` so the same input always produces the same identifiers.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

HEADING_RE = re.compile(r"^#{1,6}\s+(.*\S)\s*$")


@dataclass(frozen=True)
class Chunk:
    """A single retrievable passage."""

    chunk_id: str
    doc_id: str
    heading: str
    text: str
    ordinal: int


@dataclass(frozen=True)
class _Section:
    heading: str
    body: str


def _split_sections(content: str) -> list[_Section]:
    """Split raw document text into (heading, body) sections."""
    sections: list[_Section] = []
    heading = ""
    lines: list[str] = []

    for line in content.splitlines():
        match = HEADING_RE.match(line)
        if match:
            body = "\n".join(lines).strip()
            if body or heading:
                sections.append(_Section(heading, body))
            heading = match.group(1).strip()
            lines = []
        else:
            lines.append(line)

    body = "\n".join(lines).strip()
    if body or heading:
        sections.append(_Section(heading, body))
    return sections


def _window(body: str, max_tokens: int, overlap: int) -> list[str]:
    """Split a section body into overlapping word windows."""
    words = body.split()
    if not words:
        return []
    if len(words) <= max_tokens:
        return [body.strip()]

    step = max_tokens - overlap
    windows: list[str] = []
    for start in range(0, len(words), step):
        windows.append(" ".join(words[start : start + max_tokens]))
        if start + max_tokens >= len(words):
            break
    return windows


def chunk_markdown(
    doc_id: str,
    content: str,
    *,
    max_tokens: int = 120,
    overlap: int = 20,
) -> list[Chunk]:
    """Chunk a single document into a list of :class:`Chunk` objects.

    Args:
        doc_id: Identifier for the source document, e.g. its file name. It forms
            the prefix of every chunk ID (``"guide.md#0"``).
        content: The raw Markdown or plain text.
        max_tokens: Maximum words per chunk before a section is windowed.
        overlap: Words shared between consecutive windows of a long section.

    Raises:
        ValueError: If ``overlap`` is not strictly smaller than ``max_tokens``.
    """
    if overlap >= max_tokens:
        raise ValueError("overlap must be smaller than max_tokens")
    if overlap < 0:
        raise ValueError("overlap must not be negative")

    chunks: list[Chunk] = []
    ordinal = 0
    for section in _split_sections(content):
        for body in _window(section.body, max_tokens, overlap):
            chunks.append(
                Chunk(
                    chunk_id=f"{doc_id}#{ordinal}",
                    doc_id=doc_id,
                    heading=section.heading,
                    text=body,
                    ordinal=ordinal,
                )
            )
            ordinal += 1
    return chunks
