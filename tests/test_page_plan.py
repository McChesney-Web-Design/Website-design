"""Internal route-plan unit tests, not evidence about a real client's conversions."""
import unittest
from components import page_plan_parts, site_parts


class PagePlanTests(unittest.TestCase):
    def setUp(self):
        self.routes = ["/", "/work/", "/contact/"]
        self.fact_ids = {"area", "title", "scope", "scale"}
        self.photo = {"asset": "job", "alt": "Reviewed work scene", "size": [900, 600]}
        self.config = {"journey": "planned-project", "coverage_fact": "area", "routes": [
            {"path": "/", "task": "See capability", "next_route": "/work/",
             "proof": {"kind": "capability", "title_fact": "title", "description_fact": "scope"}},
            {"path": "/work/", "task": "See work",
             "proof": {"kind": "project", "title_fact": "title", "description_fact": "scope", "image": self.photo}},
            {"path": "/contact/", "task": "Contact the team"},
        ]}

    def fact(self, fid, field=None):
        if fid not in self.fact_ids or (field and (field, fid) != ("service_area", "area")):
            raise ValueError("Missing verified fact")
        return fid + " <evidence>"

    def asset(self, asset, role):
        if (asset, role) != ("job", "company-photo"):
            raise ValueError("Not authentic company media")

    def compile(self, config=None):
        return page_plan_parts.compile_plan(self.config if config is None else config,
                                            self.routes, "/contact/", self.fact, self.asset)

    def test_ctas_are_text_only_and_keep_destinations(self):
        brand = {"mark": "X", "name": "Fixture", "tagline": "Local work",
                 "contact": "/contact/#estimate", "cta": "Request an estimate"}
        cases = (
            site_parts.nav(brand, [("/", "Home")], "/", "field"),
            site_parts.hero("Local", "Work", "Details", "Request an estimate", "/contact/#estimate", ""),
            site_parts.service_rows([{"title": "Turf", "description": "Details", "href": "/work/"}]),
            site_parts.estimate_panel(["Turf"]),
            site_parts.cta("Contact", "Details", "Request an estimate", "/contact/#estimate"),
            page_plan_parts.end_section("Request an estimate", "/contact/#estimate"),
        )
        for markup in cases:
            self.assertNotIn("↗", markup)
        self.assertIn('href="/contact/#estimate"', cases[-1])
        self.assertIn('id="estimate-action"', cases[3])

    def test_legacy_has_no_plan(self):
        self.assertIsNone(page_plan_parts.compile_plan(None, self.routes, "/contact/", self.fact, self.asset))

    def test_commercial_route_orders_case_before_estimating(self):
        self.config["journey"] = "commercial-estimating"
        plan = self.compile()
        self.assertEqual(plan["cta"], "Contact estimating")
        self.assertEqual(plan["routes"]["/"]["next_route"], "/work/")
        self.assertEqual(plan["routes"]["/work/"]["next_route"], "/contact/")
        self.config["routes"][0].pop("next_route")
        with self.assertRaisesRegex(ValueError, "capability to actual project"):
            self.compile()

    def test_inspection_requires_checked_evidence_and_sets_label(self):
        self.config["journey"] = "inspection"
        with self.assertRaisesRegex(ValueError, "what the crew checks"):
            self.compile()
        self.config["routes"][0]["proof"]["kind"] = "inspection"
        self.assertEqual(self.compile()["cta"], "Request an inspection")

    def test_invalid_handoff_cycle_and_unapproved_route_are_rejected(self):
        self.config["routes"][1]["next_route"] = "/"
        with self.assertRaisesRegex(ValueError, "cycle"):
            self.compile()
        self.config["routes"][1]["next_route"] = "https://elsewhere.example"
        with self.assertRaisesRegex(ValueError, "Invalid next route"):
            self.compile()

    def test_project_requires_verified_fact_and_actual_asset(self):
        proof = self.config["routes"][1]["proof"]
        proof["description_fact"] = "unverified"
        with self.assertRaisesRegex(ValueError, "Missing verified fact"):
            self.compile()
        proof["description_fact"] = "scope"
        self.photo["asset"] = "stock"
        with self.assertRaisesRegex(ValueError, "Not authentic"):
            self.compile()

    def test_render_escapes_evidence_and_has_static_inquiry_link(self):
        plan = self.compile()
        html = page_plan_parts.proof_section(plan["routes"]["/work/"]["proof"], lambda _: "<figure></figure>")
        self.assertIn("title &lt;evidence&gt;", html)
        self.assertIn("<figure>", html)
        self.assertNotIn("See work", html)
        self.assertIn('href="/contact/#estimate"', page_plan_parts.end_section(plan["cta"], "/contact/#estimate"))
