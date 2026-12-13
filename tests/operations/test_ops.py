import copy
from contextlib import ExitStack
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "operations"))
import ops
import release
import static_qa
import render
import inspect_infrastructure
import provision

REGISTRY = ops.read(ROOT / "templates/operations/client-registry.example.json")
CLIENT = REGISTRY["clients"][0]
BEFORE = ops.read(ROOT / "examples/practice-deployment/dns-before.json")
AFTER = ops.read(ROOT / "examples/practice-deployment/dns-after.json")


class OperationsTest(unittest.TestCase):
    def test_registry_and_portfolio(self):
        self.assertEqual(len(ops.validate(REGISTRY)), 1)
        self.assertEqual(ops.portfolio(REGISTRY)["monthly_revenue_usd"], 99)

    def test_wrong_client(self):
        with self.assertRaises(ops.OpsError):
            ops.select(REGISTRY, "practice")

    def test_shared_account(self):
        registry = copy.deepcopy(REGISTRY)
        other = copy.deepcopy(CLIENT)
        other.update(id="other", domain="other.example", repository="example-owner/other")
        registry["clients"].append(other)
        with self.assertRaises(ops.OpsError):
            ops.validate(registry)

    def test_invalid_config(self):
        for key, val in [("domain", "http://example.com"), ("paths", ["//other.example"]), ("plan", "unknown")]:
            with self.subTest(key=key):
                registry = copy.deepcopy(REGISTRY)
                registry["clients"][0][key] = val
                with self.assertRaises(ops.OpsError):
                    ops.validate(registry)
        registry = copy.deepcopy(REGISTRY)
        registry["clients"][0]["operations"]["api_key"] = "mock"
        with self.assertRaises(ops.OpsError):
            ops.validate(registry)

    def test_dns_review(self):
        plan = ops.dns_plan(CLIENT, BEFORE, AFTER)
        self.assertEqual(plan["unchanged_records"], 7)
        self.assertFalse(plan["apply_supported"])
        self.assertTrue(plan["manual_review"])

    def test_protected_record_changes(self):
        for index in (2, 3, 4, 5, 6, 7):
            with self.subTest(index=index):
                after = copy.deepcopy(AFTER)
                after["records"][index]["content"] = "changed.example"
                with self.assertRaises(ops.OpsError):
                    ops.dns_plan(CLIENT, BEFORE, after)

    def test_dnssec_or_nameserver_change_blocked(self):
        for key in ("dnssec", "nameservers"):
            after = copy.deepcopy(AFTER); after[key] = "changed"
            with self.assertRaises(ops.OpsError):
                ops.dns_plan(CLIENT, BEFORE, after)

    def test_incomplete_export(self):
        before = copy.deepcopy(BEFORE); before["complete_authorized_export"] = False
        with self.assertRaises(ops.OpsError):
            ops.dns_plan(CLIENT, before, AFTER)

    def test_mail_apex_dependency(self):
        before, after = copy.deepcopy(BEFORE), copy.deepcopy(AFTER)
        for snapshot in (before, after):
            snapshot["records"][2]["content"] = "practice.example."
        self.assertTrue(any("Mail/service" in label for label in ops.dns_plan(CLIENT, before, after)["manual_review"]))

    def test_approval_binds_plan_and_expiry(self):
        clock = dt.datetime(2026, 11, 29, tzinfo=dt.timezone.utc)
        plan = ops.dns_plan(CLIENT, BEFORE, AFTER)
        record = {"approved": True, "approved_by": "Fictional Owner", "plan_sha256": ops.digest(plan),
                  "expires_at": (clock + dt.timedelta(hours=1)).isoformat()}
        self.assertTrue(ops.approval(plan, record, clock))
        for changed, moment in [({**plan, "mode": "apply"}, clock), (plan, clock + dt.timedelta(hours=2))]:
            with self.assertRaises(ops.OpsError):
                ops.approval(changed, record, moment)

    def test_monitor_dedup_and_recovery(self):
        state = {}
        events = []
        for i, ok in enumerate([True, False, False, False, True]):
            state = ops.monitor_record(CLIENT, state, {"client": CLIENT["id"], "at": f"2026-11-01T00:{i*10:02}:00+00:00", "ok": ok})
            events.append(state["event"])
        self.assertEqual(events, [None, None, "incident-open", None, "incident-recovered"])
        with self.assertRaises(ops.OpsError):
            ops.monitor_record(CLIENT, state, {"client": "other", "at": "2026-11-01T01:00:00+00:00", "ok": True})

    def test_monitor_connection_failure(self):
        with patch("ops.http.client.HTTPSConnection") as connection:
            connection.return_value.connect.side_effect = OSError("mock offline")
            result = ops.check(CLIENT)
        self.assertFalse(result["ok"])
        self.assertEqual(len(result["checks"]), 3)

    def test_allowance_and_report(self):
        entries = [{"client": CLIENT["id"], "date": "2026-11-05", "category": "minor-content", "minutes": 75},
                   {"client": "other", "date": "2026-11-05", "category": "minor-content", "minutes": 900}]
        result = ops.report(CLIENT, {}, entries, "2026-11")
        self.assertIsNone(result["sampled_availability_percent"])
        self.assertEqual(result["monitor_coverage_percent"], 0)
        self.assertEqual(result["minor_update_minutes"]["overage"], 15)
        self.assertEqual(ops.allowance({**CLIENT, "plan": "essential"}, entries, "2026-11")["included"], 0)

    def test_coverage_counts_distinct_slots(self):
        state = {"observations": [{"at": "2026-11-01T00:00:00+00:00", "ok": True},
                                  {"at": "2026-11-01T00:01:00+00:00", "ok": False},
                                  {"at": "2026-11-01T00:15:00+00:00", "ok": True}]}
        r = ops.report(CLIENT, state, [], "2026-11")
        self.assertEqual(r["sampled_slots"], 2)
        self.assertEqual(r["sampled_availability_percent"], 50)

    def test_backup_tampering_and_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build = root / "dist"; build.mkdir()
            (build / "index.html").write_text("release 1")
            plan = {"target": ops.target(CLIENT), "build_sha256": ops.digest(ops.tree_manifest(build))}
            dest = root / "backup"
            self.assertTrue(ops.backup(build, dest, plan)["verified"])
            with self.assertRaises(ops.OpsError):
                ops.verify_backup(dest, {"client": "other"})
            (dest / "files/index.html").write_text("wrong")
            with self.assertRaises(ops.OpsError):
                ops.verify_backup(dest, ops.target(CLIENT))

    def test_deploy_plan_origin_commit_and_dirty(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            def g(*args): return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()
            g("init", "-q"); g("config", "user.name", "Test"); g("config", "user.email", "test@example.com")
            g("remote", "add", "origin", "https://github.com/example-owner/fictional-practice.git")
            (repo / ".gitignore").write_text("dist/\n"); (repo / "README").write_text("synthetic")
            g("add", "."); g("commit", "-qm", "test")
            build = repo / "dist"; build.mkdir(); (build / "index.html").write_text("test")
            commit = g("rev-parse", "HEAD")
            self.assertEqual(ops.deploy_plan(CLIENT, repo, build, commit)["files"], 1)
            with self.assertRaises(ops.OpsError):
                ops.deploy_plan(CLIENT, repo, build, "0" * 40)
            (repo / "README").write_text("changed")
            with self.assertRaises(ops.OpsError):
                ops.deploy_plan(CLIENT, repo, build, commit)
            g("checkout", "--", "README")
            g("remote", "set-url", "origin", "https://github.com/example-owner/other.git")
            with self.assertRaises(ops.OpsError):
                ops.deploy_plan(CLIENT, repo, build, commit)

    def test_release_config_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            c = ops.read(ROOT / "templates/operations/wrangler.worker.example.json")
            ops.write(p / "wrangler.json", c)
            self.assertEqual(release.command(CLIENT, p, p / "dist")[0], "deploy")
            c["routes"] = [{"pattern":"other.example", "custom_domain":True}]
            ops.write(p / "wrangler.json", c)
            with self.assertRaises(ops.OpsError):
                release.command(CLIENT, p, p / "dist")

    def test_provider_response_failure(self):
        with patch("release.urllib.request.urlopen") as url:
            url.return_value.__enter__.return_value.read.return_value = '{"success":false}'
            with self.assertRaises(ops.OpsError):
                release.provider_get("0"*32, "synthetic", "pages/projects/test")

    def test_pages_project_branch_mismatch(self):
        pages = copy.deepcopy(CLIENT)
        pages["hosting"]["kind"] = "pages"
        with patch("release.provider_get", return_value={"name":"fictional-practice", "production_branch":"unexpected"}):
            with self.assertRaises(ops.OpsError):
                release.verify_provider_target(pages, "0"*32, "mock")

    def test_pages_git_integration_blocks_direct_upload(self):
        pages = copy.deepcopy(CLIENT)
        pages["hosting"]["kind"] = "pages"
        result = {"name":"fictional-practice","production_branch":"main","source":{"type":"github"}}
        with patch("release.provider_get", return_value=result):
            with self.assertRaises(ops.OpsError):
                release.verify_provider_target(pages, "0"*32, "mock")

    def test_dashboard_escapes_fields_and_reports_missing(self):
        registry = copy.deepcopy(REGISTRY)
        registry["clients"][0]["operations"]["outstanding_tasks"] = ["<script>mock</script>"]
        page = render.dashboard(registry)
        self.assertNotIn("<script>mock", page)
        self.assertIn("&lt;script&gt;",page)
        self.assertIn("Unavailable",render.markdown(ops.report(CLIENT,{},[],"2026-11")))

    def test_public_intake_is_dry_run_and_bounded(self):
        with patch("inspect_infrastructure.dns_answer") as dns, patch("inspect_infrastructure.homepage") as home:
            result = inspect_infrastructure.inspect("practice.example")
        self.assertEqual(result["mode"],"dry-run")
        self.assertEqual(len(result["requested_queries"]),9)
        self.assertTrue(all(q["name"] in ("practice.example","www.practice.example","_dmarc.practice.example") for q in result["requested_queries"]))
        dns.assert_not_called(); home.assert_not_called()

    def test_public_intake_masks_nonmail_txt(self):
        data = {"Status":0,"Answer":[{"name":"practice.example.","type":16,"TTL":300,"data":"verification=example"},
                                   {"name":"practice.example.","type":16,"TTL":300,"data":"v=spf1 -all"}]}
        with patch("inspect_infrastructure.urlopen") as url:
            url.return_value.__enter__.return_value.read.return_value = json.dumps(data).encode()
            result = inspect_infrastructure.dns_answer("practice.example","TXT")
        self.assertNotIn("verification=example",json.dumps(result))
        self.assertIn("v=spf1",json.dumps(result))

    def test_provisioning_target_auth_and_mock_response(self):
        c = copy.deepcopy(CLIENT); c["hosting"]["kind"]="pages"; c["status"]="onboarding"
        plan = provision.plan(c)
        approval = {"approved":True,"approved_by":"Fictional","plan_sha256":ops.digest(plan),
                    "expires_at":(ops.now()+dt.timedelta(hours=1)).isoformat()}
        with patch("provision.urlopen") as url:
            with self.assertRaises(ops.OpsError):
                provision.create(c,plan,approval,None,None)
            url.assert_not_called()
            result = {"success":True,"result":{"id":"mock","name":c["hosting"]["project"],"production_branch":"main"}}
            url.return_value.__enter__.return_value.read.return_value = json.dumps(result)
            created = provision.create(c,plan,approval,"mock",c["hosting"]["account"])
        self.assertTrue(created["created"])
        self.assertFalse(created["deployed"])

    def test_provisioning_rejects_active_or_worker(self):
        with self.assertRaises(ops.OpsError):
            provision.plan(CLIENT)

    def test_offline_build_bad_link_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "index.html").write_text('<html lang="en"><head><title>Test</title><meta name="description" content="test"><meta name="viewport" content="width=device-width"></head><body><a href="/missing">missing</a></body></html>')
            self.assertTrue(any("missing local" in x for x in static_qa.check(p)))


class OperatorReleaseTest(unittest.TestCase):
    commit = "a" * 40

    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        root = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.repo = root / "checkout"
        self.build = self.repo / "dist"
        self.build.mkdir(parents=True)
        ops.write(self.repo / "wrangler.json", ops.read(ROOT / "templates/operations/wrangler.worker.example.json"))
        self.plan = {"operation": "deploy-production", "target": ops.target(CLIENT),
                     "commit": self.commit, "build_sha256": "b" * 64}
        target = {"repository": CLIENT["repository"], "branch": "main",
                  "worker": CLIENT["hosting"]["project"], "url": f"https://{CLIENT['domain']}/",
                  "account": CLIENT["hosting"]["account"], "kind": CLIENT["hosting"]["kind"]}
        self.pre = {"expected": target, "observed": target.copy(), "candidate_sha": self.commit,
                    "tested_sha": self.commit, "baseline_sha": self.commit, "remote_head_sha": self.commit,
                    "build_sha256": self.plan["build_sha256"], "approval_granted": True,
                    "preservation_passed": True, "qa_passed": True, "ancestry_verified": True}
        self.start = ops.now()
        self.approval = {"approved": True, "approved_by": "Fictional Owner",
                         "plan_sha256": ops.digest(self.plan),
                         "expires_at": (self.start + dt.timedelta(hours=1)).isoformat()}
        self.registry_path, self.plan_path, self.approval_path = (
            root / name for name in ("registry.json", "plan.json", "approval.json")
        )
        self.evidence = root / "observation.json"
        self.receipt = root / "receipt.json"
        for path, data in ((self.registry_path, REGISTRY), (self.plan_path, self.plan),
                           (self.approval_path, self.approval), (self.evidence, self.pre)):
            ops.write(path, data)
        self.argv = ["release.py", "--registry", str(self.registry_path), "--client", CLIENT["id"],
                     "--repo", str(self.repo), "--build", str(self.build), "--commit", self.commit,
                     "--plan", str(self.plan_path), "--approval", str(self.approval_path),
                     "--backup", str(root / "backup")]
        self.flags = ["--observation", str(self.evidence), "--receipt", str(self.receipt)]
        stack.enter_context(patch.dict("os.environ", {"CLOUDFLARE_API_TOKEN": "fictional",
                            "CLOUDFLARE_ACCOUNT_ID": CLIENT["hosting"]["account"]}, clear=True))
        self.plan_check = stack.enter_context(patch("release.deploy_plan", return_value=self.plan))
        stack.enter_context(patch("ops.verify_backup", return_value={"plan": self.plan}))
        stack.enter_context(patch("release.verify_cli", return_value=Path("/fictional/wrangler")))
        stack.enter_context(patch("release.print", create=True))
        self.provider = stack.enter_context(patch("release.verify_provider_target"))
        self.remote = stack.enter_context(patch("release.git", return_value=f"{self.commit}\trefs/heads/main"))
        self.promote = stack.enter_context(patch("release.subprocess.run"))
        self.smoke = stack.enter_context(patch("release.check", return_value={"ok": True}))
        self.clock = stack.enter_context(patch("release.now", return_value=self.start))

    def invoke(self, *flags):
        with patch.object(sys, "argv", [*self.argv, *flags]):
            return release.main()

    def assert_pre_blocked(self):
        self.assertEqual(self.invoke("--execute", *self.flags), 2)
        self.promote.assert_not_called()
        self.smoke.assert_not_called()
        self.assertFalse(self.receipt.exists())

    def post(self):
        self.clock.return_value = self.start + dt.timedelta(minutes=2)
        return {**self.pre, "intended_release_sha": self.commit, "active_sha": self.commit,
                "active_version": "fictional-version", "deployment_id": "fictional-deployment",
                "observed_at": (self.start + dt.timedelta(minutes=1)).isoformat(), "build_status": "ready",
                "active_traffic_percent": 100, "live_qa_passed": True, "access_passed": True,
                "indexing_passed": True}

    def test_dry_run_still_works_without_continuity_evidence(self):
        self.evidence.unlink()
        self.assertEqual(self.invoke(), 0)
        self.provider.assert_not_called()
        self.promote.assert_not_called()

    def test_missing_credentials_still_block(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assert_pre_blocked()
        self.provider.assert_not_called()

    def test_missing_pre_observation_blocks(self):
        self.evidence.unlink()
        self.assert_pre_blocked()

    def test_mismatched_release_target_blocks_even_when_both_target_objects_agree(self):
        for key in ("repository", "branch", "worker", "url", "account", "kind"):
            with self.subTest(key=key):
                evidence = copy.deepcopy(self.pre)
                evidence["expected"][key] = evidence["observed"][key] = "unexpected"
                ops.write(self.evidence, evidence)
                self.assert_pre_blocked()

    def test_inconsistent_observations_block(self):
        for key, value in (("candidate_sha", "c" * 40), ("tested_sha", "c" * 40),
                           ("build_sha256", "c" * 64), ("baseline_sha", "c" * 40),
                           ("qa_passed", False), ("approval_granted", False), ("no_deploy", True)):
            with self.subTest(key=key):
                ops.write(self.evidence, {**self.pre, key: value})
                self.assert_pre_blocked()

    def test_remote_main_move_blocks(self):
        self.remote.return_value = f"{'c' * 40}\trefs/heads/main"
        self.assert_pre_blocked()

    def test_build_change_after_initial_plan_blocks(self):
        self.plan_check.side_effect = [self.plan, {**self.plan, "build_sha256": "c" * 64}]
        self.assert_pre_blocked()

    def test_mismatched_provider_target_blocks(self):
        self.provider.side_effect = ops.OpsError("fictional target mismatch")
        self.assert_pre_blocked()

    def test_missing_wrong_scope_and_expired_authorization_block(self):
        self.approval_path.unlink()
        self.assert_pre_blocked()
        demo_plan = {**self.plan, "operation": "share-public-demo"}
        wrong_scope = {**self.approval, "plan_sha256": ops.digest(demo_plan)}
        expired = {**self.approval, "expires_at": (self.start - dt.timedelta(minutes=1)).isoformat()}
        for record in (wrong_scope, expired):
            ops.write(self.approval_path, record)
            self.assert_pre_blocked()

    def test_project_no_deployment_blocks_even_with_exact_approval(self):
        ops.write(self.repo / ".agency/project.json", {"scope": {"preview_opt_out": True}})
        self.assert_pre_blocked()

    def test_success_requires_a_separate_post_verification(self):
        self.assertEqual(self.invoke("--execute", *self.flags), 3)
        self.promote.assert_called_once()
        self.smoke.assert_not_called()
        self.assertEqual(ops.read(self.receipt)["status"], "awaiting-verification")
        ops.write(self.evidence, self.post())
        self.assertEqual(self.invoke("--verify-release", *self.flags), 0)
        self.promote.assert_called_once()
        self.smoke.assert_called_once_with(CLIENT)
        receipt = ops.read(self.receipt)
        self.assertEqual(receipt["status"], "verified")
        self.assertEqual(receipt["active_sha"], self.commit)
        self.assertEqual(receipt["deployment_id"], "fictional-deployment")

    def test_pages_direct_upload_keeps_the_same_operator_gates(self):
        registry = copy.deepcopy(REGISTRY)
        pages = registry["clients"][0]
        pages["hosting"]["kind"] = "pages"
        self.plan["target"] = ops.target(pages)
        self.pre["expected"]["kind"] = self.pre["observed"]["kind"] = "pages"
        self.approval["plan_sha256"] = ops.digest(self.plan)
        for path, data in ((self.registry_path, registry), (self.plan_path, self.plan),
                           (self.approval_path, self.approval), (self.evidence, self.pre)):
            ops.write(path, data)
        self.assertEqual(self.invoke("--execute", *self.flags), 3)
        self.assertEqual(self.promote.call_args.args[0], [
            "/fictional/wrangler", "pages", "deploy", str(self.build),
            "--project-name", pages["hosting"]["project"], "--branch", "main",
        ])
        self.provider.assert_called_once_with(pages, pages["hosting"]["account"], "fictional")
        ops.write(self.evidence, self.post())
        self.assertEqual(self.invoke("--verify-release", *self.flags), 0)
        self.promote.assert_called_once()
        self.smoke.assert_called_once_with(pages)

    def test_unverified_post_cannot_complete_or_repeat_the_promotion(self):
        self.assertEqual(self.invoke("--execute", *self.flags), 3)
        original = self.receipt.read_bytes()
        self.assertEqual(self.invoke("--verify-release", *self.flags), 2)
        post = self.post()
        for key, value in (("active_sha", "c" * 40), ("active_traffic_percent", 99),
                           ("deployment_id", ""), ("build_status", "pending"),
                           ("observed_at", (self.start - dt.timedelta(seconds=1)).isoformat()),
                           ("access_passed", False), ("indexing_passed", False), ("live_qa_passed", False)):
            with self.subTest(key=key):
                ops.write(self.evidence, {**post, key: value})
                self.assertEqual(self.invoke("--verify-release", *self.flags), 2)
                self.assertEqual(self.receipt.read_bytes(), original)
        self.smoke.assert_not_called()
        ops.write(self.evidence, post)
        self.smoke.return_value = {"ok": False}
        self.assertEqual(self.invoke("--verify-release", *self.flags), 2)
        self.assertEqual(self.receipt.read_bytes(), original)
        self.promote.assert_called_once()

    def test_failed_provider_command_cannot_be_verified_or_retried_with_same_receipt(self):
        self.promote.side_effect = subprocess.CalledProcessError(1, ["fictional"])
        self.assertEqual(self.invoke("--execute", *self.flags), 2)
        self.assertEqual(ops.read(self.receipt)["status"], "promotion-started")
        self.assertEqual(self.invoke("--execute", *self.flags), 2)
        self.promote.assert_called_once()
        ops.write(self.evidence, self.post())
        self.assertEqual(self.invoke("--verify-release", *self.flags), 2)
        self.assertEqual(ops.read(self.receipt)["status"], "promotion-started")
        self.smoke.assert_not_called()


if __name__ == "__main__":
    unittest.main()
