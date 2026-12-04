import datetime as dt
import tempfile
import unittest
from pathlib import Path

from examples.production import rehearse_redesign
from operations import ops
from scripts import project_workflow as project, site_inventory, stage_production_seo


class ProductionStagingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "fictional"
        self.report = rehearse_redesign.rehearse(self.root)
        self.state = project.read(self.root)

    def permit(self, plan):
        return {"approved": True, "approved_by": "Fictional agency reviewer", "plan_sha256": ops.digest(plan),
                "expires_at": (ops.now() + dt.timedelta(hours=1)).isoformat()}

    def test_exact_approval_and_preserved_candidate_are_required(self):
        plan = stage_production_seo.make_plan(self.root, self.state, "candidate", "other-output", fixture=True)
        with self.assertRaisesRegex(ValueError, "explicit approval"):
            stage_production_seo.stage(self.root, self.state, "candidate", "other-output", {}, fixture=True)
        source = self.root / "candidate/index.html"
        prior = source.read_bytes()
        source.write_bytes(prior + b"\n<!-- Changed after plan -->")
        with self.assertRaisesRegex(ValueError, "exact plan"):
            stage_production_seo.stage(self.root, self.state, "candidate", "other-output", self.permit(plan), fixture=True)
        self.assertFalse((self.root / "other-output").exists())
        self.assertEqual(source.read_bytes(), prior + b"\n<!-- Changed after plan -->")

    def test_source_stays_hidden_and_staged_canonicals_redirects_and_sitemap_match(self):
        self.assertTrue(self.report["preservation"]["passed"])
        self.assertEqual(self.report["preservation"]["routes"]["/legacy-tips/"]["target"], "/guide/")
        self.assertTrue(self.report["indexing_staging"]["seo_check"]["passed"])
        self.assertIn("noindex", (self.root / "candidate/index.html").read_text())
        self.assertNotIn("noindex", (self.root / "indexed-fixture/index.html").read_text())
        expected = rehearse_redesign.ORIGIN + "/services/"
        self.assertIn(f'href="{expected}"', (self.root / "indexed-fixture/services/index.html").read_text())
        self.assertIn(expected, (self.root / "indexed-fixture/sitemap.xml").read_text())
        self.assertEqual((self.root / "indexed-fixture/_redirects").read_text(), "/legacy-tips/ /guide/ 301\n")

    def test_blocks_unauthorized_purpose_demo_behavior_and_mixed_policy(self):
        with self.assertRaisesRegex(ValueError, "paid project"):
            stage_production_seo.make_plan(self.root, self.state, "candidate", "another")
        path = self.root / "candidate/index.html"
        before = path.read_text()
        path.write_text(before.replace("</main>", "<p>Unofficial website demonstration</p></main>"))
        with self.assertRaisesRegex(ValueError, "demonstration-only"):
            stage_production_seo.make_plan(self.root, self.state, "candidate", "another", fixture=True)
        path.write_text(before.replace("</head>", '<meta name="Googlebot" content="noindex"></head>'))
        with self.assertRaisesRegex(ValueError, "conflicting crawler"):
            stage_production_seo.make_plan(self.root, self.state, "candidate", "another", fixture=True)

    def test_reports_removed_deep_link_or_unapproved_route_change(self):
        candidate = self.root / "candidate"
        page = candidate / "services/index.html"
        page.write_text(page.read_text().replace('id="estimate"', 'id="new-estimate"'))
        self.state["seo"]["redirects"] = []
        result = site_inventory.preservation_check(self.root / "original", candidate, self.state)
        self.assertFalse(result["passed"])
        self.assertTrue(any("anchor /services/" in reason for reason in result["errors"]))
        self.assertTrue(any("/legacy-tips/" in reason for reason in result["errors"]))

    def test_metadata_editor_preserves_non_ascii_body_bytes_and_line_endings(self):
        body = '<body>Compost, crème and soil.\r\n</body>'
        source = '<html>\r\n<head><meta name="robots" content="noindex"></head>\r\n' + body + '</html>'
        revised = stage_production_seo.indexable_html(source, "https://test.example/")
        self.assertIn(body, revised)
        self.assertIn('rel="canonical" href="https://test.example/"', revised)
        self.assertNotIn("noindex", revised)


if __name__ == "__main__":
    unittest.main()
