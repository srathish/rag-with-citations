# rag-with-citations

Retrieval-augmented generation with **exact source citations** — heading-aware
chunking, a **from-scratch BM25 retriever**, and answers whose citations are
**validated against the passages that were actually retrieved**.

I built this to show a RAG pipeline where I understand every piece rather than
wiring together black boxes. The retriever is hand-written BM25 (no vector DB,
no embedding service), and the answer layer refuses to trust the model blindly:
every `[n]` the model emits is checked, and any citation that doesn't map to a
real retrieved passage is flagged in the output.

## Overview

The pipeline has five small stages, each in its own module:

1. **Chunker** (`rag/chunker.py`) — splits `.md`/`.txt` on Markdown headings so
   passages stay within one logical section, then windows any oversized section
   with configurable overlap. Chunks get stable IDs like `billing-faq.md#2`.
2. **Index** (`rag/index.py`) — an Okapi BM25 index written from scratch in pure
   Python: tokenizer, per-document term frequencies, inverted index, IDF, and
   the `k1`/`b` parameters. It serialises to a single JSON file.
3. **Retrieve** (`rag/retrieve.py`) — top-k lookup returning chunks with scores.
4. **Answer** (`rag/answer.py`) — builds a prompt with numbered passages, asks
   the model to cite claims as `[n]`, then parses and **validates** each `[n]`.
5. **LLM** (`rag/llm.py`) — a thin wrapper over the `anthropic` SDK, plus a
   `MockClient` so the whole thing runs offline with `--mock` and zero keys.

## Architecture

```mermaid
flowchart LR
    A["corpus/*.md"] --> B["chunker<br/>heading split + overlap<br/>stable IDs"]
    B --> C["index<br/>BM25 from scratch<br/>JSON persistence"]
    C -->|ingest| D[("rag_index.json")]
    D -->|ask| E["retrieve<br/>top-k + scores"]
    E --> F["answer<br/>numbered prompt + [n]"]
    G["llm wrapper<br/>Anthropic SDK / MockClient"] --> F
    F --> H["citation validator<br/>flags fabricated [n]"]
    H --> I["cited answer + sources"]
```

## Design decisions

- **BM25 from scratch, no vector store.** For a small documentation corpus,
  lexical BM25 is strong, fully explainable, and has zero infrastructure. Every
  score can be traced back to term frequency and IDF. Writing it by hand also
  documents that I understand the ranking function rather than importing it.
- **Heading-aware chunking with word-based sizing.** Splitting on headings keeps
  each chunk topically coherent, which makes citations meaningful. I size chunks
  by whitespace-word count — a deliberate, dependency-free proxy for tokens (see
  Limitations).
- **Stable chunk IDs.** IDs are `"<file>#<ordinal>"`, assigned in document order.
  The same input always yields the same IDs, so an index rebuild doesn't churn
  citations. This is covered by a test.
- **Citations are validated, not trusted.** The model is told to cite `[n]`, but
  the code independently parses every `[n]` and checks it against the retrieved
  set. A fabricated `[99]` is surfaced as a warning instead of being passed off
  as a real source — the whole point of the project.
- **One LLM seam.** Both the real client and the mock implement
  `complete(system, user) -> str`, so retrieval, prompting, and validation never
  depend on which backend is in use. The `anthropic` import is lazy, so mock mode
  and the tests need nothing installed.
- **Model from the environment.** The live client reads `ANTHROPIC_MODEL`
  (default `claude-sonnet-5`) and gives a friendly error if `ANTHROPIC_API_KEY`
  is missing, pointing you at `--mock`.

## Quickstart

Clone the repo and, from its root, build an index over the sample corpus:

```bash
python3 -m rag ingest corpus
# -> Indexed N chunks into rag_index.json
```

### Without an API key (offline, `--mock`)

```bash
python3 -m rag ask "How do I get a refund?" --mock
```

The mock client answers from the top-ranked passage and cites it, so you can see
retrieval, prompting, and citation validation end-to-end with no key.

### With an API key (live)

```bash
export ANTHROPIC_API_KEY=sk-ant-...      # your key
pip install -r requirements.txt          # installs the anthropic SDK
python3 -m rag ask "What are the API rate limits?"
```

Optionally set `ANTHROPIC_MODEL` (defaults to `claude-sonnet-5`) or pass
`--model`. Either mode prints the answer, the ranked sources with BM25 scores,
and a warning line if the model cited anything that wasn't retrieved.

## How I know it works

The test suite uses only the Python standard library (`unittest` + small stub
clients) — no pip installs are needed to run it, and no network is touched.

```bash
# Run the tests
python3 -m unittest discover -s tests -v

# Byte-compile every module
python3 -m py_compile rag/*.py tests/*.py
```

The tests cover the behaviour that matters:

- **Chunking** — headings become separate chunks, long sections split into
  overlapping windows that don't exceed the size budget, chunk IDs are stable
  and correctly formatted, and text before the first heading is kept.
- **BM25** — the relevant document ranks first for obvious queries ("refund",
  "rate limit"), scores are positive and descending, and the JSON round-trip
  reproduces identical search results.
- **Citations** — the validator catches a fabricated `[99]`, and an end-to-end
  `ask` in mock mode retrieves the right document and returns a clean, cited
  answer with nothing flagged.

## Limitations

- **Lexical retrieval only.** BM25 matches words, not meaning. A query that
  shares no vocabulary with the relevant passage ("reimbursement" vs "refund")
  can miss it. A production system would add embeddings or query expansion.
- **Word-count "tokens."** Chunk sizing counts whitespace words, not real model
  tokens. It's a stable, dependency-free approximation, not an exact token
  budget.
- **Citation validation checks existence, not faithfulness.** It confirms every
  `[n]` maps to a retrieved passage; it does not verify that the passage
  actually supports the sentence it's attached to. That would need an entailment
  check.
- **Flat filenames as document IDs.** Chunk IDs use the file name, so two files
  with the same name in different subdirectories would collide.
- **The mock client is a stand-in.** `--mock` quotes the top passage so the
  pipeline is exercisable offline; it does not reason. Use a real key for
  substantive answers.
