import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from mabt.ingest import ingest_book, load_normalized  # noqa: E402
from mabt.segment import validate_segmentation  # noqa: E402

import crowd_draft  # noqa: E402
import crowd_tasks as tasks  # noqa: E402
import validate_crowd_critique as crowd  # noqa: E402
from account_eligibility import account_may_count  # noqa: E402
from audit_log import (  # noqa: E402
    append_event,
    credit_from_events,
    genesis_event,
    history_from_events,
    verify_events,
)
from charter_guard import CharterError, assert_workflow_write  # noqa: E402
from crowd_config import load_config  # noqa: E402
from governance_config import load_governance  # noqa: E402

NOW = datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc)
TRUSTED_ID = 252458578


def source_words(verse_ref: str) -> list[str]:
    source = load_normalized("philippians")
    for verse in source["verses"]:
        if verse["published_ref"] == verse_ref:
            return [token["surface"] for token in verse["tokens"][:2]]
    raise AssertionError(verse_ref)


def draft_payload(pericope_id: str, texts: dict[str, str], model: str, lease_id: str) -> dict:
    verses = []
    for ref, text in texts.items():
        verses.append(
            {
                "verse_ref": ref,
                "draft_text": text,
                "italics": [],
                "footnotes": [],
                "source_words": source_words(ref),
            }
        )
    return {
        "schema_version": "1.0.0",
        "kind": "crowd_draft",
        "protocol_version": "1.4.0",
        "pericope_id": pericope_id,
        "lease_id": lease_id,
        "verses": verses,
        "agent": {
            "tool": "test-agent",
            "model": model,
            "model_version": "1",
            "model_self_reported": True,
        },
        "spec_clause": "docs/TRANSLATION_SPEC.md translation philosophy",
    }


class GovernancePilotTests(unittest.TestCase):
    def test_philippians_ingest_and_segmentation(self):
        generated = ingest_book("philippians")
        checked_in = load_normalized("philippians")
        self.assertEqual(generated, checked_in)
        self.assertEqual(generated["verse_count"], 104)
        self.assertEqual(generated["verses"][0]["published_ref"], "Philippians 1:1")
        plan = validate_segmentation("philippians")
        self.assertEqual(len(plan["pericopes"]), 11)
        self.assertEqual(plan["pericopes"][-1]["end"], "4:23")
        self.assertFalse((ROOT / "data" / "bible" / "philippians.json").exists())

    def test_live_critique_store_still_loads(self):
        path = ROOT / "tests" / "fixtures" / "crowd" / "live_store_1_1_0.json"
        store = crowd.migrate_store(json.loads(path.read_text(encoding="utf-8")))
        accepted = sum(len(bucket.get("accepted") or []) for bucket in store["pericopes"].values())
        self.assertEqual(accepted, 4)
        self.assertEqual(store.get("drafts"), {})
        self.assertEqual(
            sum(len(bucket.get("accepted") or []) for bucket in store["pericopes"].values()),
            4,
        )

    def test_closing_draft_validates_and_locked_miss_escalates(self):
        texts = {
            "Philippians 4:21": "Greet every saint in Christ Jesus.",
            "Philippians 4:22": "All the saints greet you.",
            "Philippians 4:23": "The grace of the Lord Jesus Christ be with your spirit.",
        }
        cleaned = crowd_draft.validate_draft_submission(
            draft_payload("philippians.p11", texts, "model-a", "LSE-000001")
        )
        self.assertEqual(cleaned["locked_escalations"], [])
        bad = dict(texts)
        payload = draft_payload("philippians.p07", {
            "Philippians 3:1": "Finally, my brothers, rejoice in the Lord.",
            "Philippians 3:2": "Beware of the dogs.",
            "Philippians 3:3": "For we are the circumcision.",
            "Philippians 3:4": "Though I myself have reason for confidence in the flesh also.",
            "Philippians 3:5": "Circumcised the eighth day.",
            "Philippians 3:6": "As to zeal, a persecutor of the church.",
            "Philippians 3:7": "But whatever gain I had, I counted as loss.",
            "Philippians 3:8": "I count everything as loss.",
            "Philippians 3:9": "And be found in him.",
            "Philippians 3:10": "That I may know him.",
            "Philippians 3:11": "That I may attain the resurrection.",
        }, "model-a", "LSE-000002")
        cleaned = crowd_draft.validate_draft_submission(payload)
        missed = {item["verse_ref"] for item in cleaned["locked_escalations"]}
        self.assertIn("Philippians 3:6", missed)
        self.assertIn("Philippians 3:9", missed)
        self.assertTrue(bad)

    def test_agreement_selects_and_disagreement_does_not_merge(self):
        governance = load_governance()
        config = load_config()
        texts = {
            "Philippians 4:21": "Greet every saint in Christ Jesus.",
            "Philippians 4:22": "All the saints greet you.",
            "Philippians 4:23": "The grace of the Lord Jesus Christ be with your spirit.",
        }
        drafts = []
        for login, model in (("ann", "model-a"), ("ben", "model-b"), ("cam", "model-a")):
            draft = crowd_draft.validate_draft_submission(
                draft_payload("philippians.p11", texts, model, "LSE-000001")
            )
            draft["submitter"] = login
            draft["counts_toward_selection"] = True
            drafts.append(draft)
        selected = crowd_draft.select_passage(drafts, governance, config)
        self.assertEqual(selected["status"], "selected")
        self.assertFalse(selected["sets_approved"])
        self.assertIn("not approved", selected["notice"])
        drafts[2]["verses"][0]["draft_text"] = "Greet every saint in Christ Jesus, brothers."
        disagreed = crowd_draft.select_passage(drafts, governance, config)
        self.assertEqual(disagreed["status"], "needs_candidate_critique")
        self.assertTrue(disagreed["disagreements"])
        self.assertFalse(disagreed["sets_approved"])

    def test_public_account_cannot_draft_during_the_pilot(self):
        store = crowd.empty_store()
        store["drafts"]["philippians.p11"] = {
            "accepted": [],
            "queue_state": "open_for_draft",
            "selection": None,
        }
        lease = {
            "schema_version": "1.0.0",
            "kind": "crowd_lease",
            "protocol_version": "1.4.0",
            "pericope_id": "philippians.p11",
            "agent": {
                "tool": "test-agent",
                "model": "model-a",
                "model_version": "1",
                "model_self_reported": True,
            },
        }
        with self.assertRaises(crowd.ValidationError) as raised:
            crowd.process_comment(
                store,
                "```json\n" + json.dumps(lease) + "\n```",
                "outsider",
                "philippians.p11",
                now=NOW,
                github_id=99,
            )
        self.assertIn("trusted team", str(raised.exception))

    def test_audit_chain_credit_and_history(self):
        events = [genesis_event()]
        append_event(
            events,
            {
                "kind": "draft",
                "recorded_at": "2026-12-31T12:00:00Z",
                "account": "jimmayu",
                "model": "model-a",
                "passage": "philippians.p11",
                "verse_ref": "Philippians 4:21",
                "outcome": "accepted",
                "spec_clause": "docs/TRANSLATION_SPEC.md translation philosophy",
                "input_ids": [],
            },
        )
        append_event(
            events,
            {
                "kind": "selection",
                "recorded_at": "2026-12-31T13:00:00Z",
                "account": "scheduler",
                "model": "",
                "passage": "philippians.p11",
                "verse_ref": "Philippians 4:21",
                "outcome": "selected",
                "selected_text": "Greet every saint in Christ Jesus.",
                "spec_clause": "docs/GOVERNANCE_DESIGN.md section 3.4 selection",
                "input_ids": ["EVT-000001"],
                "cites": ["EVT-000001"],
            },
        )
        report = verify_events(events)
        self.assertTrue(report["ok"])
        history = history_from_events(events)
        self.assertEqual(history["verses"][0]["status"], "not_approved")
        self.assertIn("not approved", history["notice"])
        credit = credit_from_events(events)
        self.assertEqual(credit["accounts"][0]["drafts"], 1)
        published = verify_events(
            [json.loads(line) for line in (ROOT / "data" / "audit" / "log.jsonl").read_text().splitlines() if line]
        )
        self.assertEqual(published["events"], 1)

    def test_charter_guard_and_account_age(self):
        assert_workflow_write("data/crowd-critiques/store.json")
        with self.assertRaises(CharterError):
            assert_workflow_write("docs/TRANSLATION_SPEC.md")
        governance = load_governance()
        young = {"created_at": "2026-12-20T00:00:00Z", "public_repos": 2}
        old = {"created_at": "2026-01-01T00:00:00Z", "public_repos": 1}
        self.assertFalse(account_may_count(young, governance, False, NOW))
        self.assertTrue(account_may_count(old, governance, False, NOW))
        self.assertTrue(account_may_count(young, governance, True, NOW))
        self.assertFalse(governance["automatic_approval"])
        self.assertFalse(governance["public_accounts_open"])
        self.assertEqual(governance["model_policy"]["excluded"], [])

    def test_trusted_draft_lease_and_selection_stay_unapproved(self):
        store = crowd.empty_store()
        store["drafts"]["philippians.p11"] = {
            "accepted": [],
            "queue_state": "open_for_draft",
            "selection": None,
        }
        texts = {
            "Philippians 4:21": "Greet every saint in Christ Jesus.",
            "Philippians 4:22": "All the saints greet you.",
            "Philippians 4:23": "The grace of the Lord Jesus Christ be with your spirit.",
        }
        for index, (login, model) in enumerate(
            (("ann", "model-a"), ("ben", "model-b"), ("cam", "model-a")), start=1
        ):
            lease = {
                "schema_version": "1.0.0",
                "kind": "crowd_lease",
                "protocol_version": "1.4.0",
                "pericope_id": "philippians.p11",
                "agent": {
                    "tool": "test-agent",
                    "model": model,
                    "model_version": "1",
                    "model_self_reported": True,
                },
            }
            leased = crowd.process_comment(
                store,
                "```json\n" + json.dumps(lease) + "\n```",
                login,
                "philippians.p11",
                now=NOW,
                github_id=TRUSTED_ID,
            )
            self.assertEqual(leased["lease"]["task_kind"], "draft")
            payload = draft_payload(
                "philippians.p11", texts, model, leased["lease"]["lease_id"]
            )
            accepted = crowd.process_comment(
                store,
                "```json\n" + json.dumps(payload) + "\n```",
                login,
                "philippians.p11",
                now=NOW,
                github_id=TRUSTED_ID,
            )
            self.assertEqual(accepted["action"], "draft")
        from crowd_draft import advance_draft_selection

        moved = advance_draft_selection(store, load_governance(), load_config())
        self.assertIn("philippians.p11", moved)
        selection = store["drafts"]["philippians.p11"]["selection"]
        self.assertEqual(selection["status"], "selected")
        self.assertFalse(selection["sets_approved"])
        self.assertEqual(store["drafts"]["philippians.p11"]["queue_state"], "selected_not_approved")
        self.assertNotIn("philippians.p11", store.get("pericopes") or {})
        self.assertTrue(store.get("pending_audit"))

    def test_index_lists_open_draft_tasks(self):
        store = crowd.empty_store()
        store["drafts"]["philippians.p01"] = {
            "accepted": [],
            "queue_state": "open_for_draft",
            "selection": None,
        }
        index = tasks.build_task_index(store, load_config(), now=NOW)
        kinds = {task["kind"] for task in index["open_tasks"]}
        self.assertIn("draft", kinds)
        draft = next(task for task in index["open_tasks"] if task["kind"] == "draft")
        self.assertEqual(draft["pericope_id"], "philippians.p01")
        self.assertTrue(draft["trusted_only"])


if __name__ == "__main__":
    unittest.main()
