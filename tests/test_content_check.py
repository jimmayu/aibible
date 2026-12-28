import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import check_content  # noqa: E402


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def valid_verse(**overrides):
    verse = {
        "id": "ruth.1.1",
        "book_id": "ruth",
        "chapter": 1,
        "verse": 1,
        "source": {
            "edition": "Unicode/XML Leningrad Codex (UXLC)",
            "reference": "Ruth 1:1",
        },
        "draft_text": "In the days when the judges ruled.",
        "italics": [],
        "footnotes": [],
        "provenance": {
            "model": "unknown",
            "prompt_version": "unknown",
            "date": None,
        },
        "review": {
            "status": "draft",
            "reviewer": None,
            "approval_date": None,
        },
    }
    verse.update(overrides)
    return verse


def valid_book(verse=None):
    return {
        "schema_version": "1.0.0",
        "book_id": "ruth",
        "book_name": "Ruth",
        "testament": "OT",
        "source_edition": "Unicode/XML Leningrad Codex (UXLC)",
        "versification": "english",
        "verses": [verse or valid_verse()],
    }


def valid_catalog():
    return {
        "schema_version": "1.0.0",
        "books": [
            {
                "book_id": "ruth",
                "book_name": "Ruth",
                "testament": "OT",
                "status": "draft",
                "available": True,
                "chapters_available": [1],
                "notes": "Test draft.",
            }
        ],
    }


class ContentCheckTests(unittest.TestCase):
    def make_root(self, book=None, catalog=None) -> Path:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(tmp, ignore_errors=True))
        write_json(tmp / "data" / "bible" / "ruth.json", book or valid_book())
        write_json(tmp / "data" / "bible" / "catalog.json", catalog or valid_catalog())
        return tmp

    def test_valid_tree_passes(self):
        root = self.make_root()
        messages = check_content.check_tree(root)
        self.assertTrue(any("ruth.json" in message for message in messages))

    def test_placeholder_prefix_fails(self):
        verse = valid_verse(draft_text="Translation of Ruth 1:1: ויהי")
        root = self.make_root(book=valid_book(verse))
        with self.assertRaises(check_content.CheckError) as ctx:
            check_content.check_tree(root)
        self.assertIn("placeholder", str(ctx.exception))

    def test_greek_script_fails(self):
        verse = valid_verse(draft_text="Παῦλος apostle")
        root = self.make_root(book=valid_book(verse))
        with self.assertRaises(check_content.CheckError) as ctx:
            check_content.check_tree(root)
        self.assertIn("Greek or Hebrew", str(ctx.exception))

    def test_hebrew_script_fails(self):
        verse = valid_verse(draft_text="In the beginning בראשית")
        root = self.make_root(book=valid_book(verse))
        with self.assertRaises(check_content.CheckError):
            check_content.check_tree(root)

    def test_missing_review_field_fails(self):
        verse = valid_verse()
        del verse["review"]["status"]
        root = self.make_root(book=valid_book(verse))
        with self.assertRaises(check_content.CheckError) as ctx:
            check_content.check_tree(root)
        self.assertIn("review.status", str(ctx.exception))

    def test_approved_requires_reviewer_and_date(self):
        verse = valid_verse()
        verse["review"]["status"] = "approved"
        root = self.make_root(book=valid_book(verse))
        with self.assertRaises(check_content.CheckError):
            check_content.check_tree(root)

    def test_repository_canonical_data_passes(self):
        messages = check_content.check_tree(ROOT)
        self.assertTrue(messages)


if __name__ == "__main__":
    unittest.main()
