import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import crowd_action  # noqa: E402
import validate_crowd_critique as crowd  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "crowd"


def load_json(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class CrowdCritiqueTests(unittest.TestCase):
    def test_valid_critique_and_lease(self):
        critique = crowd.validate_critique(load_json("valid_critique.json"))
        lease = crowd.validate_lease_request(load_json("valid_lease.json"))
        self.assertEqual(critique["pericope_id"], "ephesians.p02")
        self.assertEqual(lease["kind"], "crowd_lease")
        self.assertTrue(critique["agent"]["model_self_reported"])

    def test_invalid_fixtures_fail_closed(self):
        for name in (
            "invalid_unknown_field.json",
            "invalid_english_source.json",
            "invalid_copyright.json",
        ):
            with self.subTest(name=name):
                with self.assertRaises(crowd.ValidationError):
                    crowd.validate_critique(load_json(name))

    def test_comment_parser_reads_fenced_json(self):
        text = (FIXTURES / "valid_comment.md").read_text(encoding="utf-8")
        action, payload = crowd.parse_comment(text)
        self.assertEqual(action, "critique")
        self.assertEqual(payload["verse_ref"], "Ephesians 1:4")

    def test_lease_then_accept_and_dedup(self):
        store = crowd.empty_store()
        now = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)
        lease_comment = "```json\n" + json.dumps(load_json("valid_lease.json")) + "\n```"
        leased = crowd.process_comment(
            store, lease_comment, "volunteer", "ephesians.p02", now=now
        )
        self.assertEqual(leased["action"], "lease")
        critique = load_json("valid_critique.json")
        critique["lease_id"] = leased["lease"]["lease_id"]
        comment = "```json\n" + json.dumps(critique) + "\n```"
        accepted = crowd.process_comment(
            store, comment, "volunteer", "ephesians.p02", now=now
        )
        self.assertEqual(accepted["action"], "critique")
        self.assertEqual(len(store["pericopes"]["ephesians.p02"]["accepted"]), 1)

        store2_lease = crowd.process_comment(
            store,
            lease_comment,
            "other-volunteer",
            "ephesians.p02",
            now=now,
        )
        critique["lease_id"] = store2_lease["lease"]["lease_id"]
        agreed = crowd.process_comment(
            store,
            "```json\n" + json.dumps(critique) + "\n```",
            "other-volunteer",
            "ephesians.p02",
            now=now,
        )
        self.assertEqual(agreed["action"], "critique")
        self.assertEqual(len(store["pericopes"]["ephesians.p02"]["accepted"]), 2)

        replay_lease = crowd.process_comment(
            store,
            lease_comment,
            "volunteer",
            "ephesians.p02",
            now=now,
        )
        critique["lease_id"] = replay_lease["lease"]["lease_id"]
        with self.assertRaises(crowd.ValidationError):
            crowd.process_comment(
                store,
                "```json\n" + json.dumps(critique) + "\n```",
                "volunteer",
                "ephesians.p02",
                now=now,
            )

    def test_expired_lease_cannot_submit(self):
        store = crowd.empty_store()
        now = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)
        lease_comment = "```json\n" + json.dumps(load_json("valid_lease.json")) + "\n```"
        leased = crowd.process_comment(
            store, lease_comment, "volunteer", "ephesians.p02", now=now
        )
        critique = load_json("valid_critique.json")
        critique["lease_id"] = leased["lease"]["lease_id"]
        later = now + timedelta(hours=25)
        with self.assertRaises(crowd.ValidationError):
            crowd.process_comment(
                store,
                "```json\n" + json.dumps(critique) + "\n```",
                "volunteer",
                "ephesians.p02",
                now=later,
            )

    def test_wrong_pericope_is_rejected(self):
        store = crowd.empty_store()
        lease_comment = "```json\n" + json.dumps(load_json("valid_lease.json")) + "\n```"
        with self.assertRaises(crowd.ValidationError):
            crowd.process_comment(store, lease_comment, "volunteer", "ephesians.p03")

    def test_event_plan_ignores_unlabeled_issue(self):
        event = load_json("event_critique.json")
        event["issue"]["labels"] = [{"name": "bug"}]
        plan = crowd_action.plan_from_event(event, crowd.empty_store())
        self.assertEqual(plan["action"], "ignore")

    def test_event_plan_grants_lease(self):
        event = load_json("event_critique.json")
        store = crowd.empty_store()
        plan = crowd_action.plan_from_event(event, store)
        self.assertEqual(plan["action"], "lease")
        self.assertEqual(plan["pericope_id"], "ephesians.p02")

    def test_cli_accepts_valid_fixture(self):
        rc = crowd.main([str(FIXTURES / "valid_critique.json")])
        self.assertEqual(rc, 0)

    def test_cli_rejects_invalid_fixture(self):
        rc = crowd.main([str(FIXTURES / "invalid_copyright.json")])
        self.assertEqual(rc, 1)

    def test_store_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "store.json"
            store = crowd.empty_store()
            crowd.save_store(path, store)
            loaded = crowd.load_store(path)
            self.assertEqual(loaded["next_lease"], 1)


if __name__ == "__main__":
    unittest.main()
