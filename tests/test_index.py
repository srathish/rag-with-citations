import tempfile
import unittest
from pathlib import Path

from rag.chunker import Chunk
from rag.index import BM25Index, tokenize


def make_chunks():
    return [
        Chunk(
            "billing.md#0",
            "billing.md",
            "Refunds",
            "Request a refund within 30 days for a full refund of your subscription.",
            0,
        ),
        Chunk(
            "api.md#0",
            "api.md",
            "Rate limits",
            "Each API endpoint enforces a rate limit measured in requests per minute.",
            0,
        ),
        Chunk(
            "setup.md#0",
            "setup.md",
            "Install",
            "Install the Lumina CLI and create a workspace during onboarding.",
            0,
        ),
    ]


class IndexTests(unittest.TestCase):
    def setUp(self):
        self.index = BM25Index()
        self.index.index(make_chunks())

    def test_ranks_relevant_chunk_first_for_refund_query(self):
        results = self.index.search("how do I get a refund", k=3)
        self.assertTrue(results)
        self.assertEqual(results[0][0], "billing.md#0")

    def test_ranks_relevant_chunk_first_for_rate_limit_query(self):
        results = self.index.search("api rate limit", k=3)
        self.assertEqual(results[0][0], "api.md#0")

    def test_scores_are_positive_and_descending(self):
        results = self.index.search("refund subscription", k=3)
        scores = [score for _, score in results]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertGreater(scores[0], 0.0)

    def test_unknown_terms_return_no_candidates(self):
        self.assertEqual(self.index.search("zzz nonexistent term", k=3), [])

    def test_json_round_trip_preserves_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "idx.json"
            self.index.save(path)
            loaded = BM25Index.load(path)
        self.assertEqual(loaded.size, self.index.size)
        self.assertEqual(
            self.index.search("refund", 3), loaded.search("refund", 3)
        )

    def test_tokenize_lowercases_and_splits(self):
        self.assertEqual(tokenize("Rate-Limit 429!"), ["rate", "limit", "429"])


if __name__ == "__main__":
    unittest.main()
