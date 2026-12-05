#!/usr/bin/env python3
"""Render a private owner report and agent handoff from current project evidence."""

import argparse
import html
import json
import math
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from operations.customer_share import recorded_share
from scripts import commercial_packages as packages, project_workflow as project


def checked_file(workspace, path, sha):
    try:
        target = project.within(workspace, path)
        return target.is_file() and project.hash_file(target) == sha
    except (OSError, KeyError, TypeError, ValueError):
        return False


def outreach_status(workspace, state):
    row = state.get("customer_outreach", {})
    share = recorded_share(workspace, state)
    if not share or row.get("commit") != share["commit"] or row.get("url") != share["url"]:
        return {"status": "blocked" if state["scope"].get("outreach_requested") else "unverified"}
    if not checked_file(workspace, row.get("draft_artifact"), row.get("draft_sha256")):
        return {"status": "blocked"}
    try:
        draft = json.loads(project.within(workspace, row["draft_artifact"]).read_text(encoding="utf-8"))
        if (not all(isinstance(draft.get(key), str) and draft[key].strip() for key in ("to", "subject", "body", "html_body"))
                or share["url"] not in draft["body"] or share["url"] not in draft["html_body"]
                or row.get("recipient_and_claims_reviewed") is not True):
            return {"status": "blocked"}
    except (ValueError, TypeError, OSError, KeyError, AttributeError):
        return {"status": "blocked"}
    status = {"status": "prepared for handoff", "draft_artifact": row["draft_artifact"]}
    gmail_url = row.get("gmail_url", "")
    if (project.https_url(gmail_url) and urlsplit(gmail_url).hostname == "mail.google.com"
            and row.get("gmail_render_verified") is True):
        status.update(status="verified Gmail draft", gmail_url=gmail_url)
    if checked_file(workspace, row.get("banner_artifact"), row.get("banner_sha256")):
        status["banner"] = row["banner_artifact"]
    return status


def report(workspace, state):
    errors = project.issue_list(state)
    if errors:
        raise ValueError("; ".join(errors))
    ident, scope = state["project"], state["scope"]
    package = packages.specification(scope["package"]) if scope.get("package") else None
    mode = package["mode"] if package else state["mode"]
    planned = project.make_plan(state, workspace)
    stages = {}
    for name in ("research", "direction", "build", "qa", "preview", "pitch", "handoff"):
        row = state["stages"].get(name, {})
        valid, reason = project.status_of(state, workspace, name, mode)
        stages[name] = "complete" if valid else "blocked" if row.get("status") == "blocked" else "failed" if row.get("status") == "failed" else "unverified"
    qa_status = project.score_status(state["qa"])
    current_qa = (stages["build"] == stages["qa"] == "complete" and state["qa"].get("build_hash") and
                  state["qa"].get("build_hash") == state["stages"].get("build", {}).get("output_hash"))
    qa = {}
    for label, keys in (("desktop", ("navigation", "functionality")), ("mobile", ("overflow", "responsive_motion")),
                        ("accessibility", ("accessibility",))):
        statuses = {qa_status[key] for key in keys}
        qa[label] = "failed" if current_qa and "fail" in statuses else "passed" if current_qa and statuses == {"pass"} else "unverified"
    protected_problems = project.sales_ready_issues(state, workspace, include_delivery=False)
    deployment_only = current_qa and stages["preview"] == "complete" and state["preview"].get("method") == "authenticated"
    cloud = state["preview"].get("cloud", {})
    build_hash = state["stages"].get("build", {}).get("output_hash")
    deployment = {"status": "unverified"}
    if deployment_only and cloud.get("provider") == "cloudflare":
        if (cloud.get("repository_private") is True and cloud.get("authenticated_verified") is True
                and cloud.get("privacy_verified", state["preview"].get("privacy_verified")) is True
                and cloud.get("commit") and cloud.get("deployment_id")
                and build_hash and cloud.get("build_hash") == build_hash
                and checked_file(workspace, cloud.get("evidence"),
                                 state["stages"]["preview"].get("artifacts", {}).get(cloud.get("evidence")))):
            deployment = {"status": "verified protected review", "repository": cloud.get("repository"),
                          "commit": cloud["commit"], "deployment_id": cloud["deployment_id"]}
    elif scope.get("preview_opt_out") is True:
        deployment = {"status": "not requested"}
    elif stages["preview"] == "blocked":
        deployment = {"status": "blocked"}
    share = recorded_share(workspace, state) if not protected_problems else None
    outreach = outreach_status(workspace, state) if share else {
        "status": "blocked" if scope.get("outreach_requested") else "unverified"}
    quote = scope.get("quote", {})
    quote_amount = quote.get("amount_usd")
    if (type(quote_amount) not in (int, float) or not math.isfinite(quote_amount) or quote_amount < 0
            or quote.get("approved_for_proposal") is not True):
        quote_amount = None
    next_actions = [step for step in planned["steps"] if step["action"] != "reuse"]
    owner_actions = [action for action in state.get("owner_actions", []) if isinstance(action, str) and action.strip()]
    preview_artifacts = {"qa_report": "evidence/qa-report.json"} if checked_file(
        workspace, "evidence/qa-report.json", state["stages"].get("qa", {}).get("artifacts", {}).get("evidence/qa-report.json")
    ) else {}
    if share:
        proof = project.within(workspace, state["customer_share"]["evidence"])
        preview_artifacts.update({f'{capture["width"]}x{capture["height"]}': (proof.parent / capture["file"]).relative_to(workspace).as_posix()
                                  for capture in share["browser"]["screenshots"]})
    revision_rounds = sum(isinstance(item, dict) and item.get("kind") == "customer-round"
                          and item.get("status") in {"accepted", "completed"} for item in state["revisions"])
    return {"report_version": 1, "company": ident["name"], "project_id": ident["id"], "purpose": ident["purpose"],
            "package": package["name"] if package else None, "approved_proposal_price_usd": quote_amount,
            "scope_routes": scope["routes"], "stages": stages, "qa": qa, "deployment": deployment,
            "customer_share_url": share["url"] if share else None, "outreach": outreach,
            "artifacts": preview_artifacts, "paid_launch_status": "verified" if verified_launch(workspace, state) else "unverified",
            "sales_ready": not project.sales_ready_issues(state, workspace),
            "protected_sales_blockers": protected_problems, "revisions_used": revision_rounds,
            "revision_rounds_in_scope": package["revision_rounds"] if package else None,
            "remaining_stages": [{key: step[key] for key in ("stage", "action", "reason")} for step in next_actions],
            "owner_actions": owner_actions,
            "handoff": {"task": planned["task"], "starting_point": "Reuse this private project ledger and its hashed evidence",
                        "next": next_actions[0]["stage"] if next_actions else None}}


def verified_launch(workspace, state):
    record = state["handoff"].get("verified_release", {})
    protected = state["stages"].get("build", {})
    if not (state["project"]["purpose"] == "paid" and record.get("production_verified") is True
            and protected.get("output_hash") and record.get("build_hash") == protected["output_hash"]):
        return False
    if not checked_file(workspace, record.get("evidence"), record.get("evidence_sha256")):
        return False
    return not project.launch_issues(state, workspace)


def markdown(data):
    show = lambda value: html.escape(str(value if value is not None else "Unavailable"))
    fields = [
        ("Package", data["package"]), ("Proposed price (USD)", data["approved_proposal_price_usd"]),
        ("Research", data["stages"]["research"]), ("Design", data["stages"]["direction"]),
        ("Build", data["stages"]["build"]), ("Desktop QA", data["qa"]["desktop"]),
        ("Mobile QA", data["qa"]["mobile"]), ("Accessibility QA", data["qa"]["accessibility"]),
        ("Cloudflare", data["deployment"]["status"]), ("Customer-share URL", data["customer_share_url"]),
        ("Sales banner", data["outreach"].get("banner")), ("Outreach", data["outreach"]["status"]),
        ("Paid production launch", data["paid_launch_status"]), ("Sales-ready", "Yes" if data["sales_ready"] else "Unverified"),
    ]
    result = [f'# {show(data["company"])}', "", "Private agency report.", ""]
    result.extend(f"- **{label}** {show(value)}" for label, value in fields)
    if data["artifacts"]:
        result += ["", "Evidence"]
        result.extend(f"- {show(name)} — {show(path)}" for name, path in data["artifacts"].items())
    if data["owner_actions"]:
        result += ["", "Owner actions"]
        result.extend(f"- {show(action)}" for action in data["owner_actions"])
    if data["handoff"]["next"]:
        result += ["", f'Next stage: {show(data["handoff"]["next"])}.']
    return "\n".join(result) + "\n"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--workspace", required=True, type=Path)
    cli.add_argument("--format", choices=("markdown", "json"), default="markdown")
    args = cli.parse_args()
    try:
        workspace = project.private_workspace(args.workspace)
        result = report(workspace, project.read(workspace))
        print(json.dumps(result, indent=2) if args.format == "json" else markdown(result))
    except (OSError, KeyError, TypeError, ValueError) as error:
        cli.exit(1, f"Completion report blocked: {error}\n")


if __name__ == "__main__":
    main()
