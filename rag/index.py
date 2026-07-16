"""A BM25 retrieval index implemented from scratch in pure Python.

The index keeps per-chunk term frequencies, an inverted index for candidate
lookup, and the aggregate statistics BM25 needs (document frequency, average
document length). It serialises to JSON so `ingest` can build it once and `ask`
can load it without re-reading the corpus.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .chunker import Chunk

TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    """Lower-case and split text into alphanumeric tokens."""
    return TOKEN_RE.findall(text.lower())


@dataclass
class _Posting:
    length: int
    tf: dict[str, int]


class BM25Index:
    """An Okapi BM25 index over :class:`Chunk` passages.

    Args:
        k1: Term-frequency saturation parameter (typical range 1.2-2.0).
        b: Length-normalisation parameter (0 disables it, 1 fully applies it).
    """

    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.chunks: dict[str, Chunk] = {}
        self._postings: dict[str, _Posting] = {}
        self._inverted: dict[str, list[str]] = {}
        self._avgdl = 0.0

    @property
    def size(self) -> int:
        return len(self.chunks)

    # -- building -------------------------------------------------------------

    def _ingest(self, chunk: Chunk) -> None:
        tokens = tokenize(f"{chunk.heading} {chunk.text}")
        tf = dict(Counter(tokens))
        self.chunks[chunk.chunk_id] = chunk
        self._postings[chunk.chunk_id] = _Posting(len(tokens), tf)
        for term in tf:
            self._inverted.setdefault(term, []).append(chunk.chunk_id)

    def add(self, chunk: Chunk) -> None:
        """Add a single chunk and refresh aggregate statistics."""
        self._ingest(chunk)
        self._recompute()

    def index(self, chunks: list[Chunk]) -> None:
        """Add many chunks, recomputing aggregate statistics once."""
        for chunk in chunks:
            self._ingest(chunk)
        self._recompute()

    def _recompute(self) -> None:
        lengths = [posting.length for posting in self._postings.values()]
        self._avgdl = sum(lengths) / len(lengths) if lengths else 0.0

    # -- scoring --------------------------------------------------------------

    def _idf(self, term: str) -> float:
        df = len(self._inverted.get(term, ()))
        if df == 0:
            return 0.0
        return math.log(1 + (self.size - df + 0.5) / (df + 0.5))

    def score(self, query_terms: set[str], chunk_id: str) -> float:
        """Score one chunk against a set of unique query terms."""
        posting = self._postings[chunk_id]
        total = 0.0
        for term in query_terms:
            tf = posting.tf.get(term, 0)
            if tf == 0:
                continue
            denom = tf + self.k1 * (
                1 - self.b + self.b * posting.length / self._avgdl
            )
            total += self._idf(term) * (tf * (self.k1 + 1)) / denom
        return total

    def search(self, query: str, k: int = 5) -> list[tuple[str, float]]:
        """Return up to ``k`` ``(chunk_id, score)`` pairs, highest score first."""
        query_terms = set(tokenize(query))
        candidates: set[str] = set()
        for term in query_terms:
            candidates.update(self._inverted.get(term, ()))
        scored = [(cid, self.score(query_terms, cid)) for cid in candidates]
        # Sort by descending score, then chunk_id for deterministic ties.
        scored.sort(key=lambda pair: (-pair[1], pair[0]))
        return scored[:k]

    def get_chunk(self, chunk_id: str) -> Chunk:
        return self.chunks[chunk_id]

    # -- persistence ----------------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "k1": self.k1,
            "b": self.b,
            "chunks": [
                {
                    "chunk_id": chunk.chunk_id,
                    "doc_id": chunk.doc_id,
                    "heading": chunk.heading,
                    "text": chunk.text,
                    "ordinal": chunk.ordinal,
                    "length": self._postings[chunk_id].length,
                    "tf": self._postings[chunk_id].tf,
                }
                for chunk_id, chunk in self.chunks.items()
            ],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "BM25Index":
        index = cls(k1=data["k1"], b=data["b"])
        for row in data["chunks"]:
            chunk = Chunk(
                chunk_id=row["chunk_id"],
                doc_id=row["doc_id"],
                heading=row["heading"],
                text=row["text"],
                ordinal=row["ordinal"],
            )
            index.chunks[chunk.chunk_id] = chunk
            index._postings[chunk.chunk_id] = _Posting(row["length"], dict(row["tf"]))
            for term in row["tf"]:
                index._inverted.setdefault(term, []).append(chunk.chunk_id)
        index._recompute()
        return index

    def save(self, path: str | Path) -> None:
        Path(path).write_text(
            json.dumps(self.to_dict(), indent=2, sort_keys=True),
            encoding="utf-8",
        )

    @classmethod
    def load(cls, path: str | Path) -> "BM25Index":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
