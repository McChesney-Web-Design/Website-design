"""A normal site build includes protected preview by default, with an explicit opt-out."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from scripts import project_workflow as wf


class AutomaticPreviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.workspace = Path(self.tmp.name)
        self.state = wf.new_state("Fictional contractor", "fictional-preview", "existing",
                                  "https://example.com", "hardscaping", "presales", "redesign", None)

    def plan(self, task):
        return {x["stage"]: x for x in wf.make_plan(
            self.state, self.workspace, task=task, today=date(2026, 12, 1))["steps"]}

    def test_redesign_and_demo_default_to_cloudflare_preview(self):
        self.assertFalse(self.state["scope"]["preview_opt_out"])
        for task in ("redesign", "demo"):
            steps = self.plan(task)
            self.assertIn("build", steps)
            self.assertEqual(steps["preview"]["action"], "run")
            self.assertIn("Cloudflare", steps["preview"]["completion"])

    def test_audit_never_triggers_preview(self):
        self.assertNotIn("preview", self.plan("audit"))

    def test_explicit_opt_out_is_persistent_even_with_changed_prerequisites(self):
        self.state["scope"]["preview_opt_out"] = True
        for task in ("redesign", "demo", "revision"):
            self.assertEqual(self.plan(task)["preview"]["action"], "blocked")
            self.assertIn("opted out", self.plan(task)["preview"]["reason"])
        self.state["scope"]["preview_opt_out"] = False
        self.assertEqual(self.plan("demo")["preview"]["action"], "run")


if __name__ == "__main__":
    unittest.main()
