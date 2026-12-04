#!/usr/bin/env python3
"""Build a read-only continuation handoff from the current private project and runtime evidence."""

import argparse
import datetime as dt
import html
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from operations.customer_share import recorded_share
from scripts import project_workflow as project

PROJECT_READ = "private_project_read"
PROJECT_WRITE = "private_project_write"
STAGE_NEEDS = {
    "research": ("authorized_source_research",),
    "industry": ("authorized_source_research",),
    "audit": ("browser", "terminal"),
    "baseline": ("browser", "terminal"),
    "build": ("terminal",),
    "critique": ("browser",),
    "qa": ("terminal", "browser"),
    "preview": ("browser", "provider_access"),
    "pitch": ("terminal",),
    "handoff": ("terminal",),
    "closeout": ("terminal",),
}
HIGHER_EFFORT = {"baseline", "build", "qa", "preview", "handoff"}
BUILD_EVIDENCE_STAGES = {"critique", "qa", "preview"}
RUNTIME_KINDS = {"local", "chat", "work", "codex", "muse", "github-actions"}
CAPABILITIES = {PROJECT_READ, PROJECT_WRITE, "authorized_source_research", "terminal", "browser", "provider_access",
                "gmail_draft", "github_write"}
SAFE_LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,70}\Z")
SHA = re.compile(r"[a-f0-9]{40}\Z")
GITHUB_PATH = re.compile(r"/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)(?:\.git)?\Z")


def git_info(workspace):
    def query(*args):
        result = subprocess.run(["git", "--no-optional-locks", "-C", str(workspace), *args], check=False, capture_output=True,
                                timeout=5, encoding="utf-8")
        return result.stdout.strip() if result.returncode == 0 else None

    root = query("rev-parse", "--show-toplevel")
    commit = query("rev-parse", "HEAD")
    if not root or Path(root).resolve() != workspace or not commit or not SHA.fullmatch(commit):
        return {"status": "no exact Git checkout recorded"}
    branch = query("branch", "--show-current") or None
    remote = query("remote", "get-url", "origin") or ""
    if remote.startswith("git@github.com:"):
        remote = "https://github.com/" + remote.removeprefix("git@github.com:")
    try:
        uri = urlsplit(remote)
    except ValueError:
        uri = None
    name = GITHUB_PATH.fullmatch(uri.path.removesuffix(".git")) if uri and uri.hostname == "github.com" else None
    safe_url = f"https://github.com/{name[1]}" if name else None
    tracked = query("status", "--porcelain", "--untracked-files=no")
    committed_ledger = query("rev-parse", "--verify", f"HEAD:{project.STATE}")
    working_ledger = query("hash-object", "--no-filters", "--", project.STATE)
    return {"status": "exact local checkout", "repository": safe_url, "branch": branch,
            "commit": commit, "tracked_changes": bool(tracked) if tracked is not None else None,
            "ledger_matches_commit": bool(committed_ledger and working_ledger == committed_ledger)}


def runtime_records(payload, now, project_id):
    if payload is None:
        return []
    if not isinstance(payload, dict) or payload.get("version") != 1 or not isinstance(payload.get("runtimes"), list):
        raise ValueError("Expected a version 1 runtime observations file")
    if payload.get("project_id") != project_id:
        raise ValueError("Runtime observations must identify the current private project")
    seen = set()
    records = []
    for row in payload["runtimes"]:
        name, kind = row["name"], row["kind"]
        if not SAFE_LABEL.fullmatch(name) or name in seen or kind not in RUNTIME_KINDS:
            raise ValueError("Runtime labels must be distinct and use a supported host")
        seen.add(name)
        observed = dt.datetime.fromisoformat(row["observed_at"])
        expires = dt.datetime.fromisoformat(row["valid_until"])
        if observed.utcoffset() is None or expires.utcoffset() is None or expires <= observed:
            raise ValueError("Runtime observations need a valid dated evidence window")
        requested = row["verified_capabilities"]
        if not isinstance(requested, list) or not all(isinstance(cap, str) and cap in CAPABILITIES for cap in requested):
            raise ValueError("Runtime observations contain unknown capabilities")
        current = observed <= now < expires
        evidence = row.get("evidence_reference")
        if not isinstance(evidence, str) or not evidence.strip():
            raise ValueError("Each runtime observation needs an inspectable evidence reference")
        records.append({"name": name, "kind": kind, "evidence_reference": evidence,
                        "zero_additional_spend_verified": row.get("zero_additional_spend_verified") is True and current,
                        "verified_capabilities": set(requested) if current else set()})
    return records


def choose_runtime(records, required):
    options = []
    for row in records:
        missing = sorted(set(required) - row["verified_capabilities"])
        if not row["zero_additional_spend_verified"]:
            missing.append("zero-additional-spend verification")
        options.append({"name": row["name"], "kind": row["kind"], "missing": missing,
                        "evidence_reference": row["evidence_reference"]})
    eligible = [item for item in options if not item["missing"]]
    return (eligible[0] if eligible else None), options


def next_requirements(state, stage, action):
    requirements = [PROJECT_READ, PROJECT_WRITE, *STAGE_NEEDS.get(stage, ())]
    approval = None
    if stage == "preview" and state["scope"].get("preview_opt_out") is not True:
        approval = "Check the exact Worker/repository scope and current zero-spend capacity before any provider change."
    if stage == "handoff" and state["task"] == "launch":
        approval = "Use the existing launch approval bound to the exact tested build and provider target."
    if action == "blocked":
        return requirements, approval, "blocked by project evidence"
    return requirements, approval, "requires runtime verification"


def manifest(workspace, state, observations=None, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    errors = project.issue_list(state)
    if errors:
        raise ValueError("; ".join(errors))
    plan = project.make_plan(state, workspace, today=now.date())
    records = runtime_records(observations, now, state["project"]["id"])
    done = []
    remaining = []
    planned_stages = {row["stage"]: row for row in plan["steps"]}
    build_step = planned_stages.get("build")
    if build_step:
        build_current, build_reason = build_step["action"] == "reuse", build_step["reason"]
    else:
        build_current, build_reason = project.status_of(state, workspace, "build", state["mode"], now.date())
    withheld = BUILD_EVIDENCE_STAGES if not build_current else set()
    for step in plan["steps"]:
        stage, action, why = step["stage"], step["action"], step["reason"]
        if action == "reuse" and stage in withheld:
            action, why = "recheck", "after restoring or rebuilding the changed build evidence"
        if action == "reuse":
            done.append({"stage": stage, "artifacts": state["stages"][stage].get("artifacts", {})})
            continue
        required, approval, status = next_requirements(state, stage, action)
        recommendation, options = choose_runtime(records, required) if action != "blocked" else (None, [])
        remaining.append({
            "stage": stage, "action": action, "why": why, "status": "runtime matched" if recommendation else status,
            "required_capabilities": required, "approval_boundary": approval,
            "recommended_runtime": recommendation, "observed_runtime_options": options,
            "reasoning": "moderate" if stage in HIGHER_EFFORT else "low",
            "acceptance": step.get("completion", project.STAGES[stage]["completion"]),
        })
    # Include reusable evidence outside a narrow revision's selected stages.
    for stage, record in state["stages"].items():
        if stage in project.STAGES and stage not in planned_stages and stage not in withheld and project.status_of(
                state, workspace, stage, state["mode"], now.date())[0]:
            done.append({"stage": stage, "artifacts": record.get("artifacts", {})})
    completed = {row["stage"] for row in done}
    qa_bound = state["qa"].get("build_hash") and state["qa"]["build_hash"] == state["stages"].get("build", {}).get("output_hash")
    qa = project.score_status(state["qa"]) if qa_bound and "qa" in completed else {}
    share = recorded_share(workspace, state) if qa and "preview" in completed else None
    handoff = {
        "version": 1, "project_id": state["project"]["id"], "package": state["scope"].get("package"),
        "intent": plan["task"], "plan_mode": plan["mode"], "source": git_info(workspace),
        "completed": done, "remaining": remaining, "next_stage": remaining[0]["stage"] if remaining else None,
        "current_qa_gates": qa,
        "build_recovery": build_reason if withheld and state["stages"].get("build", {}).get("status") == "complete" else None,
        "launch_blockers": plan["launch_blockers"],
        "verified_customer_share": {k: share[k] for k in ("url", "commit", "deployment_id")} if share else None,
        "work_proxies": {"unit": "recorded workflow counts, not AI credits or cost",
                         "counts": state["usage"].get("counts", {}), "reusable_stages": len(done)},
        "external_actions_authorized_by_this_report": False,
    }
    if plan["task"] == "revision":
        handoff["revision_scope"] = {"affected_routes": plan["affected_routes"], "changed_paths": plan["revision"]["changed"]}
    if state["scope"].get("outreach_requested") is True:
        from scripts.project_completion import outreach_status

        draft = outreach_status(workspace, state) if share else {}
        if draft.get("status") == "verified Gmail draft":
            handoff["draft_handoff"] = {"status": "verified Gmail draft already recorded", "runtime": None}
        elif draft.get("status") == "prepared for handoff":
            receiver, options = choose_runtime(records, [PROJECT_READ, "gmail_draft"])
            handoff["draft_handoff"] = {"status": "reviewed draft artifact ready for connector handoff",
                                        "draft_artifact": draft["draft_artifact"], "runtime": receiver, "runtime_options": options}
        else:
            handoff["draft_handoff"] = {"status": "blocked pending signed-out preview and reviewed draft", "runtime": None}
    return handoff


def markdown(payload):
    safe = lambda value: html.escape(" ".join(str(value).split())).replace("`", "&#96;")
    lines = [f'# Continue {safe(payload["project_id"])}', "",
             f'Package: {safe(payload["package"] or "not set")}. Intent: {safe(payload["intent"])}.',
             "Read the existing private ledger at `.agency/project.json` and reuse its verified artifacts before making changes."]
    source = payload["source"]
    if source.get("commit"):
        lines.append(f'Start at {safe(source.get("repository") or "the existing authorized private checkout")} '
                     f'on {safe(source.get("branch") or "the detached checkout")} at {safe(source["commit"])}.')
        if source.get("tracked_changes"):
            lines.append("The source checkout has tracked changes. Preserve and reconcile them before depending on the commit alone.")
        if not source["ledger_matches_commit"]:
            lines.append("Transfer the current ledger by an authorized private method. The source commit does not contain its exact bytes.")
    if payload["completed"]:
        lines.extend(["", "Reuse verified stages: " + ", ".join(safe(item["stage"]) for item in payload["completed"]) + "."])
    if payload["next_stage"]:
        lines.append(f'First remaining stage: {safe(payload["next_stage"])}.')
    if payload["build_recovery"]:
        lines.extend(["", f'Review the saved build evidence: {safe(payload["build_recovery"])}.',
                      "Restore the verified files or record a new build and recheck its QA and preview before using the release evidence."])
    if payload.get("revision_scope"):
        routes = payload["revision_scope"]["affected_routes"]
        changed = payload["revision_scope"]["changed_paths"]
        if routes:
            lines.append("Affected routes: " + ", ".join(safe(route) for route in routes) + ".")
        if changed:
            lines.append("Changed paths: " + ", ".join(safe(path) for path in changed) + ".")
    if payload["launch_blockers"]:
        lines.extend(["", "Release blockers:", "", *[f"- {safe(item)}" for item in payload["launch_blockers"]]])
    for row in payload["remaining"]:
        choice = row["recommended_runtime"]
        lines.extend(["", f'- **{safe(row["stage"])}** {safe(row["action"])}. {safe(row["acceptance"])}'])
        if choice:
            lines.append(f'  Use {safe(choice["name"])} at {safe(row["reasoning"])} reasoning and standard speed.')
        elif row["action"] != "blocked":
            lines.append("  Verify " + ", ".join(safe(cap) for cap in row["required_capabilities"]) + " and zero additional spending.")
        else:
            lines.append(f'  Hold this stage: {safe(row["why"])}.')
        if row["approval_boundary"]:
            lines.append("  " + safe(row["approval_boundary"]))
    draft = payload.get("draft_handoff")
    if draft:
        lines.extend(["", f'Outreach: {safe(draft["status"])}.'])
        if draft.get("runtime"):
            lines.append(f'Use {safe(draft["runtime"]["name"])} to continue with {safe(draft["draft_artifact"])}.')
    lines.extend(["", "Use only the listed task scope. This handoff grants no permission to publish, deploy or send."])
    return "\n".join(lines) + "\n"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--workspace", type=Path, required=True)
    cli.add_argument("--observations", help="Private workspace-relative dated runtime evidence; no inferred capabilities")
    cli.add_argument("--format", choices=("json", "markdown"), default="markdown")
    args = cli.parse_args()
    try:
        workspace = project.private_workspace(args.workspace)
        observed = json.loads(project.within(workspace, args.observations).read_text()) if args.observations else None
        data = manifest(workspace, project.read(workspace), observed)
        print(json.dumps(data, indent=2) if args.format == "json" else markdown(data), end="\n" if args.format == "json" else "")
    except (OSError, KeyError, TypeError, ValueError, subprocess.SubprocessError) as error:
        cli.exit(1, f"Private handoff blocked: {error}\n")


if __name__ == "__main__":
    main()
