import unittest

from rag.chunker import chunk_markdown


class ChunkerTests(unittest.TestCase):
    def test_headings_become_separate_chunks(self):
        content = "# Intro\nHello world.\n\n# Setup\nInstall the CLI first.\n"
        chunks = chunk_markdown("guide.md", content, max_tokens=50, overlap=5)
        self.assertEqual([c.heading for c in chunks], ["Intro", "Setup"])
        self.assertEqual([c.ordinal for c in chunks], [0, 1])
        self.assertEqual(chunks[0].text, "Hello world.")

    def test_chunk_ids_are_stable_and_formatted(self):
        content = "# A\nsome text here\n# B\nmore text here"
        first = chunk_markdown("guide.md", content, max_tokens=50, overlap=5)
        second = chunk_markdown("guide.md", content, max_tokens=50, overlap=5)
        self.assertEqual([c.chunk_id for c in first], [c.chunk_id for c in second])
        self.assertEqual(first[0].chunk_id, "guide.md#0")
        self.assertEqual(first[1].chunk_id, "guide.md#1")

    def test_long_section_splits_with_overlap(self):
        body = " ".join(f"w{i}" for i in range(30))
        chunks = chunk_markdown("guide.md", f"# Long\n{body}", max_tokens=10, overlap=3)

        self.assertGreater(len(chunks), 1)
        # No chunk exceeds the word budget.
        for chunk in chunks:
            self.assertLessEqual(len(chunk.text.split()), 10)
        # Consecutive chunks share exactly `overlap` boundary words.
        for prev, nxt in zip(chunks, chunks[1:]):
            self.assertEqual(prev.text.split()[-3:], nxt.text.split()[:3])
        # Ordinals remain sequential across windows of one section.
        self.assertEqual([c.ordinal for c in chunks], list(range(len(chunks))))

    def test_overlap_must_be_smaller_than_max(self):
        with self.assertRaises(ValueError):
            chunk_markdown("g.md", "# H\na b c", max_tokens=5, overlap=5)

    def test_intro_text_before_first_heading_is_kept(self):
        chunks = chunk_markdown("g.md", "leading text\n# H\nbody", max_tokens=50)
        self.assertEqual(chunks[0].heading, "")
        self.assertEqual(chunks[0].text, "leading text")


if __name__ == "__main__":
    unittest.main()
