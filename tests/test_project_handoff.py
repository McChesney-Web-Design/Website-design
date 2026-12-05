import datetime as dt
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import project_completion, project_handoff as handoff, project_workflow as project

NOW = dt.datetime(2026, 12, 4, 16, tzinfo=dt.timezone.utc)


def observed(name, capabilities, *, cost=True, expires=None, kind="local"):
    return {"name": name, "kind": kind,
            "observed_at": (NOW - dt.timedelta(hours=2)).isoformat(),
            "valid_until": (expires or NOW + dt.timedelta(hours=1)).isoformat(),
            "verified_capabilities": capabilities, "zero_additional_spend_verified": cost,
            "evidence_reference": "Private fictional host observation"}


class HandoffTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name).resolve()
        self.state = project.new_state("Fixture", "fixture", "new", "", "landscaping", "fictional", "new", None, "starter")

    def test_preserves_completed_evidence_and_avoids_expired_or_unverified_spend(self):
        path = self.workspace / "brief.md"
        path.write_text("Fictional project brief", encoding="utf-8")
        project.record_stage(self.state, self.workspace, "intake", extras=("brief.md",), today=NOW.date())
        needs = ["private_project_read", "private_project_write", "authorized_source_research"]
        runtimes = {"version": 1, "project_id": "fixture", "runtimes": [
            observed("Expired host", needs, expires=NOW - dt.timedelta(hours=1)),
            observed("Spend not checked", needs, cost=False),
            observed("Verified research", needs, kind="work"),
        ]}
        result = handoff.manifest(self.workspace, self.state, runtimes, NOW)
        self.assertEqual(result["next_stage"], "research")
        self.assertEqual(result["completed"], [{"stage": "intake", "artifacts": {"brief.md": project.hash_file(path)}}])
        options = result["remaining"][0]["observed_runtime_options"]
        self.assertIn("authorized_source_research", options[0]["missing"])
        self.assertIn("zero-additional-spend verification", options[1]["missing"])
        self.assertEqual(result["remaining"][0]["recommended_runtime"]["name"], "Verified research")
        self.assertFalse(result["external_actions_authorized_by_this_report"])
        path.write_text("Changed", encoding="utf-8")
        rerun = handoff.manifest(self.workspace, self.state, runtimes, NOW)
        self.assertEqual(rerun["next_stage"], "intake")
        self.assertNotIn("intake", {item["stage"] for item in rerun["completed"]})

    def test_read_only_git_source_uses_exact_commit_and_sanitizes_remote(self):
        env = ["git", "-C", str(self.workspace)]
        subprocess.run([*env, "init", "-q", "-b", "review"], check=True)
        subprocess.run([*env, "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                        "commit", "--allow-empty", "-qm", "Seed fixture"], check=True)
        subprocess.run([*env, "remote", "add", "origin",
                        "https://synthetic-user:synthetic-value@github.com/owner/fixture.git"], check=True)
        result = handoff.manifest(self.workspace, self.state, now=NOW)["source"]
        self.assertEqual(result["branch"], "review")
        self.assertEqual(result["repository"], "https://github.com/owner/fixture")
        self.assertEqual(result["commit"], subprocess.check_output([*env, "rev-parse", "HEAD"], text=True).strip())
        self.assertFalse(result["tracked_changes"])
        self.assertNotIn("synthetic", str(result))
        project.save(self.workspace, self.state)
        local = handoff.manifest(self.workspace, self.state, now=NOW)
        self.assertFalse(local["source"]["ledger_matches_commit"])
        self.assertIn("Transfer the current ledger", handoff.markdown(local))
        subprocess.run([*env, "add", "--", project.STATE], check=True)
        subprocess.run([*env, "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                        "commit", "-qm", "Save private fixture ledger"], check=True)
        self.assertTrue(handoff.manifest(self.workspace, self.state, now=NOW)["source"]["ledger_matches_commit"])

    def test_no_outreach_routing_before_verified_preview_and_reviewed_draft(self):
        self.state["scope"]["outreach_requested"] = True
        runtimes = {"version": 1, "project_id": "fixture", "runtimes": [
            observed("Draft connector", ["private_project_read", "gmail_draft"], kind="chat"),
        ]}
        result = handoff.manifest(self.workspace, self.state, runtimes, NOW)
        self.assertIsNone(result["draft_handoff"]["runtime"])
        self.assertIn("blocked", result["draft_handoff"]["status"])
        self.assertNotIn("Draft connector", handoff.markdown(result))

    def test_preview_opt_out_preserves_the_project_block_even_with_a_capable_host(self):
        self.state["scope"]["preview_opt_out"] = True
        host = observed("Private builder", ["private_project_read", "private_project_write", "browser",
                                           "terminal", "provider_access"])
        result = handoff.manifest(self.workspace, self.state, {"version": 1, "project_id": "fixture", "runtimes": [host]}, NOW)
        case = next(row for row in result["remaining"] if row["stage"] == "preview")
        self.assertEqual(case["action"], "blocked")
        self.assertIsNone(case["recommended_runtime"])
        self.assertIn("opted out", case["why"])

    def test_rejects_capability_evidence_borrowed_from_another_project(self):
        with self.assertRaisesRegex(ValueError, "current private project"):
            handoff.manifest(self.workspace, self.state, {"version": 1, "project_id": "different", "runtimes": []}, NOW)

    def test_continuation_keeps_a_targeted_revision_on_its_existing_route(self):
        self.state["task"] = "revision"
        self.state["routes"] = [{"path": "/", "decision": "preserve", "files": ["site/index.html"]},
                                {"path": "/services/", "decision": "preserve", "files": ["site/services/index.html"]}]
        self.state["active_revision"] = {"id": "fixture-change", "category": "typography",
                                         "changed": ["site/index.html"], "routes": ["/"]}
        result = handoff.manifest(self.workspace, self.state, now=NOW)
        self.assertEqual(result["revision_scope"], {"affected_routes": ["/"], "changed_paths": ["site/index.html"]})
        self.assertNotIn("research", {row["stage"] for row in result["remaining"]})
        self.assertIn("Changed paths: site/index.html.", handoff.markdown(result))

    def test_launch_handoff_withholds_build_proof_until_changed_output_is_restored(self):
        site = self.workspace / "site"
        site.mkdir()
        homepage = site / "index.html"
        original = "<h1>Reviewed fixture</h1>"
        homepage.write_text(original, encoding="utf-8")
        (self.workspace / "source.txt").write_text("Fixture source", encoding="utf-8")
        evidence = self.workspace / "evidence"
        evidence.mkdir()
        (evidence / "qa-report.json").write_text("{}", encoding="utf-8")
        (evidence / "preview.json").write_text("{}", encoding="utf-8")
        self.state["implementation"].update(output_dir="site", source_files=["source.txt"], routes=["/"])
        self.state["resource_reuse"]["review"] = {"access": "private-unavailable", "features": [], "reason": "Fictional"}
        for gate in ("links", "navigation", "functionality"):
            self.state["qa"]["gates"][gate] = {"status": "pass", "evidence": ["evidence/qa-report.json"]}
        self.state["qa"]["dimensions"]["mobile_accessibility"] = {"points": 1, "kind": "judgment", "evidence": ["evidence/qa-report.json"]}
        self.state["preview"].update(method="authenticated", review_status="approved")
        project.record_stage(self.state, self.workspace, "build", today=NOW.date())
        project.record_stage(self.state, self.workspace, "qa", today=NOW.date())
        project.record_stage(self.state, self.workspace, "preview", extras=("evidence/preview.json",), today=NOW.date())
        self.state["task"] = "launch"
        self.state["scope"]["outreach_requested"] = True
        checked_share = {"url": "https://fixture.example/", "commit": "a" * 40, "deployment_id": "fictional"}
        with patch.object(handoff, "recorded_share", return_value=checked_share) as probe, patch(
                "scripts.project_completion.outreach_status", return_value={"status": "verified Gmail draft"}) as draft:
            original_result = handoff.manifest(self.workspace, self.state, now=NOW)
            self.assertEqual(original_result["current_qa_gates"]["links"], "pass")
            self.assertEqual(original_result["verified_customer_share"], checked_share)
            self.assertEqual(project_completion.report(self.workspace, self.state)["qa"]["desktop"], "passed")
            probe.reset_mock()
            draft.reset_mock()
            homepage.write_text("<h1>Edited outside the prepared release</h1>", encoding="utf-8")
            changed = handoff.manifest(self.workspace, self.state, now=NOW)
            self.assertEqual(changed["current_qa_gates"], {})
            self.assertIsNone(changed["verified_customer_share"])
            self.assertFalse({"build", "qa", "preview"} & {row["stage"] for row in changed["completed"]})
            self.assertIn("output or evidence changed", changed["build_recovery"])
            probe.assert_not_called()
            draft.assert_not_called()
            self.assertEqual(project_completion.report(self.workspace, self.state)["qa"]["desktop"], "unverified")
            homepage.write_text(original, encoding="utf-8")
            self.assertEqual(handoff.manifest(self.workspace, self.state, now=NOW), original_result)


if __name__ == "__main__":
    unittest.main()
