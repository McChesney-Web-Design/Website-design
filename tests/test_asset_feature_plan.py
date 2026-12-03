import unittest
from scripts.asset_feature_plan import assess

def photo(id, phase, project="one", viewpoint="same", rights="owner-approved", **kw):
    return dict(id=id, kind="photo", reference="owner upload", rights=rights, rights_evidence="approval",
                quality="usable", project_id=project, phase=phase, pair_verified=True, viewpoint=viewpoint, **kw)

class AssetPlanTests(unittest.TestCase):
    def test_automatic_scan_and_secondary(self):
        p = assess([photo("b","before"), photo("a","after"), photo("b2","before","two","different"),
                    photo("a2","after","two","different")])["features"][0]["pairs"]
        self.assertEqual((p[0]["mode"], p[0]["role"], p[0]["desktop_trigger"]), ("scan","featured","delayed-viewport"))
        self.assertEqual((p[1]["mode"], p[1]["desktop_trigger"], p[1]["mobile_trigger"]), ("crossfade","hover","delayed-viewport"))
    def test_rights_block(self):
        p = assess([photo("b","before"), photo("a","after",rights="unknown")])
        self.assertFalse(p["features"])
        self.assertEqual(len(p["blocked_pairs"]),1)
    def test_unverified_or_unrelated(self):
        a=photo("a","after"); a["pair_verified"]=False
        self.assertFalse(assess([photo("b","before"),a])["features"])
        self.assertFalse(assess([photo("b","before"),photo("a","after","other")])["features"])
    def test_single_pair_and_other_roles(self):
        p=assess([photo("b","before"),photo("a","after",viewpoint="unknown")])
        self.assertEqual(p["features"][0]["pairs"][0]["mode"],"crossfade")
        self.assertEqual(len(p["features"][0]["pairs"]),1)
    def test_empty(self):
        self.assertEqual(assess([])["features"],[])
