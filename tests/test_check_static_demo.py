import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_static_demo.py"
spec = importlib.util.spec_from_file_location("check_static_demo", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def html(title, body, robots="noindex, nofollow"):
    return (f'<!doctype html><html lang="en"><head><title>{title}</title>'
            f'<meta name="description" content="{title} description"><meta name="viewport" content="width=device-width">'
            f'<meta name="robots" content="{robots}"></head><body><h1>{title}</h1>{body}</body></html>')


class StaticDemoGate(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
        (self.root / "service").mkdir()
        (self.root / "service" / "index.html").write_text(html("Service", '<p id="quote">Quote</p><a href="/">Home</a>'))
        (self.root / "index.html").write_text(html("Home", '<a href="/service/?type=example#quote">Service</a>'))

    def tearDown(self):
        self.tmp.cleanup()

    def test_directory_route_query_and_fragment(self):
        r = module.check(self.root)
        self.assertTrue(r["passed"], r)
        self.assertEqual(r["pages"], 2)
        self.assertEqual(r["anchors"], 1)

    def test_orphan_page_is_checked(self):
        (self.root / "orphan.html").write_text(html("Orphan", '<a href="/missing/">Bad</a>'))
        r = module.check(self.root)
        self.assertFalse(r["passed"])
        self.assertTrue(any("missing local" in x for x in r["errors"]))

    def test_cross_page_fragment_is_checked(self):
        (self.root / "index.html").write_text(html("Home", '<a href="/service/#gone">Service</a>'))
        self.assertFalse(module.check(self.root)["passed"])

    def test_preview_privacy_and_named_fields(self):
        (self.root / "index.html").write_text(html("Home", '<form action="https://example.com/send"><input name="email" aria-label="Email"></form>', robots="index"))
        errors = module.check(self.root)["errors"]
        self.assertTrue(any("noindex" in x for x in errors))
        self.assertTrue(any("delivery endpoint" in x for x in errors))
        self.assertTrue(any("serializable" in x for x in errors))

    def test_safe_unserialized_form(self):
        (self.root / "index.html").write_text(html("Home", '<form action="#status"><label for="email">Email</label><input id="email" type="email"><button>Preview</button><p id="status"></p></form>'))
        self.assertTrue(module.check(self.root)["passed"])


if __name__ == "__main__":
    unittest.main()
