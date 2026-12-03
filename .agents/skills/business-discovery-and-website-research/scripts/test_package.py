import csv, hashlib, json, tempfile, unittest, zipfile
from pathlib import Path
import package

class PackageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "Fictional-Website-Research"
        package.init(self.root, "full")
    def fill(self):
        for path in package.SCHEMA["markdown"]:
            (self.root / path).write_text("# Fixture\nUnavailable; synthetic test only.\n")
        state = json.loads((self.root / "PROGRESS.json").read_text())
        for row in state["stages"].values():
            row.update(status="limited", notes="Synthetic fixture")
        (self.root / "PROGRESS.json").write_text(json.dumps(state))
        with (self.root / "SOURCE-MANIFEST.csv").open("a") as f:
            f.write("S1,https://example.com,fixture,2026-01-01,,blocked,unknown,,synthetic\n")
        with (self.root / "CLAIMS.csv").open("a") as f:
            f.write("C1,unknown,unavailable,S1,synthetic,no,none\n")
        with (self.root / "11-development-handoff/BUILD-PROMPT.md").open("a") as f:
            f.write("\nSynthetic fixture only.\n")
    def test_incomplete(self):
        self.assertTrue(package.check(self.root))
        with self.assertRaises(ValueError):
            package.init(self.root, "full")
    def test_zip(self):
        self.fill()
        self.assertEqual(package.check(self.root), [])
        dest, count = package.pack(self.root)
        with zipfile.ZipFile(dest) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(sum(not e.is_dir() for e in z.infolist()), count)
            self.assertIn(self.root.name + "/05-photography/team/", z.namelist())
    def test_unapproved(self):
        self.fill()
        (self.root / "05-photography/team/not-authorized.jpg").write_bytes(b"synthetic")
        self.assertTrue(any("Unmanifested" in e for e in package.check(self.root)))
    def test_cleared_media(self):
        self.fill()
        f = self.root / "05-photography/team/fixture.jpg"
        f.write_bytes(b"synthetic fixture")
        path = self.root / "05-photography/photo-manifest.csv"
        with path.open("a", newline="") as out:
            csv.writer(out).writerow(["P1", "S1", "https://example.com", "fixture", "synthetic", "", "", "not company work", "", "", "", "", "", "cleared", "synthetic permission", "05-photography/team/fixture.jpg", hashlib.sha256(f.read_bytes()).hexdigest()])
        self.assertEqual(package.check(self.root), [])
        f.write_bytes(b"changed")
        self.assertTrue(any("Hash mismatch" in e for e in package.check(self.root)))
    def test_bad_source(self):
        self.fill()
        with (self.root / "CLAIMS.csv").open("a") as f:
            f.write("C2,claim,verified,S404,synthetic,no,none\n")
        self.assertTrue(any("Missing claim evidence" in e for e in package.check(self.root)))
    def test_preliminary(self):
        other = self.root.parent / "Preliminary"
        package.init(other, "preliminary")
        self.assertTrue((other / "CLAIMS.csv").exists())
        self.assertFalse((other / "08-website-content/homepage-copy.md").exists())

if __name__ == "__main__":
    unittest.main()
