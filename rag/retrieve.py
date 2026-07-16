"""Top-k retrieval over a :class:`~rag.index.BM25Index`."""

from __future__ import annotations

from dataclasses import dataclass

from .chunker import Chunk
from .index import BM25Index


@dataclass
class RetrievedChunk:
    """A chunk returned by retrieval, with its 1-based rank and BM25 score."""

    rank: int
    score: float
    chunk: Chunk


def retrieve(index: BM25Index, query: str, k: int = 4) -> list[RetrievedChunk]:
    """Return the top ``k`` chunks for ``query`` as ranked results."""
    results: list[RetrievedChunk] = []
    for rank, (chunk_id, score) in enumerate(index.search(query, k), start=1):
        results.append(
            RetrievedChunk(rank=rank, score=score, chunk=index.get_chunk(chunk_id))
        )
    return results
