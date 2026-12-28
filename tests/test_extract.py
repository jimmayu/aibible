import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from extract_rendered_book import build_book, main as extract_main  # noqa: E402


class ExtractRenderedBookTests(unittest.TestCase):
    def test_fixture_extracts_italics_and_footnotes(self):
        page = (ROOT / "tests" / "fixtures" / "sample_book.html").read_text(encoding="utf-8")
        book = build_book(
            page,
            "daniel",
            "Recovered from rendered HTML, original model/prompt unknown.",
        )
        self.assertEqual(len(book["verses"]), 2)
        self.assertEqual(book["verses"][0]["review"]["status"], "draft")
        self.assertEqual(book["verses"][1]["draft_text"], "And the Lord gave Jehoiakim into his hand, with *some of* the vessels.")
        self.assertEqual(book["verses"][1]["italics"], ["some of"])
        self.assertEqual(book["verses"][1]["footnotes"][0]["text"], "A recovered footnote.")

    def test_cli_writes_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "daniel.json"
            code = extract_main(
                [
                    "--html",
                    str(ROOT / "tests" / "fixtures" / "sample_book.html"),
                    "--book-id",
                    "daniel",
                    "--out",
                    str(out),
                ]
            )
            self.assertEqual(code, 0)
            payload = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(payload["book_id"], "daniel")
            self.assertEqual(len(payload["verses"]), 2)

    def test_archived_daniel_verse_count(self):
        html_path = ROOT / "data" / "archive" / "rendered" / "daniel.html"
        json_path = ROOT / "data" / "bible" / "daniel.json"
        self.assertTrue(html_path.exists())
        self.assertTrue(json_path.exists())
        page = html_path.read_text(encoding="utf-8")
        book = build_book(
            page,
            "daniel",
            "Recovered from rendered HTML, original model/prompt unknown.",
        )
        stored = json.loads(json_path.read_text(encoding="utf-8"))
        self.assertEqual(len(book["verses"]), 361)
        self.assertEqual(len(stored["verses"]), 361)
        chapters = {}
        for verse in stored["verses"]:
            chapters[verse["chapter"]] = chapters.get(verse["chapter"], 0) + 1
        self.assertEqual(
            chapters,
            {1: 21, 2: 49, 3: 33, 4: 37, 5: 31, 6: 29, 7: 28, 8: 27, 9: 27, 10: 21, 11: 45, 12: 13},
        )


if __name__ == "__main__":
    unittest.main()
