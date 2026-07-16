import unittest

from rag.answer import (
    answer_question,
    build_prompt,
    parse_citations,
    validate_citations,
)
from rag.chunker import Chunk
from rag.retrieve import RetrievedChunk


def fake_sources(n):
    return [
        RetrievedChunk(
            rank=i,
            score=1.0,
            chunk=Chunk(f"d.md#{i - 1}", "d.md", "Heading", f"text {i}", i - 1),
        )
        for i in range(1, n + 1)
    ]


class _FabricatingClient:
    """Returns an answer that cites a passage number that was never provided."""

    def complete(self, system, user):
        return "The limit resets hourly [1] and refunds take five days [99]."


class AnswerTests(unittest.TestCase):
    def test_parse_citations_deduplicates_in_first_seen_order(self):
        self.assertEqual(parse_citations("a [2] b [1] c [2]"), [2, 1])

    def test_validator_flags_out_of_range_citation(self):
        cited, fabricated = validate_citations("ok [1] and [99]", num_sources=2)
        self.assertEqual(cited, [1])
        self.assertEqual(fabricated, [99])

    def test_build_prompt_numbers_passages_and_includes_question(self):
        system, user = build_prompt("How does billing work?", fake_sources(2))
        self.assertIn("Lumina Analytics", system)
        self.assertIn("[1] source: d.md#0", user)
        self.assertIn("[2] source: d.md#1", user)
        self.assertIn("Question: How does billing work?", user)

    def test_answer_question_flags_fabricated_citation(self):
        answer = answer_question("q?", fake_sources(2), _FabricatingClient())
        self.assertEqual(answer.cited, [1])
        self.assertEqual(answer.fabricated, [99])
        self.assertTrue(answer.has_fabricated_citations)


if __name__ == "__main__":
    unittest.main()
