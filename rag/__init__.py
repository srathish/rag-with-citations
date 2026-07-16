"""rag: retrieval-augmented generation with exact source citations.

The package is a small, dependency-light pipeline:

    chunker  -> heading-aware chunking of .md/.txt into stable chunk IDs
    index    -> a from-scratch BM25 index with JSON persistence
    retrieve -> top-k retrieval with scores
    answer   -> a numbered-context prompt whose [n] citations are validated
    llm      -> a thin Anthropic SDK wrapper plus an offline MockClient
    cli      -> `ingest` and `ask` commands
"""

from .answer import (
    Answer,
    answer_question,
    build_prompt,
    parse_citations,
    validate_citations,
)
from .chunker import Chunk, chunk_markdown
from .index import BM25Index, tokenize
from .llm import AnthropicClient, MissingAPIKeyError, MockClient, build_client
from .retrieve import RetrievedChunk, retrieve

__version__ = "0.1.0"

__all__ = [
    "Answer",
    "AnthropicClient",
    "BM25Index",
    "Chunk",
    "MissingAPIKeyError",
    "MockClient",
    "RetrievedChunk",
    "answer_question",
    "build_client",
    "build_prompt",
    "chunk_markdown",
    "parse_citations",
    "retrieve",
    "tokenize",
    "validate_citations",
]
