"""Command-line interface: ``ingest`` a corpus and ``ask`` questions of it."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .answer import Answer, answer_question
from .chunker import chunk_markdown
from .index import BM25Index
from .llm import MissingAPIKeyError, build_client
from .retrieve import retrieve

DEFAULT_INDEX = "rag_index.json"
SUPPORTED_SUFFIXES = {".md", ".txt"}


def run_ingest(
    directory: str | Path,
    index_path: str | Path,
    *,
    max_tokens: int = 120,
    overlap: int = 20,
) -> BM25Index:
    """Chunk every ``.md``/``.txt`` file under ``directory`` and save an index."""
    directory = Path(directory)
    if not directory.is_dir():
        raise NotADirectoryError(f"Not a directory: {directory}")
    paths = sorted(
        p for p in directory.rglob("*") if p.suffix.lower() in SUPPORTED_SUFFIXES
    )
    if not paths:
        raise FileNotFoundError(f"No .md or .txt files found under {directory}")

    all_chunks = []
    for path in paths:
        content = path.read_text(encoding="utf-8")
        all_chunks.extend(
            chunk_markdown(path.name, content, max_tokens=max_tokens, overlap=overlap)
        )

    index = BM25Index()
    index.index(all_chunks)
    index.save(index_path)
    return index


def run_ask(question: str, index_path: str | Path, client, *, top_k: int = 4) -> Answer:
    """Retrieve the top passages for ``question`` and produce a cited answer."""
    if not Path(index_path).exists():
        raise FileNotFoundError(
            f"Index not found at {index_path}. Run 'ingest' first."
        )
    index = BM25Index.load(index_path)
    retrieved = retrieve(index, question, k=top_k)
    return answer_question(question, retrieved, client)


def format_answer(answer: Answer) -> str:
    """Render an :class:`Answer` for the terminal, including source lines."""
    lines = [answer.text, "", "Sources:"]
    for result in answer.sources:
        chunk = result.chunk
        lines.append(
            f"  [{result.rank}] {chunk.chunk_id}  (score {result.score:.3f})  "
            f"{chunk.heading}"
        )
    if answer.has_fabricated_citations:
        bad = ", ".join(f"[{n}]" for n in answer.fabricated)
        lines.append("")
        lines.append(
            f"WARNING: the model cited {bad}, which do not map to any retrieved "
            "passage. Treat the flagged claims as unverified."
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rag",
        description="Retrieval-augmented generation with exact source citations.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    ingest = sub.add_parser(
        "ingest", help="Chunk and index a directory of .md/.txt files."
    )
    ingest.add_argument("directory", help="Directory of documents to index.")
    ingest.add_argument("--index", default=DEFAULT_INDEX, help="Output index path.")
    ingest.add_argument("--max-tokens", type=int, default=120)
    ingest.add_argument("--overlap", type=int, default=20)

    ask = sub.add_parser("ask", help="Ask a question against a built index.")
    ask.add_argument("question", help="The question to answer.")
    ask.add_argument("--index", default=DEFAULT_INDEX, help="Index path to load.")
    ask.add_argument("-k", "--top-k", type=int, default=4, help="Passages to retrieve.")
    ask.add_argument(
        "--mock",
        action="store_true",
        help="Use the offline mock client (no API key needed).",
    )
    ask.add_argument("--model", default=None, help="Override the Anthropic model.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "ingest":
        index = run_ingest(
            args.directory,
            args.index,
            max_tokens=args.max_tokens,
            overlap=args.overlap,
        )
        print(f"Indexed {index.size} chunks into {args.index}")
        return 0

    if args.command == "ask":
        try:
            client = build_client(mock=args.mock, model=args.model)
        except (MissingAPIKeyError, RuntimeError) as exc:
            print(str(exc), file=sys.stderr)
            return 2
        try:
            answer = run_ask(args.question, args.index, client, top_k=args.top_k)
        except FileNotFoundError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        print(format_answer(answer))
        return 1 if answer.has_fabricated_citations else 0

    return 0  # pragma: no cover - argparse requires a subcommand
