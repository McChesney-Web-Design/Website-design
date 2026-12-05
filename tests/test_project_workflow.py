from datetime import date, timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import project_workflow as wf
from scripts import check_skills


TODAY = date(2026, 11, 30)


def state(kind="existing", purpose="presales", industry="excavation"):
    s = wf.new_state("Fictional Practice", "fictional", kind, "https://example.com" if kind == "existing" else "",
                     industry, purpose, "redesign" if kind == "existing" else "new", None)
    s["sources"] = [{"id": "brief", "reference": "private/brief.md", "reviewed_on": TODAY.isoformat()}]
    s["facts"] = [{"id": "name", "field": "business_name", "status": "verified", "value": "Fictional Practice", "source_ids": ["brief"]},
                  {"id": "service", "field": "priority_services", "status": "verified", "value": ["Excavation"], "source_ids": ["brief"]}]
    s["routes"] = [{"path": "/", "decision": "preserve", "files": ["site/home.css"]},
                   {"path": "/services/", "decision": "preserve", "files": ["site/services.css"]}]
    s["scope"]["routes"] = ["/", "/services/"]
    return s


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.workspace = Path(self.tmp.name) / "project"
        self.workspace.mkdir()
        self.state = state()

    def plan(self, **kwargs):
        return wf.make_plan(self.state, self.workspace, today=TODAY, **kwargs)

    def test_config_is_topological_and_targets_exist(self):
        names = set()
        for stage in wf.CONFIG["stages"]:
            self.assertTrue(set(stage["depends"]) <= names, stage["id"])
            names.add(stage["id"])
            for path in stage["references"]:
                self.assertTrue((wf.ROOT / path).exists(), path)
            for skill in stage["skills"] + stage.get("optional_skills", []):
                self.assertTrue((wf.ROOT / ".agents/skills" / skill / "SKILL.md").exists(), skill)

    def test_official_skill_creator_routed_and_vendor_protected(self):
        sources = json.loads((wf.ROOT / "sources.json").read_text())["sources"]
        self.assertIn("skill-creator", check_skills.ensure_separate_imports(sources))
        with self.assertRaises(ValueError):
            check_skills.ensure_separate_imports([{"skills": ["redesign-website"]}])
        with self.assertRaises(ValueError):
            check_skills.ensure_separate_imports([{"skills": ["one"]}, {"skills": ["one"]}])
        for path in ("AGENTS.md", ".agents/skills/website-agency/SKILL.md", ".agents/skills/agency-continuous-improvement/SKILL.md"):
            self.assertIn("skill-creator", (wf.ROOT / path).read_text())
        self.assertNotIn("skill-engineering", check_skills.OWNED_SKILLS)

    def test_unchanged_blocker_does_not_repeat_until_retry(self):
        wf.record_stage(self.state, self.workspace, "industry", status="blocked", note="No relevant source", today=TODAY)
        stages = {x["stage"]: x for x in self.plan()["steps"]}
        self.assertEqual(stages["industry"]["action"], "blocked")
        self.assertEqual({x["stage"]: x for x in self.plan(retry_blocked=True)["steps"]}["industry"]["action"], "run")

    def test_professional_default_full_and_preserve(self):
        plan = self.plan()
        self.assertEqual(plan["mode"], "professional")
        self.assertTrue({"baseline", "build", "qa", "preview", "pitch", "closeout"} <= {x["stage"] for x in plan["steps"]})
        self.assertIn("preserve-before-improving", {x["id"] for x in plan["relevant_lessons"]})

    def test_audit_only_and_express(self):
        plan = self.plan(task="audit")
        self.assertEqual(plan["mode"], "express")
        self.assertEqual([x["stage"] for x in plan["steps"]], ["intake", "research", "industry", "audit"])
        self.assertEqual(plan["soft_budgets"]["inventory_pages"], 8)

    def test_new_site_skips_reconstruction(self):
        self.state = state(kind="new")
        steps = [x["stage"] for x in self.plan()["steps"]]
        self.assertNotIn("audit", steps)
        self.assertNotIn("baseline", steps)
        self.assertIn("build", steps)

    def test_unrelated_industry_does_not_load_construction_knowledge(self):
        self.state = state(kind="new", industry="florist")
        result = self.plan()
        refs = {p for step in result["steps"] for p in step.get("references", [])}
        self.assertNotIn("knowledge/industries/construction.md", refs)
        self.assertNotIn("knowledge/design/benchmarks.md", refs)
        ids = {x["id"] for x in result["relevant_lessons"]}
        self.assertNotIn("noinvented-trade-claims", ids)
        self.assertNotIn("verify-current-journeys", ids)
        self.assertNotIn("preserve-before-improving", ids)

    def test_declared_design_traits_distinguish_component_variants(self):
        refs = json.loads((wf.ROOT / "knowledge/design/fingerprints.json").read_text())["examples"]
        comparison = wf.compare_design(refs[0], refs)["comparisons"][0]
        self.assertFalse(comparison["review_suggested"])
        self.assertTrue(comparison["shared_components"])
        self.assertEqual(comparison["matching_traits"], [])
        clone = {**refs[0], "id": "new-design"}
        self.assertTrue(wf.compare_design(clone, refs)["comparisons"][0]["review_suggested"])

    def test_flagship_only_explicit(self):
        self.assertEqual(self.plan(mode="flagship")["soft_budgets"]["competitors"], 5)
        self.assertEqual(self.plan()["soft_budgets"]["competitors"], 3)

    def test_rebrand_blocked_without_explicit_approval(self):
        self.state["project"]["redesign_level"] = "rebrand"
        steps = {x["stage"]: x["action"] for x in self.plan()["steps"]}
        self.assertEqual(steps["direction"], "blocked")
        self.assertEqual(steps["build"], "blocked")

    def test_research_reuse_fresh_and_scope_upgrade(self):
        wf.record_stage(self.state, self.workspace, "intake", today=TODAY)
        wf.record_stage(self.state, self.workspace, "research", mode="express", today=TODAY)
        plan = self.plan(task="audit")
        self.assertEqual({x["stage"]: x["action"] for x in plan["steps"]}["research"], "reuse")
        self.assertEqual({x["stage"]: x["action"] for x in self.plan()["steps"]}["research"], "run")

    def test_date_and_source_expiration(self):
        wf.record_stage(self.state, self.workspace, "intake", today=TODAY)
        wf.record_stage(self.state, self.workspace, "research", today=TODAY)
        self.assertTrue(wf.status_of(self.state, self.workspace, "research", "professional", TODAY)[0])
        self.assertFalse(wf.status_of(self.state, self.workspace, "research", "professional", TODAY + timedelta(days=90))[0])
        self.state["sources"][0]["reviewed_on"] = (TODAY - timedelta(days=100)).isoformat()
        self.assertFalse(wf.status_of(self.state, self.workspace, "research", "professional", TODAY)[0])

    def test_owner_fact_update_does_not_repeat_external_research(self):
        wf.record_stage(self.state, self.workspace, "intake", today=TODAY)
        wf.record_stage(self.state, self.workspace, "research", today=TODAY)
        self.state["facts"][1]["value"] = ["Grading"]
        self.assertTrue(wf.status_of(self.state, self.workspace, "research", "professional", TODAY)[0])

    def test_required_artifact_and_hash(self):
        self.state["preservation"] = [{"decision": "preserve", "reason": "works", "evidence": "capture"}]
        with self.assertRaises(ValueError):
            wf.record_stage(self.state, self.workspace, "audit", today=TODAY)
        evidence = self.workspace / "evidence"
        evidence.mkdir()
        inventory = evidence / "inventory.json"
        inventory.write_text("{}")
        wf.record_stage(self.state, self.workspace, "audit", today=TODAY)
        self.assertTrue(wf.status_of(self.state, self.workspace, "audit", "professional", TODAY)[0])
        inventory.write_text('{"changed":true}')
        self.assertFalse(wf.status_of(self.state, self.workspace, "audit", "professional", TODAY)[0])

    def test_revision_minimal_and_shared_widening(self):
        plan = self.plan(task="revision", category="typography", changed=["site/home.css"], routes=["/"])
        self.assertEqual(plan["affected_routes"], ["/"])
        self.assertEqual(set(x["stage"] for x in plan["steps"]), {"build", "critique", "qa", "preview"})
        self.assertNotIn("closeout", [x["stage"] for x in plan["steps"]])
        self.state["implementation"]["shared_files"] = ["site/shared.css"]
        broad = self.plan(task="revision", category="typography", changed=["site/shared.css"])
        self.assertEqual(set(broad["affected_routes"]), {"/", "/services/"})
        self.assertIn("all-navigation", self.plan(task="revision", category="navigation")["checks"])

    def test_significant_event_triggers_learning_not_full_audit(self):
        self.state["learning"]["events"] = [{"id": "e1", "type": "significant-problem", "summary": "resolved"}]
        stages = [s["stage"] for s in self.plan(task="revision", category="form")["steps"]]
        self.assertIn("closeout", stages)
        self.assertNotIn("research", stages)

    def test_discovery_skips_known_and_handles_conflict(self):
        self.assertNotIn("priority_services", {x["field"] for x in wf.initial_questions(self.state, 50)})
        self.state["facts"].append({"id": "conflict", "field": "priority_services", "status": "contradictory", "value": "Unclear", "source_ids": []})
        self.assertIn("priority_services", {x["field"] for x in wf.initial_questions(self.state, 50)})
        self.state["project"]["purpose"] = "paid"
        self.assertTrue(wf.initial_questions(self.state)[0]["blocking"])

    def test_claims_and_unknown_asset_rights(self):
        self.state["facts"].append({"id": "trade", "field": "typical_service", "status": "industry", "value": "Typical", "source_ids": ["brief"]})
        self.state["claims"] = [{"id": "bad", "kind": "business", "text": "We do it", "fact_ids": ["trade"], "routes": ["/"], "status": "verified", "used": True}]
        self.assertTrue(any("verified claim" in x for x in wf.issue_list(self.state)))
        self.state["claims"][0].update(status="unresolved")
        self.state["assets"] = [{"id": "photo", "rights": "unknown", "reference": "unknown.jpg", "kind": "photo", "used": True}]
        self.assertTrue(any("Asset rights" in x for x in wf.launch_issues(self.state, self.workspace)))

    def test_responsive_motion_is_mandatory(self):
        q = {"gates": {name: {"status": "pass", "evidence": ["test report"]} for name in wf.GATES}, "dimensions": {}}
        del q["gates"]["responsive_motion"]
        self.assertIn("responsive_motion", wf.evaluate_scorecard(q)["unpassed_gates"])
        q["gates"]["responsive_motion"] = {"status": "na", "evidence": ["small screen"]}
        with self.assertRaises(ValueError):
            wf.evaluate_scorecard(q)

    def test_scorecard_cannot_override_failed_gates(self):
        q = {"gates": {}, "dimensions": {}}
        self.assertIsNone(wf.evaluate_scorecard(q)["score"])
        q["dimensions"] = {name: {"points": points, "kind": "judgment", "evidence": ["actual report"]} for name, points in wf.WEIGHTS.items()}
        q["gates"] = {name: {"status": "pass", "evidence": ["actual report"]} for name in wf.GATES}
        q["gates"]["links"] = {"status": "fail"}
        self.assertEqual(wf.evaluate_scorecard(q)["score"], 100)
        self.assertFalse(wf.evaluate_scorecard(q)["professional_target_met"])
        q["gates"]["links"] = {"status": "pass"}
        with self.assertRaises(ValueError):
            wf.evaluate_scorecard(q)

    def test_build_digest_and_launch_gate(self):
        self.state["project"]["purpose"] = "fictional"
        site = self.workspace / "site"
        site.mkdir()
        (site / "index.html").write_text("<h1>Example</h1>")
        source = self.workspace / "source.txt"
        source.write_text("first")
        self.state["implementation"] = {"output_dir": "site", "source_files": ["source.txt"], "shared_files": [], "routes": ["/"]}
        self.state["resource_reuse"]["review"] = {"access": "private-unavailable", "features": [], "reason": "Fictional fixture has no reusable features"}
        wf.record_stage(self.state, self.workspace, "build", today=TODAY)
        self.assertTrue(wf.status_of(self.state, self.workspace, "build", "professional", TODAY)[0])
        source.write_text("changed")
        self.assertFalse(wf.status_of(self.state, self.workspace, "build", "professional", TODAY)[0])
        self.assertTrue(self.plan(task="launch")["launch_blockers"])

    def test_path_isolation_and_manifest_roundtrip(self):
        wf.save(self.workspace, self.state)
        self.assertEqual(wf.read(self.workspace), self.state)
        with self.assertRaises(ValueError):
            wf.private_workspace(wf.ROOT)
        with self.assertRaises(ValueError):
            wf.hash_artifact(self.workspace, "../not-private")

    def test_budget_proxies_are_not_credit_estimates(self):
        self.state["usage"]["counts"]["competitors"] = 4
        plan = self.plan()
        self.assertEqual(plan["budget_overruns"]["competitors"]["soft_limit"], 3)
        self.assertIn("not credits", plan["usage_note"])


if __name__ == "__main__":
    unittest.main()
