import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mabt.dry_run import estimate  # noqa: E402
from mabt.ingest import ingest_book, load_normalized  # noqa: E402
from mabt.issues import issue_plan  # noqa: E402
from mabt.segment import validate_segmentation  # noqa: E402
from mabt.tokens import TOKENIZER_ID, count_tokens  # noqa: E402


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    return subprocess.run(
        [sys.executable, "-m", "mabt", *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


class PipelinePilotTests(unittest.TestCase):
    def test_ingest_matches_csv_counts(self):
        payload = ingest_book("ephesians")
        self.assertEqual(payload["verse_count"], 155)
        self.assertEqual(payload["word_count"], 2459)
        self.assertEqual(payload["source_commit"], "27a45ff1b7be6c17ccbfeac414f3f55732ae8e28")
        first = payload["verses"][0]
        self.assertEqual(first["published_ref"], "Ephesians 1:1")
        self.assertEqual(first["tokens"][0]["surface"], "Παῦλος")
        self.assertEqual(first["tokens"][0]["strong"], "3972")
        self.assertEqual(first["tokens"][0]["morph"], "N-NSM")
        self.assertTrue(first["tokens"][0]["lemma_hint"])

    def test_checked_in_normalized_file_matches_ingest(self):
        generated = ingest_book("ephesians")
        checked_in = load_normalized("ephesians")
        self.assertEqual(generated, checked_in)

    def test_segmentation_covers_ephesians(self):
        plan = validate_segmentation("ephesians")
        self.assertEqual(len(plan["pericopes"]), 15)
        self.assertEqual(plan["pericopes"][0]["start"], "1:1")
        self.assertEqual(plan["pericopes"][-1]["end"], "6:24")

    def test_issue_dry_run_lists_fifteen_pericopes(self):
        issues = issue_plan("ephesians")
        self.assertEqual(len(issues), 15)
        self.assertEqual(issues[0]["labels"][0], "needs-draft")
        result = run_cli("issues", "--book", "ephesians", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("github_writes: 0", result.stdout)
        self.assertIn("ephesians.p15", result.stdout)

    def test_token_counter_is_conservative(self):
        self.assertEqual(count_tokens(""), 0)
        self.assertEqual(count_tokens("abc"), 3)
        self.assertEqual(count_tokens("υἱός"), len("υἱός".encode("utf-8")))
        self.assertEqual(TOKENIZER_ID, "utf8_bytes")

    def test_dry_run_prints_tokens_and_makes_no_model_call(self):
        report = estimate("ephesians", "all")
        self.assertEqual(report["model_calls"], 0)
        self.assertEqual(report["cache_hits"], 0)
        self.assertGreater(report["draft_input_tokens"], 0)
        self.assertGreater(report["critique_input_tokens"], report["draft_input_tokens"])
        self.assertGreater(report["draft_output_token_ceiling"], 155 * 200)
        self.assertGreater(report["critique_output_token_ceiling"], 155 * 160)
        result = run_cli("run", "--book", "ephesians", "--stage", "all", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("model_calls: 0", result.stdout)
        self.assertIn("mode: dry-run", result.stdout)

    def test_run_without_allow_paid_stays_dry_run(self):
        result = run_cli("run", "--book", "ephesians", "--pericope", "ephesians.p01")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("mode: dry-run", result.stdout)
        self.assertIn("model_calls: 0", result.stdout)

    def test_allow_paid_without_key_fails_closed(self):
        env_key = os.environ.pop("PPQ_API_KEY", None)
        try:
            result = run_cli(
                "run",
                "--book",
                "ephesians",
                "--pericope",
                "ephesians.p01",
                "--allow-paid",
            )
        finally:
            if env_key is not None:
                os.environ["PPQ_API_KEY"] = env_key
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("PPQ_API_KEY", result.stderr)

    def test_cli_segment_check(self):
        result = run_cli("segment", "--book", "ephesians", "--check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("15 pericopes", result.stdout)

    def test_normalized_json_is_valid(self):
        path = ROOT / "data" / "source" / "normalized" / "ephesians.json"
        with path.open(encoding="utf-8") as handle:
            payload = json.load(handle)
        self.assertEqual(payload["verse_count"], 155)


if __name__ == "__main__":
    unittest.main()
