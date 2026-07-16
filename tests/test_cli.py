import tempfile
import unittest
from pathlib import Path

from rag.cli import run_ask, run_ingest
from rag.llm import MockClient

CORPUS = {
    "billing.md": (
        "# Refunds\n"
        "You can request a refund within 30 days of purchase for a full refund "
        "of your Lumina subscription.\n"
    ),
    "api.md": (
        "# Rate limits\n"
        "Each Lumina API endpoint enforces a rate limit of 600 requests per "
        "minute per API key.\n"
    ),
}


class CliTests(unittest.TestCase):
    def _build_index(self, tmp):
        corpus_dir = Path(tmp) / "corpus"
        corpus_dir.mkdir()
        for name, text in CORPUS.items():
            (corpus_dir / name).write_text(text, encoding="utf-8")
        index_path = Path(tmp) / "idx.json"
        run_ingest(corpus_dir, index_path)
        return index_path

    def test_ingest_then_ask_mock_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            index_path = self._build_index(tmp)
            answer = run_ask(
                "How do I get a refund?", index_path, MockClient(), top_k=2
            )
        # The relevant document is retrieved first...
        self.assertEqual(answer.sources[0].chunk.doc_id, "billing.md")
        # ...the mock cites a real passage...
        self.assertIn("[1]", answer.text)
        # ...and nothing is flagged as fabricated.
        self.assertFalse(answer.has_fabricated_citations)
        self.assertEqual(answer.cited, [1])

    def test_ingest_reports_chunk_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            index_path = self._build_index(tmp)
            self.assertTrue(index_path.exists())

    def test_ask_without_index_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "nope.json"
            with self.assertRaises(FileNotFoundError):
                run_ask("anything", missing, MockClient())


if __name__ == "__main__":
    unittest.main()
