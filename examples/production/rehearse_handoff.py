#!/usr/bin/env python3
"""Test a fictional maintenance handoff and an authorized photo update without external writes."""
import argparse
from copy import deepcopy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from examples.production.rehearse import fixture_image
from scripts import build_client_site, maintenance_handoff, project_workflow as project, site_inventory


def run(workspace, attachments):
    state = project.read(workspace)
    if state["project"]["purpose"] != "fictional" or state["scope"]["package"] != "starter":
        raise ValueError("Run this only against the fictional Starter rehearsal")
    evidence = {
        "repository": "https://github.com/McChesney-Web-Design/fictional-alder-starter-website",
        "production_origin": "https://alder.example", "worker_project_id": "alder-fixture",
        "deployment_id": "simulated-alder-deployment", "deployed_commit": "a" * 40,
        "launch_date": "2026-12-03", "framework": "static-html",
        "build_command": "Use scripts/build_client_site.py with the selected content config",
        "test_command": "Use check_private_demo.py and browser_qa.mjs against an isolated loopback build",
        "resources": ["headline-drop-bounce@1.0.0"],
        "configuration": {"form": "No real submission", "analytics": "None", "seo": "Noindex fixture"},
        "paths": {"content": ".agency/site.json", "media": "attachments", "seo": ".agency/project.json",
                  "recovery": ".agency/project.json"},
        "allowed_changes": ["replace-approved-local-image"],
        "requires_approval": ["release", "new-scope"],
        "limitations": ["Simulated maintenance plan, release identity and attachment intake"],
        "maintenance_subscription": "business", "subscription_verified": True,
    }
    manifest = maintenance_handoff.build_manifest(state, evidence, fixture=True)
    (workspace / ".agency/maintenance-fixture.json").write_text(json.dumps(manifest, indent=2) + "\n")

    # Actual bytes are processed from an isolated fixture directory. No Gmail
    # attachment was downloaded. The original configuration is retained.
    attachments.mkdir(exist_ok=False)
    supplied = attachments / "fictional-project-update.png"
    fixture_image(supplied, "before")
    data = supplied.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n") or len(data) > build_client_site.MAX_ASSET:
        raise ValueError("Attachment shape or size not accepted")
    local = workspace / "approved-update.png"
    with local.open("xb") as file:
        file.write(data)
    original_config = workspace / ".agency/site.json"
    config = json.loads(original_config.read_text())
    config["pages"][0]["image"]["asset"] = "maintenance-update"
    updated_config = workspace / ".agency/site-update.json"
    updated_config.write_text(json.dumps(config, indent=2) + "\n")
    revision = project.make_plan(state, workspace, task="revision", category="image", changed=["approved-update.png"], routes=["/"])
    if any(row["stage"] == "research" for row in revision["steps"]):
        raise ValueError("Incremental photo update unexpectedly repeated research")
    original_state = deepcopy(state)
    state["assets"].append({"id": "maintenance-update", "path": local.name, "kind": "illustration",
                            "rights": "original", "rights_evidence": "Agency-created fictional attachment",
                            "reference": "Simulated attachment intake", "sha256": project.hash_file(local)})
    project.save(workspace, state)
    try:
        result = build_client_site.SiteBuild(workspace, config).build(workspace / "dist-update", updated_config)
        report = site_inventory.seo_check(workspace / "dist-update", state)
        if not report["passed"]:
            raise ValueError(report["errors"])
    finally:
        project.save(workspace, original_state)
    return {"mode": "fixture", "selected_package": "starter", "fixture_subscription": manifest["subscription"],
            "changed_routes": revision["affected_routes"], "attachment_sha256": project.hash_file(local),
            "before_sha256": project.hash_artifact(workspace, "dist"), "after_sha256": result["artifact_sha256"],
            "runtime": "local-only", "onboarding": manifest["onboarding"],
            "remaining": ["Verify an authorized maintenance consumer", "Verify live attachment intake and approved deployment"]}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("workspace", type=Path)
    cli.add_argument("fixture_attachments", type=Path)
    args = cli.parse_args()
    print(json.dumps(run(project.private_workspace(args.workspace), args.fixture_attachments), indent=2))
