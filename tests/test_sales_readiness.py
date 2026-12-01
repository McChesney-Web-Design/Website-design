from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import project_workflow as wf


class FullSalesGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name)
        self.state = wf.new_state("Fixture", "fixture", "existing", "https://example.com", "", "presales", "redesign", None)

    def test_requires_real_cloudflare_and_rejects_loopback(self):
        self.state["preview"] = {"method": "loopback", "privacy_verified": True}
        errors = wf.sales_ready_issues(self.state, self.workspace)
        self.assertIn("Actual authenticated remote preview required; loopback is QA only.", errors)
        self.assertIn("Cloudflare and independent verified private GitHub repository required.", errors)
        self.assertIn("Persistent progress checkpoint required.", errors)

    def test_rejects_untrusted_host_and_public_toolkit(self):
        self.state["preview"] = {"method": "authenticated", "privacy_verified": True, "cloud": {
            "provider": "cloudflare", "repository_private": True, "repository": "dmcchesney96/Website-design",
            "url": "https://fake.workers.dev.example.com/", "commit": "abc", "build_hash": "wrong"}}
        errors = wf.sales_ready_issues(self.state, self.workspace)
        self.assertIn("Independent GitHub repository owner/name required.", errors)
        self.assertIn("Verified Cloudflare workers.dev preview URL required.", errors)
        self.assertIn("Exact deployed Git commit required.", errors)
        self.assertIn("Deployment and QA must bind to exact current build evidence.", errors)

    def test_claimed_provider_protection_without_artifact_is_not_pass(self):
        self.state["preview"] = {"method": "authenticated", "privacy_verified": True, "cloud": {
            "provider": "cloudflare", "repository_private": True, "repository": "agency/fixture",
            "url": "https://fixture.account.workers.dev/", "commit": "a" * 40, "evidence": "../secret"}}
        errors = wf.sales_ready_issues(self.state, self.workspace)
        self.assertIn("Missing current recorded preview artifact: ../secret", errors)
        self.assertIn("Provider verification missing: access_before_content", errors)
        self.assertIn("Provider verification missing: zero_spend_verified", errors)
        self.assertTrue(errors)
