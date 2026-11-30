from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import agency_learning as learning
from scripts import project_workflow as wf
from test_project_workflow import state, TODAY


def lesson(classification="owner-preference", visibility="owner"):
    return {"id": "observed", "classification": classification, "visibility": visibility, "topics": ["visual"],
            "industries": ["all"], "summary": "Prefer understated typography when appropriate", "cause": "Explicit feedback",
            "conditions": "When compatible with the actual client brand", "limitations": "One preference, not a universal rule",
            "evidence": ["private/feedback.md"], "action": {"target": "private preference index", "status": "private-recorded"}}


def review(items):
    return {"event": "completion", "summary": "Fictional controlled evaluation", "no_reusable_lesson": not items,
            "checklist": {k: "Reviewed; fixture scope" for k in ("state", "feedback", "technical", "design", "mistakes", "validation", "research", "privacy", "pending_proposals")},
            "lessons": items}


class LearningTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.workspace = self.base / "client"
        self.workspace.mkdir()
        self.state = state()

    def test_valid_public_index_and_targeted_retrieval(self):
        entries = learning.load_index()
        self.assertEqual(learning.validate_index(entries), [])
        selected = learning.select(entries, "excavation", ["form", "technical"])
        self.assertIn("estimate-form-proven-path", {x["id"] for x in selected})
        self.assertEqual(learning.select(entries, "florist", ["unrelated"]), [])
        self.assertNotIn("noinvented-trade-claims", {x["id"] for x in learning.select(entries, "florist", ["content", "seo"])})

    def test_privacy_and_subjective_feedback(self):
        owner = lesson()
        self.assertEqual(learning.validate_lesson(owner), [])
        self.assertTrue(learning.validate_lesson(owner, public=True))
        disguised = {**owner, "visibility": "agency"}
        self.assertTrue(learning.validate_lesson(disguised))
        client = lesson("company-requirement", "project")
        self.assertEqual(learning.select([client], "excavation", ["visual"]), [])

    def test_closeout_and_private_preference_reuse(self):
        self.state["learning"]["events"] = [{"id": "meaningful", "type": "consequential-feedback"}]
        result = learning.closeout(self.state, self.workspace, review([lesson()]))
        self.assertEqual(result["title"], "How Our Agency Improved")
        self.assertTrue((self.workspace / ".agency/learning-report.json").is_file())
        restored = wf.read(self.workspace)
        self.assertEqual(restored["learning"]["closeout"]["lesson_ids"], ["observed"])
        self.assertIn("meaningful", restored["learning"]["reviewed_event_ids"])
        other = self.base / "other-client"
        other.mkdir()
        self.assertEqual(learning.select(learning.read_owner(other), "excavation", ["visual"])[0]["id"], "observed")
        self.assertEqual(learning.read_owner(other)[0]["visibility"], "owner")

    def test_no_new_lesson_and_complete_checklist(self):
        result = learning.closeout(self.state, self.workspace, review([]))
        self.assertTrue(result["no_reusable_lesson"])
        invalid = review([])
        invalid["checklist"].pop("privacy")
        with self.assertRaises(ValueError):
            learning.closeout(self.state, self.workspace, invalid)

    def test_core_change_requires_approval_reference_and_regression_evidence(self):
        candidate = lesson("mistake-prevention", "agency")
        candidate["action"] = {"target": "workflows/project-plan.json", "status": "verified", "validation": ["tests/test_project_workflow.py"]}
        self.assertTrue(learning.validate_lesson(candidate))
        candidate["action"].update(change_ref="feature branch test commit", approval_ref="draft PR for review")
        self.assertEqual(learning.validate_lesson(candidate), [])
        candidate["action"] = {"target": "workflows/project-plan.json", "status": "proposed"}
        result = learning.closeout(self.state, self.workspace, review([candidate]))
        self.assertEqual(result["agency_actions"][0]["status"], "proposed")
        self.assertEqual(self.state["learning"]["closeout"]["pending"], ["observed"])

    def test_minor_revision_skips_closeout_until_event(self):
        p = wf.make_plan(self.state, self.workspace, task="revision", category="image", today=TODAY)
        self.assertNotIn("closeout", [x["stage"] for x in p["steps"]])
        self.state["learning"]["events"] = [{"id": "bug", "type": "significant-problem"}]
        p = wf.make_plan(self.state, self.workspace, task="revision", category="image", today=TODAY)
        self.assertIn("closeout", [x["stage"] for x in p["steps"]])


if __name__ == "__main__":
    unittest.main()
