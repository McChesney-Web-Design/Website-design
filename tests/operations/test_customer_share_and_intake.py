"""Regression tests for exact release evidence and maintenance agreement intake."""

import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from operations import customer_share, maintenance_intake, ops, stage_outreach
from scripts import maintenance_handoff, project_completion, project_workflow as project, revision_scope

BEFORE = b"""<!doctype html><html lang="en"><head><title>Fictional Demo</title>
<meta name="robots" content="noindex,nofollow"></head><body><h1>Fictional Garden</h1></body></html>"""
FAKE_WORKER = "https://fictional-garden.agency.workers.dev/"


class CustShareTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name)
        self.state = project.new_state("Fixture", "fixture", "new", "", "garden", "fictional", "new", None, "starter")
        (self.workspace / "dist").mkdir()
        (self.workspace / "dist/index.html").write_bytes(BEFORE)
        self.state["implementation"]["output_dir"] = "dist"
        self.state["preview"] = {"cloud": {"url": FAKE_WORKER, "repository": "agency/fixture-website",
                                           "repository_id": "repo-1", "worker_id": "worker-1", "deployment_id": "deploy-1",
                                           "commit": "a" * 40}}
        self.state["stages"]["build"] = {"output_hash": "b" * 64,
                                         "artifacts": {"dist": project.hash_artifact(self.workspace, "dist")}}
        self.state["seo"]["pages"] = [{"route": "/", "title": "Fictional Demo"}]
        cloud = self.state["preview"]["cloud"]
        self.review = {**{k: cloud[k] for k in ("repository_id", "worker_id", "deployment_id", "commit")},
                       "build_hash": "b" * 64, "review_reference": "Private fictional release review",
                       **dict.fromkeys(customer_share.PUBLIC_REVIEW, True)}

    def test_missing_protected_review_and_changed_output_block_plan(self):
        with self.assertRaisesRegex(ValueError, "Protected review is incomplete"):
            customer_share.release_plan(self.workspace, self.state, self.review)
        with patch.object(project, "sales_ready_issues", return_value=[]):
            output = customer_share.release_plan(self.workspace, self.state, self.review)
            self.assertEqual(output["url"], FAKE_WORKER)
            with self.assertRaisesRegex(ValueError, "exact protected release"):
                customer_share.release_plan(self.workspace, self.state, {**self.review, "commit": "c" * 40})
            with self.assertRaisesRegex(ValueError, "public-content review reference"):
                customer_share.release_plan(self.workspace, self.state, {**self.review, "review_reference": ""})
            (self.workspace / "dist/index.html").write_bytes(BEFORE + b"\n")
            with self.assertRaisesRegex(ValueError, "recorded build"):
                customer_share.release_plan(self.workspace, self.state, self.review)

    def test_requires_exact_public_page_bytes_and_renders_no_unapproved_host(self):
        with patch.object(project, "sales_ready_issues", return_value=[]):
            plan = customer_share.release_plan(self.workspace, self.state, self.review)
        self.assertEqual(customer_share.verify_response(plan, 200, "text/html", BEFORE)["identity"]["heading"], "Fictional Garden")
        for status, mime, body in ((302, "text/html", BEFORE), (200, "text/html", b"Login"), (200, "text/plain", BEFORE)):
            with self.subTest(status=status, mime=mime), self.assertRaises(ValueError):
                customer_share.verify_response(plan, status, mime, body)
        for invalid in ("http://127.0.0.1:8000/", "https://version.worker.account.workers.dev/",
                        "https://worker.account.workers.dev/login", "https://worker.account.workers.dev/?token=test"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                customer_share.stable_url(invalid)
        with patch.object(customer_share, "verify_http") as probe:
            with self.assertRaisesRegex(ValueError, "explicit approval"):
                customer_share.verify_release(plan, {}, {}, self.workspace, self.workspace / "output")
            probe.assert_not_called()

    def test_standing_approval_binds_exact_plan_and_respects_private_scope(self):
        with patch.object(project, "sales_ready_issues", return_value=[]):
            plan = customer_share.release_plan(self.workspace, self.state, self.review)
            with self.assertRaisesRegex(ValueError, "standing approval"):
                customer_share.standing_approval_record(plan, self.state)
            self.state["project"]["purpose"] = "presales"
            self.state["scope"].update(customer_share_requested=True, agency_owner_build_request={
                "project_id": "fixture", "evidence": "Dan directed this public demo", "public_preview_approved": True})
            approval = customer_share.standing_approval_record(plan, self.state)
            self.assertTrue(ops.approval(plan, approval))
            with self.assertRaisesRegex(ValueError, "exact plan"):
                ops.approval({**plan, "commit": "d" * 40}, approval)
            self.state["scope"]["internal_only"] = True
            with self.assertRaisesRegex(ValueError, "opts out"):
                customer_share.release_plan(self.workspace, self.state, self.review)

    def test_recorded_proof_fails_if_capture_or_release_changes(self):
        directory = self.workspace / ".agency" / "share"
        directory.mkdir(parents=True)
        captures = []
        for name, width, height in (("desktop.png", 1440, 900), ("mobile.png", 390, 844)):
            local = directory / name
            local.write_bytes(name.encode())
            captures.append({"file": name, "width": width, "height": height, "sha256": project.hash_file(local)})
        proof = directory / "verification.json"
        proof.write_text(json.dumps({"mode": "live-verification", "customer_share_ready": True,
                                     "project_id": "fixture", "build_hash": "b" * 64, "url": FAKE_WORKER,
                                     "commit": "a" * 40, "worker_id": "worker-1", "deployment_id": "deploy-1",
                                     "http": {"status": 200},
                                     "browser": {"mode": "live-signed-out", "verified": True, "url": FAKE_WORKER,
                                                 "screenshots": captures}}))
        self.state["customer_share"] = {"evidence": ".agency/share/verification.json", "evidence_sha256": project.hash_file(proof)}
        self.assertEqual(customer_share.recorded_share(self.workspace, self.state)["url"], FAKE_WORKER)
        self.state["preview"]["cloud"]["deployment_id"] = "deploy-2"
        self.assertIsNone(customer_share.recorded_share(self.workspace, self.state))
        self.state["preview"]["cloud"]["deployment_id"] = "deploy-1"
        (directory / "mobile.png").write_bytes(b"changed")
        self.assertIsNone(customer_share.recorded_share(self.workspace, self.state))


class CareIntakeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.registry = Path(temp.name) / "registry.json"
        ops.write(self.registry, {"version": 1, "fixture_registry": True, "clients": []})
        state = project.new_state("Fixture", "fixture", "new", "", "landscaping", "fictional", "new", None, "starter")
        self.handoff = maintenance_handoff.build_manifest(state, {
            "customer_id": "fixture-client", "repository": "https://github.com/McChesney-Web-Design/fixture-site",
            "maintenance_subscription": "business", "subscription_verified": True,
            "production_origin": "https://fixture.example", "worker_project_id": "fixture-worker", "deployment_id": "simulated",
            "deployed_commit": "d" * 40, "launch_date": "2026-12-03", "framework": "static",
            "build_command": "fixture build", "test_command": "fixture check",
            "configuration": {"form": "disabled", "analytics": "none", "seo": "fictional"},
            "paths": {"content": ".agency/site.json", "media": "assets", "seo": ".agency/project.json", "recovery": "docs/recovery"},
            "resources": [], "allowed_changes": ["images"], "requires_approval": ["deployment"], "limitations": ["Fictional"],
        }, fixture=True)
        self.input = {"project_id": "fixture", "customer_id": "fixture-client", "handoff_sha256": ops.digest(self.handoff),
                      "cloudflare_account_id": "a" * 32, "monitor_paths": ["/"], "subscription_verified": True,
                      "subscription_reference": "fictional approved agreement", "receiver_authorized": True,
                      "account_ownership_verified": True}

    def approved(self, plan):
        return {"approved": True, "approved_by": "Fictional agency owner", "plan_sha256": ops.digest(plan),
                "expires_at": (ops.now() + dt.timedelta(hours=1)).isoformat()}

    def test_binds_atomic_intake_to_exact_approval_and_changes_once(self):
        plan = maintenance_intake.intake_plan(ops.read(self.registry), self.handoff, self.input, fixture=True)
        self.assertEqual(plan["terms"]["included_minutes"], 90)
        self.assertEqual(plan["terms"]["monthly_price_usd"], 79)
        with self.assertRaises(ValueError):
            maintenance_intake.apply_to_registry(self.registry, self.handoff, self.input, {}, fixture=True)
        self.assertEqual(ops.read(self.registry)["clients"], [])
        outcome = maintenance_intake.apply_to_registry(self.registry, self.handoff, self.input, self.approved(plan), fixture=True)
        self.assertTrue(outcome["changed"])
        retry = maintenance_intake.apply_to_registry(self.registry, self.handoff, self.input, {}, fixture=True)
        self.assertFalse(retry["changed"])
        client = ops.read(self.registry)["clients"][0]
        self.assertEqual(client["status"], "onboarding")
        self.assertEqual(ops.allowance(client, [], "2026-12")["included"], 90)
        defect = {"client": client["id"], "date": "2026-12-03", "category": "agency-defect", "minutes": 20}
        self.assertEqual(ops.allowance(client, [defect], "2026-12")["remaining"], 90)
        self.assertEqual(ops.allowance({**client, "plan": "essential", "plan_version": 1}, [], "2026-12")["included"], 0)

    def test_blocks_collision_and_prevents_fixture_from_entering_live_registry(self):
        registry = ops.read(self.registry)
        with self.assertRaisesRegex(ValueError, "explicit fixture"):
            maintenance_intake.intake_plan(registry, self.handoff, self.input)
        with self.assertRaisesRegex(ValueError, "handoff digest"):
            maintenance_intake.intake_plan(registry, self.handoff, {**self.input, "handoff_sha256": "x"}, True)
        original = maintenance_intake.intake_plan(registry, self.handoff, self.input, True)["client"]
        registry["clients"].append({**original, "id": "other-customer"})
        with self.assertRaisesRegex(ValueError, "duplicate domain"):
            maintenance_intake.intake_plan(registry, self.handoff, self.input, True)


class RevisionAndReportTests(unittest.TestCase):
    def test_customer_round_counts_once_and_defects_never_consume_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "scope.md").write_text("Fictional owner-approved scope")
            state = project.new_state("Fixture", "fixture", "new", "", "landscaping", "fictional", "new", None, "starter")
            write = lambda alias, kind, status: revision_scope.record(state, folder, alias, kind, status, alias, ("scope.md",))
            self.assertEqual(write("same-round", "customer-round", "accepted")["used_rounds"], 1)
            self.assertEqual(write("same-round", "customer-round", "completed")["used_rounds"], 1)
            self.assertEqual(write("defect", "agency-defect", "accepted")["used_rounds"], 1)
            self.assertEqual(write("second", "customer-round", "accepted")["used_rounds"], 2)
            with self.assertRaisesRegex(ValueError, "Included revision rounds"):
                write("third", "customer-round", "accepted")
            report = project_completion.report(folder, state)
            self.assertEqual(report["revisions_used"], 2)
            self.assertFalse(report["sales_ready"])
            self.assertIsNone(report["customer_share_url"])
            self.assertIsNone(report["approved_proposal_price_usd"])
            self.assertIn("Unverified", project_completion.markdown(report))

    def test_outreach_handoff_needs_exact_destination_and_never_invents_a_recipient(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            state = project.new_state("Fixture", "fixture", "new", "", "landscaping", "presales", "new", None, "starter")
            state["scope"]["outreach_requested"] = True
            state["sources"] = [{"id": "fixture", "reference": "Fixture only", "reviewed_on": "2026-12-03"}]
            state["facts"] = [{"id": "email", "field": "contact.email", "value": "fixture@example.invalid",
                               "status": "verified", "source_ids": ["fixture"]}]
            release = {"commit": "a" * 40, "url": FAKE_WORKER, "deployment_id": "fixture-release"}
            record = dict(release, recipient_fact="email", recipient_verified=True, claims_reviewed=True,
                          sender_and_opt_out_reviewed=True, review_reference="Fixture review", plain_link_fallback=True)
            template = {"to": "fixture@example.invalid", "subject": "Fictional example", "body": "Review " + FAKE_WORKER,
                        "html_body": f'<p><a href="{FAKE_WORKER}">Open site</a></p>'}
            file = folder / "draft.json"
            ops.write(file, template)
            with patch.object(stage_outreach, "recorded_share", return_value=release):
                result = stage_outreach.check(folder, state, "draft.json", record)
                self.assertEqual(result["banner_mode"], "plain-link")
                self.assertNotIn("gmail_url", result)
                with self.assertRaisesRegex(ValueError, "actual prior conversation"):
                    stage_outreach.check(folder, state, "draft.json", {**record, "message_kind": "follow-up"})
                ops.write(file, {**template, "to": "somebody-else@example.invalid"})
                with self.assertRaisesRegex(ValueError, "differs from the verified recipient"):
                    stage_outreach.check(folder, state, "draft.json", record)
                ops.write(file, {**template, "html_body": f'<a href="{FAKE_WORKER}"><img src="x" alt="Site"></a>'})
                with self.assertRaisesRegex(ValueError, "must include"):
                    stage_outreach.check(folder, state, "draft.json", record)


if __name__ == "__main__":
    unittest.main()
