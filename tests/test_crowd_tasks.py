import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import crowd_action  # noqa: E402
import crowd_tasks as tasks  # noqa: E402
import validate_crowd_critique as crowd  # noqa: E402
from crowd_config import load_config  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "crowd"
NOW = datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc)


def load_json(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def fenced(payload: dict) -> str:
    return "```json\n" + json.dumps(payload) + "\n```"


def live_store() -> dict:
    path = FIXTURES / "live_store_1_1_0.json"
    store = crowd.migrate_store(json.loads(path.read_text(encoding="utf-8")))
    store.setdefault("processed_comments", [])
    return store


def any_lease(model: str, request_id: str) -> dict:
    return {
        "schema_version": "1.0.0",
        "kind": "crowd_lease",
        "protocol_version": "1.3.0",
        "pericope_id": "any",
        "client_request_id": request_id,
        "agent": {
            "tool": "test-agent",
            "model": model,
            "model_version": "1",
            "model_self_reported": True,
        },
    }


class CrowdTaskIndexTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config()

    def test_live_store_index_lists_open_coverage(self):
        store = live_store()
        issues = [
            {
                "number": 9,
                "html_url": "https://github.com/jimmayu/aibible/issues/9",
                "user": {"login": "github-actions[bot]", "type": "Bot"},
                "labels": [
                    {"name": "needs-crowd-critique"},
                    {"name": "pericope:ephesians.p01"},
                ],
            },
            {
                "number": 10,
                "html_url": "https://github.com/jimmayu/aibible/issues/10",
                "user": {"login": "github-actions[bot]", "type": "Bot"},
                "labels": [
                    {"name": "needs-crowd-critique"},
                    {"name": "pericope:ephesians.p02"},
                ],
            },
            {
                "number": 11,
                "html_url": "https://github.com/jimmayu/aibible/issues/11",
                "user": {"login": "github-actions[bot]", "type": "Bot"},
                "labels": [
                    {"name": "needs-crowd-critique"},
                    {"name": "pericope:ephesians.p03"},
                ],
            },
        ]
        index = tasks.build_task_index(
            store, self.config, issues=issues, now=NOW
        )
        self.assertEqual(index["authority"], "convenience_only")
        self.assertEqual(index["open_task_count"], 3)
        self.assertEqual(index["next_action"], "claim")
        by_id = {task["pericope_id"]: task for task in index["open_tasks"]}
        self.assertEqual(by_id["ephesians.p01"]["issue_number"], 9)
        verses = {row["verse_ref"]: row for row in by_id["ephesians.p01"]["verses"]}
        self.assertEqual(verses["Ephesians 1:1"]["critique_count"], 1)
        self.assertEqual(verses["Ephesians 1:1"]["independent_accounts"], 1)
        self.assertEqual(verses["Ephesians 1:1"]["normalized_models"], ["grok-bot"])
        self.assertEqual(
            verses["Ephesians 1:2"]["normalized_models"],
            ["anthropic/claude-haiku-5.5"],
        )
        p02 = {row["verse_ref"]: row for row in by_id["ephesians.p02"]["verses"]}
        self.assertEqual(p02["Ephesians 1:10"]["critique_count"], 1)
        self.assertEqual(p02["Ephesians 1:4"]["critique_count"], 0)
        self.assertTrue(by_id["ephesians.p02"]["lease_available"])
        encoded = tasks.index_bytes(index)
        self.assertLessEqual(len(encoded), tasks.MAX_INDEX_BYTES)
        self.assertNotIn('"submitter"', encoded.decode("utf-8"))

    def test_empty_store_index_has_no_open_tasks(self):
        index = tasks.build_task_index(crowd.empty_store(), self.config, now=NOW)
        self.assertEqual(index["open_tasks"], [])
        self.assertEqual(index["open_task_count"], 0)
        self.assertEqual(index["next_action"], "stop")
        self.assertEqual(index["message"], "No open crowd tasks.")
        self.assertIsNone(
            tasks.choose_next_task(
                crowd.empty_store(), "ann", "model-a", self.config, now=NOW
            )
        )

    def test_index_stays_under_a_forced_size_limit(self):
        store = live_store()
        index = tasks.build_task_index(
            store, self.config, now=NOW, max_bytes=900
        )
        encoded = json.dumps(index, ensure_ascii=False, separators=(",", ":"))
        self.assertLessEqual(len(encoded.encode("utf-8")), 900)
        self.assertTrue(index.get("truncated") or index.get("compact"))
        self.assertEqual(index["authority"], "convenience_only")

    def test_index_rebuild_is_stable_apart_from_generated_at(self):
        store = live_store()
        first = tasks.build_task_index(store, self.config, now=NOW)
        later = datetime(2026, 12, 31, 13, 0, tzinfo=timezone.utc)
        second = tasks.build_task_index(store, self.config, now=later)
        self.assertNotEqual(first["generated_at"], second["generated_at"])
        self.assertEqual(tasks.comparable_index(first), tasks.comparable_index(second))

    def test_next_task_prefers_uncovered_verses_and_is_stable(self):
        store = live_store()
        first = tasks.choose_next_task(
            store,
            "ann",
            "google/gemini-2.5-flash",
            self.config,
            client_request_id="req-ann",
            now=NOW,
        )
        again = tasks.choose_next_task(
            store,
            "ann",
            "google/gemini-2.5-flash",
            self.config,
            client_request_id="req-ann",
            now=NOW,
        )
        self.assertEqual(first, again)
        self.assertIsNotNone(first)
        self.assertNotEqual(first["verse_ref"], "Ephesians 1:1")
        index = tasks.build_task_index(store, self.config, now=NOW)
        from_index = tasks.choose_from_index(
            index,
            "ann",
            "google/gemini-2.5-flash",
            client_request_id="req-ann",
            config=self.config,
        )
        self.assertEqual(from_index["verse_ref"], first["verse_ref"])
        self.assertEqual(from_index["pericope_id"], first["pericope_id"])

    def test_tied_agents_do_not_all_take_the_same_verse(self):
        store = live_store()
        picks = []
        for index, login in enumerate(("ann", "ben", "cam", "deb", "eli", "fay")):
            choice = tasks.choose_next_task(
                store,
                login,
                "model-shared",
                self.config,
                client_request_id=f"req-{index}",
                now=NOW,
            )
            picks.append(choice["verse_ref"])
        self.assertGreater(len(set(picks)), 1)

    def test_any_lease_assigns_and_later_request_sees_the_first_lease(self):
        store = live_store()
        first = crowd.process_comment(
            store,
            fenced(any_lease("model-a", "req-a")),
            "ann",
            "any",
            now=NOW,
            config=self.config,
            github_id=11,
        )
        self.assertEqual(first["action"], "lease")
        self.assertTrue(first["assigned_from_any"])
        self.assertNotEqual(first["lease"]["pericope_id"], "any")
        self.assertTrue(first["suggested_verse"])
        second = crowd.process_comment(
            store,
            fenced(any_lease("model-b", "req-b")),
            "ben",
            "any",
            now=NOW,
            config=self.config,
            github_id=12,
        )
        self.assertEqual(second["action"], "lease")
        self.assertNotEqual(
            (first["lease"]["pericope_id"], first["suggested_verse"]),
            (second["lease"]["pericope_id"], second["suggested_verse"]),
        )
        self.assertEqual(len(store["leases"]), 6)

    def test_old_protocol_cannot_request_any_and_named_lease_still_works(self):
        payload = any_lease("model-a", "req-old")
        payload["protocol_version"] = "1.2.0"
        with self.assertRaises(crowd.ValidationError) as raised:
            crowd.validate_lease_request(payload)
        self.assertIn("requires protocol_version 1.3.0", str(raised.exception))
        named = load_json("valid_lease.json")
        named["protocol_version"] = "1.2.0"
        cleaned = crowd.validate_lease_request(named)
        self.assertEqual(cleaned["pericope_id"], "ephesians.p02")
        store = crowd.empty_store()
        store["pericopes"]["ephesians.p02"] = {
            "accepted": [],
            "dedup_keys": [],
            "queue_state": "open_for_crowd",
        }
        store["open_pericopes"] = ["ephesians.p02"]
        leased = crowd.process_comment(
            store,
            fenced(named),
            "volunteer",
            "ephesians.p02",
            now=NOW,
            config=self.config,
        )
        self.assertEqual(leased["lease"]["pericope_id"], "ephesians.p02")

    def test_bootstrap_issue_rejects_a_named_lease(self):
        store = live_store()
        issue = {
            "number": 20,
            "user": {"login": "github-actions[bot]", "type": "Bot"},
            "labels": [{"name": "crowd-bootstrap"}],
        }
        named = load_json("valid_lease.json")
        named["protocol_version"] = "1.3.0"
        plan = crowd_action.plan_from_event(
            {
                "issue": issue,
                "comment": {
                    "id": 401,
                    "body": fenced(named),
                    "user": {"login": "ann", "id": 11, "type": "User"},
                },
            },
            store,
        )
        self.assertEqual(plan["action"], "reject")
        self.assertIn("pericope_id any", plan["reason"])

    def test_bootstrap_any_lease_is_accepted_by_the_action(self):
        store = live_store()
        issue = {
            "number": 20,
            "user": {"login": "github-actions[bot]", "type": "Bot"},
            "labels": [{"name": "crowd-bootstrap"}],
        }
        plan = crowd_action.plan_from_event(
            {
                "issue": issue,
                "comment": {
                    "id": 402,
                    "body": fenced(any_lease("model-z", "req-z")),
                    "user": {"login": "zoe", "id": 44, "type": "User"},
                },
            },
            store,
        )
        self.assertEqual(plan["action"], "lease")
        self.assertTrue(plan["assigned_from_any"])
        self.assertEqual(plan["pericope_id"], plan["lease"]["pericope_id"])
        self.assertNotEqual(plan["pericope_id"], "any")


if __name__ == "__main__":
    unittest.main()
