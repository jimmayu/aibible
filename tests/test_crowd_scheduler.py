import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import crowd_consensus as consensus  # noqa: E402
import crowd_scheduler as scheduler  # noqa: E402
import validate_crowd_critique as crowd  # noqa: E402
from crowd_config import load_config  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures" / "crowd"


def load_json(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def critique_comment(
    lease_id: str,
    rendering: str,
    model: str,
    verse_ref: str = "Ephesians 1:4",
    category: str = "fidelity",
    explanation: str | None = None,
) -> str:
    payload = load_json("valid_critique.json")
    payload["lease_id"] = lease_id
    payload["proposed_rendering"] = rendering
    payload["verse_ref"] = verse_ref
    payload["issue_category"] = category
    payload["agent"]["model"] = model
    payload["explanation"] = explanation or (
        "The aorist middle verb marks God's choice of the saints in Christ."
    )
    return "```json\n" + json.dumps(payload) + "\n```"


def lease_and_submit(
    store,
    login,
    rendering,
    model,
    now,
    config,
    verse_ref: str = "Ephesians 1:4",
    github_id=None,
    category: str = "fidelity",
    explanation: str | None = None,
):
    lease_payload = load_json("valid_lease.json")
    lease_payload["agent"]["model"] = model
    leased = crowd.process_comment(
        store,
        "```json\n" + json.dumps(lease_payload) + "\n```",
        login,
        "ephesians.p02",
        now=now,
        config=config,
        github_id=github_id,
    )
    return crowd.process_comment(
        store,
        critique_comment(
            leased["lease"]["lease_id"],
            rendering,
            model,
            verse_ref=verse_ref,
            category=category,
            explanation=explanation,
        ),
        login,
        "ephesians.p02",
        now=now,
        config=config,
        github_id=github_id,
    )


def cover_passage(store, now, config):
    rendering = {
        3: "blessed be the God and Father of our Lord Jesus Christ",
        4: "just as he chose us in him before the foundation of the world",
        5: "having predestined us for adoption as sons through Jesus Christ",
        6: "to the praise of the glory of his grace which he freely gave",
        7: "in him we have redemption through his blood the forgiveness",
        8: "which he made to abound toward us in all wisdom and prudence",
        9: "having made known to us the mystery of his will",
        10: "for an administration of the fullness of the times",
        11: "in him we also were made a heritage having been predestined",
        12: "that we should be to the praise of his glory",
    }
    assignments = {
        "a1": ([3, 4, 5], "model-a"),
        "a2": ([4, 6, 7], "model-b"),
        "a3": ([5, 8, 9], "model-c"),
        "a4": ([10, 11, 12], "model-a"),
    }
    for login, (verses, model) in assignments.items():
        for verse in verses:
            lease_and_submit(
                store,
                login,
                rendering[verse],
                model,
                now,
                config,
                verse_ref=f"Ephesians 1:{verse}",
            )


class CrowdSchedulerTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config()
        self.now = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)

    def test_config_loads_tunable_thresholds(self):
        self.assertEqual(self.config["lease_hours"], 24)
        self.assertGreaterEqual(self.config["consensus_ready_score"], 0.7)
        self.assertEqual(self.config["min_distinct_models"], 2)
        self.assertEqual(self.config["min_independent_submitters"], 3)
        self.assertEqual(self.config["submitter_critiques_per_passage"], 3)
        self.assertEqual(self.config["trusted_concurrent_leases"], 4)
        self.assertEqual(self.config["trusted_submitters"][0]["github_id"], 252458578)

    def test_scheduler_expires_leases(self):
        store = crowd.empty_store()
        crowd.process_comment(
            store,
            "```json\n" + json.dumps(load_json("valid_lease.json")) + "\n```",
            "volunteer",
            "ephesians.p02",
            now=self.now,
            config=self.config,
        )
        later = self.now + timedelta(hours=25)
        report = scheduler.run_schedule(store, self.config, now=later)
        self.assertEqual(store["leases"][0]["status"], "expired")
        self.assertEqual(report["sets_approved"], False)
        self.assertEqual(report["model_calls"], 0)

    def test_rate_limit_blocks_fourth_lease(self):
        store = crowd.empty_store()
        lease_comment = "```json\n" + json.dumps(load_json("valid_lease.json")) + "\n```"
        for _ in range(3):
            crowd.process_comment(
                store,
                lease_comment,
                "volunteer",
                "ephesians.p02",
                now=self.now,
                config=self.config,
            )
            store["leases"][-1]["status"] = "expired"
        with self.assertRaises(crowd.ValidationError):
            crowd.process_comment(
                store,
                lease_comment,
                "volunteer",
                "ephesians.p02",
                now=self.now,
                config=self.config,
            )

    def test_consensus_ready_queues_revision_not_approved(self):
        store = crowd.empty_store()
        cover_passage(store, self.now, self.config)
        report = scheduler.run_schedule(store, self.config, now=self.now)
        bucket = store["pericopes"]["ephesians.p02"]
        self.assertEqual(bucket["queue_state"], "needs_maintainer_revision")
        self.assertIn("ephesians.p02", report["revision_queue"])
        self.assertNotEqual(bucket["queue_state"], "approved")
        self.assertFalse(report["sets_approved"])
        consensus = store["consensus"]["ephesians.p02"]
        self.assertGreaterEqual(consensus["coverage"], 0.75)
        self.assertGreaterEqual(consensus["score"], 0.7)
        self.assertTrue(consensus["ready"])

    def test_same_model_weight_and_outlier_are_recorded(self):
        store = crowd.empty_store()
        majority = "just as he chose us in him before the foundation of the world"
        lease_and_submit(store, "a1", majority, "model-a", self.now, self.config)
        lease_and_submit(store, "a2", majority, "model-a", self.now, self.config)
        lease_and_submit(
            store,
            "a3",
            "completely unrelated wording about a different idea",
            "model-b",
            self.now,
            self.config,
        )
        scored = consensus.score_pericope(
            "ephesians.p02", store["pericopes"]["ephesians.p02"], store, self.config
        )
        self.assertTrue(scored["verses"][0]["outlier_keys"])
        self.assertLess(scored["score"], 1.0)

    def test_cap_without_consensus_goes_to_human_queue(self):
        store = crowd.empty_store()
        config = dict(self.config)
        config["pericope_critique_cap"] = 3
        config["min_critiques_for_consensus"] = 3
        lease_and_submit(store, "a1", "rendering one for this verse", "model-a", self.now, config)
        lease_and_submit(store, "a2", "rendering two for this verse", "model-b", self.now, config)
        lease_and_submit(store, "a3", "rendering three for this verse", "model-c", self.now, config)
        scheduler.run_schedule(store, config, now=self.now)
        self.assertEqual(
            store["pericopes"]["ephesians.p02"]["queue_state"], "needs_human_review"
        )
        self.assertIn("ephesians.p02", store["human_queue"])

    def test_human_decision_updates_reputation_only(self):
        store = crowd.empty_store()
        rendering = "just as he chose us in him before the foundation of the world"
        lease_and_submit(store, "a1", rendering, "model-a", self.now, self.config)
        result = consensus.record_human_decision(
            store, "Ephesians 1:4", rendering, self.config
        )
        self.assertFalse(result["review_status_changed"])
        self.assertGreater(store["reputation"]["a1"]["score"], 0.5)

    def test_revision_artifact_moves_to_human_queue(self):
        store = crowd.empty_store()
        cover_passage(store, self.now, self.config)
        scheduler.run_schedule(store, self.config, now=self.now)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data" / "revisions").mkdir(parents=True)
            (root / "data" / "revisions" / "ephesians.p02.json").write_text(
                "{}\n", encoding="utf-8"
            )
            scheduler.run_schedule(store, self.config, now=self.now, root=root)
        self.assertEqual(
            store["pericopes"]["ephesians.p02"]["queue_state"], "needs_human_review"
        )

    def test_next_issues_open_when_segmentation_and_drafts_exist(self):
        store = crowd.empty_store()
        planned = scheduler.plan_next_issues(store, self.config, root=ROOT)
        self.assertEqual(len(planned), self.config["max_open_crowd_pericopes"])
        self.assertEqual(planned[0]["pericope_id"], "ephesians.p01")

    def test_next_issues_wait_when_segmentation_is_missing(self):
        store = crowd.empty_store()
        with tempfile.TemporaryDirectory() as tmp:
            planned = scheduler.plan_next_issues(store, self.config, root=Path(tmp))
        self.assertEqual(planned, [])


if __name__ == "__main__":
    unittest.main()
