import copy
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

    def test_release_default_dry_run_and_missing_credentials(self):
        argv = ["release.py"]
        for k in ("registry","client","repo","build","commit","plan","approval","backup"):
            argv.extend(["--"+k, "synthetic"])
        plan = {"target":ops.target(CLIENT)}
        with patch("release.read", return_value=plan), patch("release.select", return_value=CLIENT), \
             patch("release.deploy_plan", return_value=plan), patch("release.approval", return_value=True), \
             patch("ops.verify_backup", return_value={"plan":{"operation":"deploy-production","commit":"mock"}}), \
             patch("release.command", return_value=["deploy"]), patch("release.subprocess.run") as run, \
             patch("release.print", create=True):
            with patch.object(sys,"argv",argv):
                self.assertEqual(release.main(),0)
            with patch.object(sys,"argv",argv+["--execute"]), patch.dict("os.environ",{},clear=True):
                self.assertEqual(release.main(),2)
            run.assert_not_called()

    def test_release_failure_does_not_smoke(self):
        argv = ["release.py","--execute"]
        for k in ("registry","client","repo","build","commit","plan","approval","backup"):
            argv.extend(["--"+k, "synthetic"])
        plan = {"target":ops.target(CLIENT)}
        with patch("release.read", return_value=plan), patch("release.select", return_value=CLIENT), \
             patch("release.deploy_plan", return_value=plan), patch("release.approval", return_value=True), \
             patch("ops.verify_backup", return_value={"plan":{"operation":"deploy-production","commit":"mock"}}), \
             patch("release.command", return_value=["deploy"]), patch("release.verify_cli", return_value="/mock"), \
             patch("release.verify_provider_target"), patch("release.subprocess.run",side_effect=subprocess.CalledProcessError(1,["mock"])), \
             patch("release.check") as smoke, patch("release.print", create=True):
            with patch.object(sys,"argv",argv), patch.dict("os.environ",{"CLOUDFLARE_API_TOKEN":"mock","CLOUDFLARE_ACCOUNT_ID":CLIENT["hosting"]["account"]},clear=True):
                self.assertEqual(release.main(),2)
            smoke.assert_not_called()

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


if __name__ == "__main__":
    unittest.main()
