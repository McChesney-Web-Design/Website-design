#!/usr/bin/env python3
"""Export and validate the agency's versioned production-to-maintenance interface."""

import argparse
import json
import re
from datetime import date, timedelta
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

try:
    from . import care_plans, commercial_packages as packages, project_workflow as project
except ImportError:
    import care_plans
    import commercial_packages as packages
    import project_workflow as project

SHA = re.compile(r"[a-f0-9]{40}\Z")
AGENCY_REPO = re.compile(r"https://github\.com/McChesney-Web-Design/[A-Za-z0-9._-]+/?\Z")
CARE_PLANS = set(care_plans.CURRENT_PLANS) - {"none"}
PRIVATE_BINDING = re.compile(r"[A-Z][A-Z0-9_]{2,80}\Z")


def build_manifest(state, metadata, *, fixture=False):
    """Build from operator-reviewed deployment evidence. Creates no subscription or provider resource."""
    identity = state["project"]
    if (identity["purpose"] == "fictional") != fixture:
        raise ValueError("Fictional evidence requires fixture mode")
    if not fixture and identity["purpose"] != "paid":
        raise ValueError("A prospect demo cannot be handed off as a maintenance customer")
    package = packages.specification(state["scope"].get("package"))
    launch = date.fromisoformat(metadata["launch_date"])
    plan = metadata.get("maintenance_subscription")
    if plan is not None and (plan not in CARE_PLANS or metadata.get("subscription_verified") is not True):
        raise ValueError("Subscription must be independently verified before inclusion")
    join = {
        "version": 1,
        "contract": "mwd.production-maintenance",
        "mode": "fixture" if fixture else "live",
        "project_id": identity["id"],
        "business_name": identity["name"],
        "customer_id": metadata.get("customer_id"),
        "repository": metadata["repository"],
        "package": package["id"],
        "subscription": plan,
        "lifecycle": "rehearsal" if fixture else "launched",
        "production_origin": metadata["production_origin"],
        "deployment": {"project_id": metadata["worker_project_id"], "deployment_id": metadata["deployment_id"],
                       "commit": metadata["deployed_commit"], "target": "cloudflare-workers-static-assets"},
        "framework": metadata["framework"],
        "commands": {"build": metadata["build_command"], "test": metadata["test_command"]},
        "paths": {key: metadata["paths"][key] for key in ("content", "media", "seo", "recovery")},
        "resources": sorted(set(metadata["resources"])),
        "configuration": {key: metadata["configuration"][key] for key in ("form", "analytics", "seo")},
        "launch_date": launch.isoformat(),
        "included_defect_support": {"starts": launch.isoformat(), "through": (launch + timedelta(days=package["support_days"] - 1)).isoformat(),
                                    "calendar_days": package["support_days"], "deduct_from_paid_allowance": False},
        "allowed_changes": sorted(set(metadata["allowed_changes"])),
        "requires_approval": sorted(set(metadata["requires_approval"])),
        "credential_references": sorted(set(metadata.get("credential_references", []))),
        "limitations": metadata["limitations"],
        "onboarding": "review-required",
    }
    if not fixture and identity.get("production_origin", "").rstrip("/") != join["production_origin"].rstrip("/"):
        raise ValueError("Handoff origin does not match the approved project origin")
    validate(join)
    return join


def validate(value):
    if value.get("version") != 1 or value.get("contract") != "mwd.production-maintenance":
        raise ValueError("Unsupported handoff contract")
    packages.specification(value["package"])
    if value.get("onboarding") != "review-required":
        raise ValueError("Handoff cannot enroll a maintenance customer")
    if value.get("mode") not in {"fixture", "live"} or value.get("lifecycle") != {"fixture": "rehearsal", "live": "launched"}[value["mode"]]:
        raise ValueError("Handoff mode and lifecycle are inconsistent")
    if value.get("subscription") is not None and value["subscription"] not in CARE_PLANS:
        raise ValueError("Unknown maintenance subscription")
    origin = urlsplit(value["production_origin"])
    if not project.https_url(value["production_origin"]) or origin.path not in {"", "/"} or origin.query or origin.fragment:
        raise ValueError("Expected approved HTTPS production origin")
    if not AGENCY_REPO.fullmatch(value["repository"]) or value["repository"].rstrip("/").lower().endswith(("/website-design", "/agency-resource-library")):
        raise ValueError("Handoff must identify the agency's independent customer repository")
    if not SHA.fullmatch(value["deployment"]["commit"]):
        raise ValueError("Expected exact deployed Git commit")
    fields = [value["project_id"], value["business_name"], value["framework"], *value["commands"].values(),
              value["deployment"]["project_id"], value["deployment"]["deployment_id"], *value["configuration"].values()]
    if not all(isinstance(field, str) and field.strip() for field in fields):
        raise ValueError("Handoff needs nonempty operational details")
    if set(value["paths"]) != {"content", "media", "seo", "recovery"}:
        raise ValueError("Expected content, media, SEO and recovery paths")
    for relative in value["paths"].values():
        path = PurePosixPath(relative)
        if path.is_absolute() or not path.parts or ".." in path.parts or "\\" in relative:
            raise ValueError("Maintenance paths must stay inside the client repository")
    if not all(PRIVATE_BINDING.fullmatch(item) for item in value["credential_references"]):
        raise ValueError("Use approved binding names for credential references")
    if re.search(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:ghp_|github_pat_|sk_live_)[A-Za-z0-9_]{8,}", json.dumps(value)):
        raise ValueError("Handoff contains material that resembles a raw secret")
    launch = date.fromisoformat(value["launch_date"])
    terms = value["included_defect_support"]
    if (terms["starts"] != value["launch_date"] or date.fromisoformat(terms["through"]) != launch + timedelta(days=29)
            or terms["calendar_days"] != 30 or terms["deduct_from_paid_allowance"] is not False):
        raise ValueError("Defect correction must be a separate thirty-day allowance")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    export = subparsers.add_parser("export")
    export.add_argument("--workspace", required=True, type=Path)
    export.add_argument("--evidence", required=True, help="Private workspace-relative deployment evidence")
    export.add_argument("--fixture", action="store_true")
    verify = subparsers.add_parser("validate")
    verify.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "validate":
            value = validate(json.loads(args.manifest.read_text()))
            print(json.dumps({"valid": True, "project_id": value["project_id"], "mode": value["mode"]}))
            return
        workspace = project.private_workspace(args.workspace)
        state = project.read(workspace)
        issues = project.issue_list(state) if args.fixture else project.launch_issues(state, workspace)
        if issues:
            raise ValueError("; ".join(issues))
        metadata = json.loads(project.within(workspace, args.evidence).read_text())
        if not args.fixture:
            release = state["handoff"].get("verified_release", {})
            keys = ("deployed_commit", "deployment_id", "worker_project_id", "production_origin", "repository", "launch_date")
            if any(not release.get(key) or release[key] != metadata.get(key) for key in keys):
                raise ValueError("Handoff must match the recorded and verified production release")
            if release.get("build_hash") != state["stages"]["build"]["output_hash"] or release.get("production_verified") is not True:
                raise ValueError("Post-deploy verification of the current approved build is required")
        print(json.dumps(build_manifest(state, metadata, fixture=args.fixture), indent=2))
    except (KeyError, TypeError, ValueError, OSError) as exc:
        parser.exit(1, f"Handoff blocked: {exc}\n")


if __name__ == "__main__":
    main()
