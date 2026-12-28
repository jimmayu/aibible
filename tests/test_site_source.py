import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SiteSourceTests(unittest.TestCase):
    def test_footnote_partial_escapes_note_text(self):
        text = (ROOT / "website" / "layouts" / "partials" / "footnotes.html").read_text(encoding="utf-8")
        self.assertIn("{{ .text }}", text)
        self.assertNotIn("safeHTML", text)

    def test_verse_partial_escapes_before_italics(self):
        text = (ROOT / "website" / "layouts" / "partials" / "verse.html").read_text(encoding="utf-8")
        self.assertIn("htmlEscape", text)
        self.assertIn("safeHTML", text)
        escape_at = text.index("htmlEscape")
        safe_at = text.index("safeHTML")
        self.assertLess(escape_at, safe_at)

    def test_footnote_js_does_not_use_innerhtml(self):
        text = (ROOT / "website" / "static" / "js" / "footnotes.js").read_text(encoding="utf-8")
        self.assertNotIn("innerHTML", text)
        self.assertIn("replaceChildren", text)
        self.assertIn("cloneNode", text)

    def test_hugo_config_exists(self):
        self.assertTrue((ROOT / "website" / "hugo.toml").exists())


if __name__ == "__main__":
    unittest.main()
