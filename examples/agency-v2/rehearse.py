#!/usr/bin/env python3
"""Exercise a substantial new project and a scoped revision in an isolated fixture.

Optional browser evidence comes from the same fixture build in the workflow.
No live business, publication, data collection or fake measured score.
"""
from datetime import date
import argparse
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts import project_workflow as wf, site_inventory as inventory, agency_learning as learning, check_private_demo, resource_library as resources
from build import build


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def rehearse(workspace, browser_report=None):
    ws = wf.private_workspace(workspace)
    ws.mkdir(parents=True, exist_ok=True)
    source = ws / "source"
    source.mkdir()
    (source / "brief.md").write_text("Fictional agency exercise; excavation, grading, septic; all imagery is original illustration. No real projects, phone, licensed status or location claimed.\n")
    shutil.copyfile(ROOT / "examples/agency-v2/build.py", source / "build.py")
    shutil.copytree(ROOT / "components", source / "components", ignore=shutil.ignore_patterns("__pycache__"))
    s = wf.new_state("Ridge & Grade (fictional)", "agency-practice", "new", "", "excavation", "fictional", "new", None)
    now = date.today().isoformat()
    s["sources"] = [{"id": "brief", "reference": "source/brief.md", "reviewed_on": now}]
    s["facts"] = [
        {"id": "fictional", "field": "business_name", "value": "Ridge & Grade (fictional)", "status": "verified", "source_ids": ["brief"]},
        {"id": "priority", "field": "priority_services", "value": ["excavation", "grading", "septic"], "status": "verified", "source_ids": ["brief"]}
    ]
    initial = wf.make_plan(s, ws)
    # Exercise the same catalog and rights/hash validation used by real projects.
    # The fictional CI fixture intentionally has no private library access.
    wf.save(ws, s)
    matches = resources.search([resources.PUBLIC], "hero", "construction", "python-static")
    assert any(row["id"] == "original-static-starter" and row["version"] == "1.0.0" for row in matches)
    selected = resources.vendor([resources.PUBLIC], "original-static-starter", "1.0.0",
                                ws, "vendor/agency", "python-static")
    for item in selected["files"]:
        original = Path(item["path"]).relative_to("vendor/agency/original-static-starter/1.0.0")
        assert wf.hash_file(source / original) == item["sha256"]
    resources.review(ws, {"access": "private-unavailable", "features": [{
        "feature": "static site components", "query": "hero", "decision": "reuse",
        "reason": "The fixture uses the same hash-verified original component files.",
        "resource_id": "original-static-starter", "version": "1.0.0"
    }]})
    s = wf.read(ws)
    seo = build(ws / "site", "field")
    s["scope"]["routes"] = sorted(seo)
    s["routes"] = [{"path": p, "decision": "add", "files": ["site/" + p.lstrip("/") + "index.html"]} for p in seo]
    s["industry"] = {"reference": "knowledge/industries/construction.md", "reviewed_on": now}
    s["brand"] = {"identity": "Fictional field-note design, original wordmark; no real logo implied", "palette": ["#293326", "#f3efe4", "#efb849"], "type": "Arial/system"}
    s["assets"] = [{"id": "field-plan", "reference": "source/components/field-plan.svg", "rights": "illustration", "rights_evidence": "Original toolkit SVG", "kind": "illustration", "used": True, "presented_as_actual": False}]
    s["discovery"] = {"status": "Fictional brief sufficient for practice; no real owner or production scope"}
    s["seo"]["pages"] = list(seo.values())
    s["creative"] = {"thesis": "Industrial field editorial", "signature": "Survey illustration and numbered scope rows", "tokens": s["brand"]["palette"], "mobile": "Stacked hierarchy, wrapped nav"}
    fingerprints = json.loads((ROOT / "knowledge/design/fingerprints.json").read_text())["examples"]
    s["creative"]["fingerprint"] = fingerprints[0]
    assert not wf.compare_design(fingerprints[0], fingerprints)["comparisons"][0]["review_suggested"]
    s["claims"] = [{"id": "fictional-disclosure", "kind": "business", "text": "Fictional agency design example", "status": "verified", "fact_ids": ["fictional"], "routes": list(seo), "used": True}]
    s["content"] = {"status": "Fictional trade concepts; no real credentials, experiences or delivery promises"}
    s["implementation"] = {"output_dir": "site", "source_files": ["source"],
                           "shared_files": ["source/components/base.css", "source/components/field.css"], "routes": list(seo)}
    for stage in ("intake", "research", "industry", "brand", "discovery", "seo", "direction", "content", "build"):
        wf.record_stage(s, ws, stage)
    if wf.issue_list(s):
        raise AssertionError(wf.issue_list(s))
    static = check_private_demo.check(ws / "site", served=True)
    seo_result = inventory.seo_check(ws / "site", s)
    assert static["status"] == "pass" and seo_result["passed"], (static, seo_result)
    report = {"offline": static, "seo": seo_result, "browser": None}
    s["qa"]["dimensions"] = {key: {"points": None, "note": "Not scored by automated fixture"} for key in wf.WEIGHTS}
    for gate in ("build", "links", "images", "metadata"):
        s["qa"]["gates"][gate] = {"status": "pass", "evidence": ["evidence/qa-report.json"]}
    # Fictional content and asset rights were inspected as part of the fixture.
    s["qa"]["gates"]["claims"] = {"status": "pass", "evidence": ["source/brief.md", "claim ledger"]}
    if browser_report:
        rendered = json.loads(Path(browser_report).read_text())
        assert rendered["passed"] and len(rendered["pages"]) == len(seo) * 3 and rendered["inquiry"] == "passed", rendered
        evidence = ws / "evidence"
        evidence.mkdir(exist_ok=True)
        shutil.copyfile(browser_report, evidence / "browser-report.json")
        report["browser"] = rendered
        for gate in ("functionality", "overflow", "navigation", "forms", "accessibility", "preview_privacy"):
            s["qa"]["gates"][gate] = {"status": "pass", "evidence": ["evidence/browser-report.json"]}
        s["preview"] = {"method": "loopback", "privacy_verified": True, "review_status": "Fictional loopback browser tests; no public preview"}
    else:
        s["preview"] = {"method": "not-available", "privacy_verified": False, "review_status": "Static evidence only; rendered browser required"}
    s["critique"] = {"summary": "Rendered judgment is separate from automated tests"}
    wf.record_stage(s, ws, "critique", status="blocked", note="Automated rehearsal cannot award human/AI visual judgment; inspect actual screenshots separately.")
    write_json(ws / "evidence/qa-report.json", report)
    wf.record_stage(s, ws, "qa")
    wf.record_stage(s, ws, "preview", extras=["evidence/browser-report.json"] if browser_report else [])
    # A real observation, not invented owner feedback; action is an explicitly
    # proposed extension. Existing regression and deterministic checks are reused.
    s["learning"]["events"].append({"id": "controlled", "type": "completion", "summary": "Completed fictional local fixture."})
    wf.save(ws, s)
    review = {
        "event": "completion", "summary": "Substantial fictional rehearsal saved expected stages and validated route/SEO integrity.",
        "no_reusable_lesson": False,
        "checklist": {"state": "Validated private fixture", "feedback": "No real client feedback", "technical": "Static check and metadata consistency verified",
                      "design": "Field editorial; visual judgment separate", "mistakes": "Existing link and claim regressions cover known pilot failures",
                      "validation": "See QA report and executable tests", "research": "Reused industry reference", "privacy": "Fictional isolated local fixture",
                      "pending_proposals": "Consider future real-world calibration only with authorization"},
        "lessons": [{"id": "fixture-calibration", "classification": "hypothesis", "visibility": "agency",
                     "topics": ["visual", "qa"], "industries": ["construction"], "summary": "Test component differentiation against real permitted photography in the next paid project.",
                     "cause": "This fictional example uses illustrative diagrams, not actual client images.",
                     "conditions": "Actual client photo permissions and approved scope", "limitations": "No claim that the fixture predicts real conversion",
                     "evidence": ["evidence/qa-report.json"], "action": {"target": "workflows/quality-and-creative.md", "status": "proposed"}}]
    }
    learning.closeout(s, ws, review)
    resumed = wf.make_plan(wf.read(ws), ws, task="resume")
    reused = {x["stage"] for x in resumed["steps"] if x["action"] == "reuse"}
    assert {"intake", "research", "industry", "brand", "discovery", "seo", "direction", "content", "build", "qa"} <= reused, resumed
    revision = wf.make_plan(s, ws, task="revision", category="image", changed=["site/index.html"], routes=["/"])
    assert revision["affected_routes"] == ["/"] and not any(x["stage"] in {"research", "discovery", "closeout"} for x in revision["steps"])
    assert not wf.make_plan(s, ws, task="launch")["steps"][0]["action"] == "run"
    return {"initial_stages": len(initial["steps"]), "resumed_reused": sorted(reused),
            "revision_stages": [x["stage"] for x in revision["steps"]], "revision_routes": revision["affected_routes"],
            "offline_pages": static["counts"]["pages"], "local_references": static["counts"]["local_references"], "seo_pass": seo_result["passed"],
            "browser_checks": len(report["browser"]["pages"]) if browser_report else 0,
            "scorecard": wf.evaluate_scorecard(s["qa"]), "closeout": s["learning"]["closeout"], "launch": "blocked (fictional)"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser-report", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="agency-v2-fixture-") as temp:
        print(json.dumps(rehearse(Path(temp) / "project", args.browser_report), indent=2))
