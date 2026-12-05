"""Internal behavior fixtures; no client sites, live calls or production data."""
from unittest import TestCase
from unittest.mock import Mock

from components import starter_parts
from scripts.build_client_site import SiteBuild, requires_starter_experience


class StarterExperienceTests(TestCase):
    def setUp(self):
        b = self.site = SiteBuild.__new__(SiteBuild)
        b.package = {"id": "starter", "features": [], "conditional_features": {}}
        b.routes = ["/"]
        b.identity = {"purpose": "presales"}
        b.pages = [{"path": "/", "image": {"asset": "job"}}]
        b.config = {"logo": "logo"}
        b.evidence_assets = {
            key: {"brand_role": role, "authenticity": "company", "kind": "photo",
                  "reference": "private source reference", "rights": "owner-approved",
                  "rights_evidence": "private evidence"}
            for key, role in (("logo", "company-logo"), ("job", "company-photo"), ("crop", "company-photo"))
        }
        b.facts = {
            "area": {"status": "verified", "field": "service_area", "value": "Fixture service area"},
            "proof": {"status": "verified", "field": "project", "value": "Verified work context"},
            "phone": {"status": "verified", "field": "phone", "value": "+12025550123"},
            "choice-1": {"status": "verified", "value": "Option 1"},
            "choice-2": {"status": "verified", "value": "Option 2"},
        }
        b.paid_contact = None
        b.feature_notes = []
        self.planned = {"journey": "planned-project", "coverage_fact": "area", "proof_fact": "proof"}
        self.urgent = {**self.planned, "journey": "urgent-service", "phone_fact": "phone"}

    def test_new_real_review_requires_evidence_led_experience(self):
        state = {"project": {"purpose": "presales"}, "task": "new"}
        self.assertTrue(requires_starter_experience(state, self.site.package, "offline-review"))
        self.assertFalse(requires_starter_experience(state, self.site.package, "paid-candidate"))
        self.assertFalse(requires_starter_experience(state, {"id": "professional"}, "offline-review"))
        state["project"]["purpose"] = "fictional"
        self.assertFalse(requires_starter_experience(state, self.site.package, "offline-review"))

    def test_planned_keeps_no_send_estimate_while_urgent_uses_stable_call_panel(self):
        self.site.starter = self.site.starter_experience(self.planned)
        planned = self.site.inquiry({"options": ["choice-1", "choice-2"]})
        self.assertIn('id="estimate"', planned)
        self.assertIn("does not request personal information or send anything", planned)
        self.site.starter = self.site.starter_experience(self.urgent)
        urgent = self.site.inquiry({})
        self.assertIn("Call the team", urgent)
        self.assertIn("+12025550123", urgent)
        self.assertNotIn("tel:", urgent)
        self.assertNotIn("<button", urgent)
        self.site.paid_contact = ("Call the team", "tel:+12025550123", "+12025550123")
        self.assertIn('href="tel:+12025550123"', self.site.inquiry({}))

    def test_urgent_fails_if_contact_is_unverified_or_not_approved_paid_contact(self):
        self.site.facts["phone"]["status"] = "reported"
        with self.assertRaisesRegex(ValueError, "Verified text evidence"):
            self.site.starter_experience(self.urgent)
        self.site.facts["phone"]["status"] = "verified"
        self.site.paid_contact = ("Email the team", "mailto:example@example.test", "example@example.test")
        with self.assertRaisesRegex(ValueError, "approved live contact"):
            self.site.starter_experience(self.urgent)

    def test_starter_rejects_missing_logo_illustration_and_fictional_delivery(self):
        self.site.config.pop("logo")
        with self.assertRaisesRegex(ValueError, "company-logo"):
            self.site.starter_experience(self.planned)
        self.site.config["logo"] = "logo"
        self.site.evidence_assets["job"]["kind"] = "illustration"
        with self.assertRaisesRegex(ValueError, "company-photo"):
            self.site.starter_experience(self.planned)
        self.site.evidence_assets["job"]["kind"] = "photo"
        self.site.identity["purpose"] = "fictional"
        with self.assertRaisesRegex(ValueError, "real one-page Starter"):
            self.site.starter_experience(self.planned)

    def test_phone_crop_is_local_and_retains_alt_and_caption(self):
        self.site.pages[0]["image"]["mobile_asset"] = "crop"
        self.site.image = Mock(side_effect=lambda asset: "/assets/" + asset + ".webp")
        self.site.starter_experience(self.planned)
        markup = self.site.figure({"asset": "job", "mobile_asset": "crop", "alt": "Crew at work",
                                   "size": [900, 600], "caption_fact": "proof"})
        self.assertIn('<picture><source media="(max-width: 640px)" srcset="/assets/crop.webp">', markup)
        self.assertIn('src="/assets/job.webp" alt="Crew at work"', markup)
        self.assertIn("</picture><figcaption>Verified work context</figcaption>", markup)

    def test_proof_escapes_private_ledger_text(self):
        markup = starter_parts.starter_proof("A < B & C")
        self.assertIn("A &lt; B &amp; C", markup)
        self.assertIn('aria-labelledby="starter-proof-title"', markup)
