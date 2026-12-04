#!/usr/bin/env python3
"""Plan or apply the exact approved intake of a verified production handoff. Local registry only."""

import argparse
import fcntl
import json
import sys
from copy import deepcopy
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from operations import ops
from scripts import care_plans, maintenance_handoff, project_workflow as project


def intake_plan(registry, handoff, enrollment, fixture=False):
    maintenance_handoff.validate(handoff)
    ops.need((handoff["mode"] == "fixture") == fixture, "Fictional handoffs require explicit fixture mode")
    ops.need((registry.get("fixture_registry", False) is True) == fixture, "Registry and handoff mode must agree")
    ops.validate(registry)
    ops.need(enrollment.get("project_id") == handoff["project_id"], "Enrollment does not identify this handoff")
    ops.need(enrollment.get("handoff_sha256") == ops.digest(handoff), "Enrollment must name the exact handoff digest")
    ops.need(handoff.get("subscription") is not None and enrollment.get("subscription_verified") is True,
             "Care intake requires a separately verified subscription")
    ops.need(isinstance(enrollment.get("subscription_reference"), str) and enrollment["subscription_reference"].strip(),
             "Record a private subscription evidence reference")
    ops.need(enrollment.get("account_ownership_verified") is True, "Verify the dedicated client hosting account")
    ops.need(enrollment.get("receiver_authorized") is True, "Verify maintenance receiver is authorized")
    ops.need(enrollment.get("customer_id") == handoff.get("customer_id") or not handoff.get("customer_id"),
             "Customer ID disagrees with the production handoff")
    ops.need(ops.slug(enrollment.get("customer_id")), "Select an exact, valid customer ID")
    hostname = urlsplit(handoff["production_origin"]).hostname
    repo = urlsplit(handoff["repository"]).path.strip("/")
    agreement = care_plans.terms(handoff["subscription"], care_plans.CURRENT_VERSION)
    candidate = {
        "id": enrollment["customer_id"], "domain": hostname, "repository": repo, "status": "onboarding",
        "hosting": {"kind": "worker", "account": enrollment["cloudflare_account_id"],
                    "project": handoff["deployment"]["project_id"]},
        "paths": enrollment["monitor_paths"], "plan": handoff["subscription"], "plan_version": care_plans.CURRENT_VERSION,
        "operations": {"production_project_id": handoff["project_id"], "last_deployment": handoff["deployment"]["commit"],
                       "deployment_id": handoff["deployment"]["deployment_id"], "handoff_sha256": ops.digest(handoff),
                       "defect_support": handoff["included_defect_support"],
                       "subscription_reference": enrollment["subscription_reference"]},
    }
    existing = next((client for client in registry["clients"] if client["id"] == candidate["id"]), None)
    if existing:
        ops.need(existing == candidate, "Existing client record differs; review ownership, deployment or agreement before changes")
    else:
        updated = deepcopy(registry)
        updated["clients"].append(candidate)
        ops.validate(updated)  # Existing account, domain or repository collisions also block.
    return {"version": 1, "operation": "maintenance-intake", "mode": "fixture" if fixture else "live",
            "action": "already-registered" if existing else "add-onboarding-record",
            "registry_sha256": ops.digest(registry), "client": candidate, "terms": agreement,
            "billing_or_provider_changes": False}


def apply_to_registry(registry_path, handoff, enrollment, approved, fixture=False):
    lock_path = registry_path.with_suffix(registry_path.suffix + ".lock")
    if lock_path.is_symlink():
        raise ValueError("Registry lock cannot be a symlink")
    with lock_path.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        registry = ops.read(registry_path)
        plan = intake_plan(registry, handoff, enrollment, fixture)
        if plan["action"] == "already-registered":
            return {"changed": False, "action": plan["action"], "client": plan["client"]["id"]}
        ops.approval(plan, approved)
        registry["clients"].append(plan["client"])
        ops.write(registry_path, registry)
    return {"changed": True, "action": "registered-for-onboarding", "client": plan["client"]["id"],
            "plan_sha256": ops.digest(plan)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, type=Path)
    for name in ("registry", "handoff", "enrollment"):
        parser.add_argument("--" + name, required=True, help="Private workspace-relative JSON path")
    parser.add_argument("--fixture", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--approval", help="Private workspace-relative approval record")
    args = parser.parse_args()
    try:
        workspace = project.private_workspace(args.workspace)
        registry_path = project.within(workspace, args.registry)
        handoff = ops.read(project.within(workspace, args.handoff))
        enrollment = ops.read(project.within(workspace, args.enrollment))
        if args.apply:
            if not args.approval:
                raise ValueError("Applying intake requires a written exact-plan approval")
            approved = ops.read(project.within(workspace, args.approval))
            result = apply_to_registry(registry_path, handoff, enrollment, approved, args.fixture)
        else:
            plan = intake_plan(ops.read(registry_path), handoff, enrollment, args.fixture)
            result = {"plan": plan, "plan_sha256": ops.digest(plan)}
        print(json.dumps(result, indent=2))
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"Maintenance intake blocked: {error}\n")


if __name__ == "__main__":
    main()
