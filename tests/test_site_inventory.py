from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import site_inventory as site
from scripts import check_private_demo
from test_project_workflow import state


def html_page(title, desc, content, canonical="", robots="noindex"):
    return f'<!doctype html><html lang="en"><head><meta name="viewport" content="width=device-width"><meta name="description" content="{desc}"><meta name="robots" content="{robots}"><title>{title}</title>{canonical}<link rel="stylesheet" href="/style.css"></head><body><h1>{title}</h1>{content}<p>Demo only.</p></body></html>'


class SiteInventoryTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "services").mkdir()
        (self.root / "index.html").write_text(html_page("Home", "Home description", '<a href="/services/#scope">Services</a><img src="/a.svg" alt="Illustration">'))
        (self.root / "services/index.html").write_text(html_page("Services", "Services description", '<h2 id="scope">Scope</h2><a href="/">Home</a>'))
        (self.root / "style.css").write_text("body{color:#222;background:#fff;font-family:Arial,sans-serif}")
        (self.root / "a.svg").write_text("<svg/>")
        (self.root / "b.svg").write_text("<svg/>")
        (self.root / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
        self.state = state()
        self.state["seo"]["pages"] = [
            {"route": "/", "title": "Home", "description": "Home description", "internal_links": ["/services/"]},
            {"route": "/services/", "title": "Services", "description": "Services description", "internal_links": ["/"]}]

    def test_inventory_and_duplicates(self):
        result = site.inventory(self.root)
        self.assertEqual(result["counts"]["pages"], 2)
        self.assertEqual(result["duplicate_assets"], [["a.svg", "b.svg"]])
        self.assertIn("#222", result["css_literal_candidates"][0]["colors"])
        self.assertEqual(result["pages"][1]["headings"][1]["text"], "Scope")

    def test_seo_and_served_preview_pass(self):
        self.assertTrue(site.seo_check(self.root, self.state)["passed"])
        self.assertEqual(check_private_demo.check(self.root, served=True)["status"], "pass")
        self.assertEqual(check_private_demo.check(self.root)["status"], "fail")

    def test_metadata_and_broken_image_fail(self):
        self.state["seo"]["pages"][0]["title"] = "Changed"
        self.assertFalse(site.seo_check(self.root, self.state)["passed"])
        (self.root / "a.svg").unlink()
        self.assertEqual(check_private_demo.check(self.root, served=True)["status"], "fail")

    def test_generated_sitemap_and_redirect_rules(self):
        self.state["project"]["production_origin"] = "https://example.com"
        for page in self.state["seo"]["pages"]:
            page["canonical"] = "https://example.com" + page["route"]
        self.state["seo"]["redirects"] = [{"from": "/old/", "to": "/services/"}]
        generated = site.seo_files(self.state, production=True)
        self.assertIn("https://example.com/services/", generated["sitemap.xml"])
        self.assertEqual(generated["_redirects"], "/old/ /services/ 301\n")
        self.assertEqual(list(site.seo_files(self.state)), ["robots.txt"])
        self.state["seo"]["redirects"].append({"from": "/services/", "to": "/old/"})
        with self.assertRaises(ValueError):
            site.seo_files(self.state, production=True)

    def test_production_staging_canonical_plan(self):
        self.state["project"]["production_origin"] = "https://example.com"
        for page in self.state["seo"]["pages"]:
            route = page["route"]
            page["canonical"] = "https://example.com" + route
            f = self.root / route.lstrip("/") / "index.html"
            f.write_text(f.read_text().replace('content="noindex"', 'content="index,follow"').replace("</head>", f'<link rel="canonical" href="{page["canonical"]}"></head>'))
        for name, body in site.seo_files(self.state, production=True).items():
            (self.root / name).write_text(body)
        self.assertTrue(site.seo_check(self.root, self.state, production=True)["passed"])
        self.assertFalse(site.seo_check(self.root, self.state)["passed"])

    def test_schema_invalid_or_unverified(self):
        p = self.root / "index.html"
        p.write_text(p.read_text().replace("</head>", '<script type="application/ld+json">{"@type":"LocalBusiness","name":"Unsupported"}</script></head>'))
        self.assertTrue(any("verified business" in x for x in site.seo_check(self.root, self.state)["errors"]))
        p.write_text(p.read_text().replace('"Unsupported"', "oops"))
        self.assertTrue(any("invalid JSON-LD" in x for x in site.seo_check(self.root, self.state)["errors"]))


if __name__ == "__main__":
    unittest.main()
