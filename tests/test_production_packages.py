import copy
import json
import tempfile
import unittest
from pathlib import Path

from examples.production import rehearse
from scripts import (
    build_client_site,
    commercial_packages as packages,
    import_reviewed_research,
    maintenance_handoff,
    project_workflow as planner,
    sales_kit,
)


class ProductionPackagesTest(unittest.TestCase):
    def test_paid_candidate_uses_only_the_approved_contact_and_stays_noindex(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "client"
            config, _, _ = rehearse.prepare(workspace, "starter")
            config["production_contact_fact"] = "contact"
            with self.assertRaisesRegex(ValueError, "approved paid scope"):
                build_client_site.SiteBuild(workspace, config, "paid-candidate")
            state = planner.read(workspace)
            state["project"]["purpose"] = "paid"
            state["project"]["production_origin"] = "https://fixture.example"
            state["approvals"].update(scope={"status": "approved"}, content={"status": "approved"})
            state["facts"] += [
                {"id": "schema-name", "field": "business_name", "value": state["project"]["name"],
                 "status": "verified", "source_ids": ["fixture"]},
                {"id": "schema-type", "field": "seo.business_type", "value": "LocalBusiness",
                 "status": "verified", "source_ids": ["fixture"]},
            ]
            state["seo"]["pages"][0]["canonical"] = "https://fixture.example/"
            config["business_schema"] = {"name_fact": "schema-name", "type_fact": "schema-type"}
            state["facts"].append({"id": "contact", "field": "contact.email", "value": "fixture@example.invalid",
                                   "status": "verified", "source_ids": ["fixture"]})
            planner.save(workspace, state)
            with self.assertRaisesRegex(ValueError, "exact verified production contact"):
                build_client_site.SiteBuild(workspace, config, "paid-candidate")
            state["approvals"]["production_contact"] = {"status": "approved", "fact_id": "contact",
                                                         "fact_sha256": planner.digest(state["facts"][-1])}
            planner.save(workspace, state)
            builder = build_client_site.SiteBuild(workspace, config, "paid-candidate")
            markup = builder.page(config["pages"][0], "", "")
            self.assertIn('href="mailto:fixture@example.invalid"', markup)
            self.assertIn('content="noindex,nofollow"', markup)
            self.assertNotIn("Unofficial website demonstration", markup)
            self.assertNotIn("<form", markup)
            self.assertNotIn("/assets/estimate.js", markup)
            self.assertIn('"@type": "LocalBusiness"', markup)
            self.assertIn('"url": "https://fixture.example/"', markup)
            self.assertNotIn('aggregateRating', markup)
            state["facts"][-1]["value"] = "unapproved-change@example.invalid"
            planner.save(workspace, state)
            with self.assertRaisesRegex(ValueError, "changed"):
                build_client_site.SiteBuild(workspace, config, "paid-candidate")

    def test_service_area_requires_visible_local_evidence_and_cannot_be_repeated(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "client"
            config, _, _ = rehearse.prepare(workspace, "signature")
            area = config["pages"][-1]
            area["sections"][0]["facts"].remove("coverage")
            builder = build_client_site.SiteBuild(workspace, config)
            with self.assertRaisesRegex(ValueError, "Show verified local coverage"):
                builder.page(area, "", "")
            config["pages"].append({**area, "path": "/cedar-plain-duplicate/"})
            with self.assertRaisesRegex(ValueError, "distinct evidenced service area"):
                build_client_site.SiteBuild(workspace, config)

    def test_reviewed_research_import_is_selective_idempotent_and_preserves_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            state = planner.new_state("Fixture", "fixture", "new", "", "landscaping", "presales", "new", None, "starter")
            planner.save(workspace, state)
            research = workspace / "research"
            research.mkdir()
            (research / "SOURCE-MANIFEST.csv").write_text(
                "source_id,url,accessed_on\ns1,https://fixture.example/about,2026-12-03\n")
            (research / "CLAIMS.csv").write_text(
                "claim_id,claim,status,source_ids,owner_action\n"
                "c1,Planning consultations,verified,s1,none\n"
                "c2,Video footage available,unknown,s1,\n")
            mapping = workspace / "mapping.json"
            choice = {"claim_id": "c1", "fact_id": "service", "field": "services"}
            selected = {"project_id": "fixture", "reviewed": True, "facts": [choice]}
            mapping.write_text(json.dumps(selected))
            preview = import_reviewed_research.import_reviewed(workspace, "research", "mapping.json")
            self.assertEqual(preview["new_records"]["facts"], 1)
            self.assertEqual(planner.read(workspace)["facts"], [])
            result = import_reviewed_research.import_reviewed(workspace, "research", "mapping.json", apply=True)
            self.assertEqual(result["new_records"], {"facts": 1, "sources": 1})
            repeated = import_reviewed_research.import_reviewed(workspace, "research", "mapping.json", apply=True)
            self.assertEqual(repeated["new_records"], {"facts": 0, "sources": 0})
            choice["value"] = "consultations"
            mapping.write_text(json.dumps(selected))
            with self.assertRaisesRegex(ValueError, "entire verified claim"):
                import_reviewed_research.import_reviewed(workspace, "research", "mapping.json", apply=True)
            choice.update(claim_id="c2")
            mapping.write_text(json.dumps(selected))
            with self.assertRaisesRegex(ValueError, "Only a verified"):
                import_reviewed_research.import_reviewed(workspace, "research", "mapping.json", apply=True)
            self.assertEqual(len(planner.read(workspace)["facts"]), 1)

    def test_scope_routes_full_starter_without_making_an_audit_a_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = planner.new_state("Fixture", "fixture", "new", "", "landscaping", "presales", "new", None,
                                      packages.from_request("Build a Starter website for Fixture"))
            self.assertEqual(state["mode"], "express")
            plan = planner.make_plan(state, Path(tmp))
            self.assertEqual(plan["commercial_package"]["max_pages"], 1)
            self.assertIn("pitch", [step["stage"] for step in plan["steps"]])
            self.assertIn("closeout", [step["stage"] for step in plan["steps"]])
            audit = planner.make_plan(state, Path(tmp), task="audit")
            self.assertNotIn("build", [step["stage"] for step in audit["steps"]])

    def test_upgrade_uses_requested_package_and_scoped_revision_keeps_research_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            request = "Upgrade our Starter website to Professional"
            self.assertEqual(packages.from_request(request), "professional")
            pro = packages.specification("professional")
            signature = packages.specification("signature")
            self.assertTrue(set(pro["features"]).issubset(signature["features"]))
            self.assertEqual((signature["introductory_price"], signature["standard_price"]), (1499, 2500))
            state = planner.new_state("Fixture", "fixture", "new", "", "landscaping", "paid", "new", None, "professional")
            state["routes"] = [{"path": "/", "decision": "preserve"}]
            plan = planner.make_plan(state, Path(tmp), task="revision", category="typography", routes=["/"])
            self.assertNotIn("research", [step["stage"] for step in plan["steps"]])
            self.assertEqual(plan["affected_routes"], ["/"])

    def test_assembly_rejects_extra_routes_unverified_copy_and_changed_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "client"
            config, _, _ = rehearse.prepare(workspace, "starter")
            state = planner.read(workspace)
            state["scope"]["routes"].append("/services/")
            self.assertTrue(any("allows 1" in text for text in planner.issue_list(state)))
            state["scope"]["routes"].pop()
            next(fact for fact in state["facts"] if fact["id"] == "summary")["status"] = "reported"
            planner.save(workspace, state)
            builder = build_client_site.SiteBuild(workspace, config)
            with self.assertRaisesRegex(ValueError, "Verified text evidence"):
                builder.page(config["pages"][0], "", "")
            (workspace / "illustration-after.png").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "digest"):
                builder.image("after")

    def test_sales_first_site_uses_reviewed_captures_and_never_invents_original(self):
        root = Path(__file__).resolve().parents[1]
        packet = json.loads((root / "templates/sales-evidence.json").read_text())
        packet.update(project_kind="new", package="starter", preview_url="https://fixture.example/",
                      original_url="", release="b" * 40, comparisons=[])
        packet["captures"] = [{"viewport": "1440x900", "file": "desktop.png", "release": packet["release"],
                               "preview_url": packet["preview_url"], "sha256": "c" * 64}]
        sales_kit.validate(packet)
        bad = copy.deepcopy(packet)
        bad["original_url"] = "https://not-an-original.example/"
        with self.assertRaisesRegex(ValueError, "cannot claim an original"):
            sales_kit.validate(bad)
        bad = copy.deepcopy(packet)
        bad["captures"][0]["release"] = "d" * 40
        with self.assertRaisesRegex(ValueError, "exact release"):
            sales_kit.validate(bad)
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            (workspace / "desktop.png").write_bytes(b"wrong bytes")
            (workspace / "sales.json").write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, "does not match recorded digest"):
                sales_kit.render(workspace / "sales.json", workspace / "sales")

    def test_maintenance_contract_does_not_autoenroll_or_accept_unverified_plan(self):
        state = planner.new_state("Fixture", "fixture", "new", "", "landscaping", "fictional", "new", None, "starter")
        evidence = {
            "repository": "https://github.com/McChesney-Web-Design/fixture-website",
            "production_origin": "https://fixture.example", "worker_project_id": "fixture-worker", "deployment_id": "fixture-release",
            "deployed_commit": "a" * 40, "launch_date": "2026-12-03", "framework": "static",
            "build_command": "fixture build", "test_command": "fixture test", "resources": [],
            "configuration": {"form": "offline demo only", "analytics": "none", "seo": "fictional"},
            "paths": {"content": ".agency/site.json", "media": "assets", "seo": ".agency/seo.json", "recovery": "docs/recovery.md"},
            "allowed_changes": ["copy"], "requires_approval": ["publishing"], "limitations": ["fictional metadata"],
        }
        with self.assertRaisesRegex(ValueError, "fixture mode"):
            maintenance_handoff.build_manifest(state, evidence)
        manifest = maintenance_handoff.build_manifest(state, evidence, fixture=True)
        self.assertEqual(manifest["onboarding"], "review-required")
        self.assertEqual(manifest["included_defect_support"]["through"], "2027-01-01")
        self.assertIsNone(manifest["subscription"])
        evidence["maintenance_subscription"] = "business"
        with self.assertRaisesRegex(ValueError, "independently verified"):
            maintenance_handoff.build_manifest(state, evidence, fixture=True)


if __name__ == "__main__":
    unittest.main()
