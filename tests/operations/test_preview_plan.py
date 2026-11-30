import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "operations"))
from provision import preview_plan


class PreviewPlanTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = dict(github_namespace="fictional-agency", github_free=True, github_zero_spend_verified=True,
                             workers_free=True, access_free=True, cloudflare_zero_spend_verified=True,
                             agency_namespace_authorized=True, inventory_complete=True, repos=[], workers=[],
                             workers_count=1, build_minutes_remaining=50, access_seats_remaining=10)

    def plan(self):
        return preview_plan("https://www.example.com/", self.snapshot)

    def test_idempotent_names_and_closed_bootstrap(self):
        p = self.plan()
        self.assertEqual(p, preview_plan("https://example.com", self.snapshot))
        self.assertFalse(p["content_deploy"])
        self.assertFalse(p["workers_dev"])
        self.assertFalse(p["preview_urls"])
        self.assertEqual(p["repository_action"], "create-private")
        self.snapshot["repos"] = [{"full_name": p["repository"], "private": True, "project_id": p["project_id"], "id": "repo1"}]
        self.snapshot["workers"] = [{"name": p["worker"], "project_id": p["project_id"], "id": "worker1", "repository_id": "repo1", "all_urls_disabled": True}]
        self.assertEqual(self.plan()["repository_action"], "reuse")
        self.assertEqual(self.plan()["worker_action"], "reuse")

    def test_quota_or_unverified_spend_fails_closed(self):
        for key, value in (("workers_count", 100), ("build_minutes_remaining", 0), ("github_zero_spend_verified", False), ("inventory_complete", False)):
            with self.subTest(key=key):
                old = self.snapshot[key]
                self.snapshot[key] = value
                with self.assertRaises(ValueError):
                    self.plan()
                self.snapshot[key] = old

    def test_collision_never_reuses_public_repository(self):
        p = self.plan()
        self.snapshot["repos"] = [{"full_name": p["repository"], "private": False, "project_id": p["project_id"], "id": "repo1"}]
        with self.assertRaises(ValueError):
            self.plan()

    def test_worker_cannot_reuse_other_client_or_unprotected_worker(self):
        p = self.plan()
        self.snapshot["repos"] = [{"full_name": p["repository"], "private": True, "project_id": p["project_id"], "id": "repo1"}]
        self.snapshot["workers"] = [{"name": p["worker"], "project_id": p["project_id"], "id": "worker1", "repository_id": "other", "all_urls_disabled": True}]
        with self.assertRaises(ValueError):
            self.plan()
        self.snapshot["workers"][0].update(repository_id="repo1", all_urls_disabled=False)
        with self.assertRaises(ValueError):
            self.plan()
