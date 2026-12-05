from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import project_workflow as wf, source_asset_gate as gate


class SourceAssetGateTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.site = self.root / "site"
        (self.site / "media").mkdir(parents=True)
        self.s = wf.new_state("Example Tree Service", "example-tree", "new", "", "tree service", "presales", "new", None, "signature")
        self.s["implementation"].update(output_dir="site", source_files=["site/index.html"])
        self.s["resource_reuse"]["review"] = {"access": "both"}
        self.page = self.site / "index.html"
        self.page.write_text('<img src="media/logo.svg" alt="Example"><picture><source srcset="/media/crew.webp 1x"><img src="media/crew.webp" alt="Crew at work"></picture>')
        for aid, role, rel in (("logo", "company-logo", "media/logo.svg"), ("crew", "company-photo", "media/crew.webp")):
            payload = aid.encode()
            (self.site / rel).write_bytes(payload)
            self.s["assets"].append({
                "id": aid, "brand_role": role, "kind": "logo" if aid == "logo" else "photo",
                "authenticity": "company", "rights": "owner-approved", "use_scope": "public",
                "reference": "private brand kit", "rights_evidence": "Permission record 1", "used": True,
                "company_permission": {"project_id": "example-tree", "scope": "public", "evidence": "Client sign-off"},
                "render_path": rel, "render_sha256": sha256(payload).hexdigest(), "render_pages": ["index.html"],
            })
        self.s["brand"]["source_assets"] = {r: {"status": "included", "checked": ["private brand kit"]} for r in gate.ROLES}

    def problems(self, *, public=False):
        return "; ".join(gate.issues(self.s, self.root, public=public))

    def test_exact_files_served_in_markup_and_public_evidence_pass(self):
        self.assertFalse(self.problems(public=True))
        wf.record_stage(self.s, self.root, "build")
        self.assertTrue(wf.status_of(self.s, self.root, "build", "flagship")[0])
        self.s["brand"]["source_assets"]["company-photo"]["checked"].append("Updated evidence")
        self.assertFalse(wf.status_of(self.s, self.root, "build", "flagship")[0])

    def test_missing_audit_blocks_full_build_record(self):
        del self.s["brand"]["source_assets"]
        with self.assertRaisesRegex(ValueError, "record the company logo and photo audit"):
            wf.record_stage(self.s, self.root, "build")
        self.assertTrue(any("Source assets" in e for e in wf.sales_ready_issues(self.s, self.root)))
        self.assertTrue(any("Source assets" in e for e in wf.launch_issues(self.s, self.root)))

    def test_link_comment_and_hotlink_do_not_count(self):
        self.page.write_text('<img src="media/logo.svg"><!-- media/crew.webp --><a href="media/crew.webp">Proof</a><img src="https://example.com/media/crew.webp">')
        self.assertIn("crew is not referenced", self.problems())

    def test_outside_site_missing_and_byte_change_fail(self):
        pic = self.site / "media/crew.webp"
        pic.write_bytes(b"wrong")
        self.assertIn("does not match", self.problems())
        pic.unlink()
        self.assertIn("not uploaded", self.problems())
        self.s["assets"][1]["render_path"] = "../original.webp"
        (self.root / "original.webp").write_bytes(b"crew")
        self.assertIn("not uploaded", self.problems())

    def test_concept_fallback_only_when_no_approved_company_asset_exists(self):
        p = self.s["brand"]["source_assets"]["company-photo"]
        p.update(status="permission-needed", reason="Business profile links only", unblock="Request written permission")
        self.assertIn("cannot be marked missing", self.problems())
        self.s["assets"][1].update(used=False, rights="unknown", use_scope="")
        self.assertFalse(self.problems())
        self.assertIn("customer-share and launch are blocked", self.problems(public=True))
        del p["unblock"]
        self.assertIn("exact blocker", self.problems())

    def test_rejects_stock_stand_in_and_protected_only_permission_at_public_gate(self):
        asset = self.s["assets"][1]
        asset["kind"] = "illustration"
        self.assertIn("lacks authentic media", self.problems())
        asset.update(kind="photo", use_scope="protected", rights="unknown")
        self.assertFalse(self.problems())
        self.assertIn("rights for this audience", self.problems(public=True))

    def test_unused_approved_candidate_requires_reason(self):
        self.s["assets"].append({**self.s["assets"][1], "id": "spare", "used": False})
        self.assertIn("approved spare is unused", self.problems())
        self.s["assets"][-1]["exclusion_reason"] = "Duplicate angle"
        self.assertFalse(self.problems())

    def test_company_authorization_is_required_and_cannot_travel_between_projects(self):
        photo = self.s["assets"][1]
        saved = photo.pop("company_permission")
        self.assertIn("permission from this company", self.problems())
        photo["company_permission"] = {**saved, "project_id": "other-company"}
        self.assertIn("permission from this company", self.problems())
        photo["company_permission"] = {**saved, "scope": "protected"}
        self.assertIn("permission from this company", self.problems(public=True))
        photo["use_scope"] = "protected"
        self.assertFalse(self.problems())

    def test_dan_standing_public_preview_is_project_bound_and_never_production(self):
        self.s["scope"].update(customer_share_requested=True, agency_owner_build_request={
            "project_id": "example-tree", "evidence": "Dan requested the named demo", "public_preview_approved": True})
        a = self.s["assets"][1]
        a.update(source_control="company-owned", origin_evidence="Company business gallery")
        a["company_permission"].update(basis=gate.PUBLIC_PREVIEW_BASIS, evidence="Dan requested the named demo")
        self.assertFalse(self.problems())
        self.assertFalse(gate.issues(self.s, self.root, public=True, customer_preview=True))
        self.assertIn("permission from this company", self.problems(public=True))
        for flag in ("preview_opt_out", "internal_only", "public_preview_opt_out"):
            with self.subTest(flag=flag):
                self.s["scope"][flag] = True
                self.assertTrue(gate.issues(self.s, self.root, public=True, customer_preview=True))
                self.s["scope"].pop(flag)
        a["source_control"] = "unverified-third-party"
        self.assertTrue(gate.issues(self.s, self.root, public=True, customer_preview=True))
        a["source_control"] = "company-owned"
        self.s["scope"]["agency_owner_build_request"]["project_id"] = "different-company"
        self.assertTrue(gate.issues(self.s, self.root, public=True, customer_preview=True))

    def test_dan_direct_default_applies_to_company_owned_protected_assets_only(self):
        a = self.s["assets"][1]
        a.update(use_scope="protected", source_control="company-owned", origin_evidence="Company-supplied original")
        a["company_permission"].update(scope="protected", basis="agency-owner-standing")
        self.assertIn("permission from this company", self.problems())
        self.s["scope"]["agency_owner_build_request"] = {"project_id": "example-tree", "evidence": "Dan's direct build request"}
        self.assertFalse(self.problems())
        self.assertIn("rights for this audience", self.problems(public=True))
        a["company_permission"]["scope"] = a["use_scope"] = "public"
        self.assertIn("permission from this company", self.problems(public=True))
        a["company_permission"]["scope"] = a["use_scope"] = "protected"
        a["source_control"] = "customer-upload"
        self.assertIn("permission from this company", self.problems())
        a["source_control"] = "company-owned"
        self.s["scope"]["agency_owner_build_request"]["project_id"] = "other-company"
        self.assertIn("permission from this company", self.problems())
