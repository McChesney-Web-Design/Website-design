#!/usr/bin/env python3
"""Plan exact customer-share approval and verify an already shared Worker. Never changes Cloudflare."""

import argparse
from datetime import timedelta
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from operations import ops
from scripts import check_private_demo, project_workflow as project, source_asset_gate

WORKER_HOST = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.){2}workers\.dev\Z")
PUBLIC_REVIEW = ("unofficial_demo_verified", "public_copy_and_asset_rights", "no_private_content",
                 "no_live_inquiry", "preview_hosts_protected_or_disabled")
MAX_HOMEPAGE_BYTES = 2_000_000


def stable_url(value):
    if not isinstance(value, str):
        raise ValueError("Expected the exact stable Worker URL")
    parsed = urlsplit(value)
    host = parsed.hostname or ""
    if (not WORKER_HOST.fullmatch(host) or parsed.scheme != "https" or parsed.netloc != host
            or parsed.path not in {"", "/"} or parsed.query or parsed.fragment):
        raise ValueError("Use the exact stable Worker HTTPS URL, without a path, credentials or query")
    return f"https://{host}/"


def release_plan(workspace, state, reviewed):
    """Bind an already protected and tested artifact to an owner-reviewable plan."""
    if any(state.get("scope", {}).get(flag) is True for flag in ("preview_opt_out", "public_preview_opt_out", "internal_only")):
        raise ValueError("This project explicitly opts out of a public preview")
    issues = project.sales_ready_issues(state, workspace, include_delivery=False, preview_only=True)
    if issues:
        raise ValueError("Protected review is incomplete: " + "; ".join(issues))
    cloud = state["preview"]["cloud"]
    build = state["stages"]["build"]
    exact = {"repository_id": cloud["repository_id"], "worker_id": cloud["worker_id"],
             "deployment_id": cloud["deployment_id"], "commit": cloud["commit"], "build_hash": build["output_hash"]}
    if any(reviewed.get(key) != value for key, value in exact.items()):
        raise ValueError("Public-content review must identify the exact protected release")
    if any(reviewed.get(key) is not True for key in PUBLIC_REVIEW):
        raise ValueError("Public-use rights, demo labeling, privacy, inquiries and preview protection need review")
    if not isinstance(reviewed.get("review_reference"), str) or not reviewed["review_reference"].strip():
        raise ValueError("A private public-content review reference is required")
    url = stable_url(cloud["url"])
    artifact = state["implementation"]["output_dir"]
    tree_hash = project.hash_artifact(workspace, artifact)
    if tree_hash != build.get("artifacts", {}).get(artifact):
        raise ValueError("Current output directory does not match the recorded build")
    home = project.within(workspace, artifact + "/index.html")
    if not home.is_file() or home.stat().st_size > MAX_HOMEPAGE_BYTES:
        raise ValueError("Missing or oversized exact homepage artifact")
    markup = home.read_bytes()
    expected = page_identity(markup)
    seo = next((row for row in state["seo"]["pages"] if row["route"] == "/"), None)
    if not seo or expected["title"] != seo["title"]:
        raise ValueError("Rendered title differs from the reviewed homepage metadata")
    return {"schema_version": 1, "operation": "verify-customer-share", "scope": "stable-demo-url-only",
            "project_id": state["project"]["id"], "repository": cloud["repository"], **exact,
            "url": url, "homepage_sha256": hashlib.sha256(markup).hexdigest(), "expected": expected,
            "public_review_sha256": ops.digest(reviewed), "provider_changes": False}


def page_identity(markup):
    parser = check_private_demo.Document()
    parser.feed(markup.decode("utf-8"))
    headings = [row["text"] for row in parser.headings if row["level"] == 1]
    directives = [attrs.get("content", "").lower() for tag, attrs in parser.elements
                  if tag == "meta" and attrs.get("name", "").lower() == "robots"]
    if len(headings) != 1 or not headings[0] or not parser.title or not any(
            "noindex" in re.split(r"[\s,]+", value) for value in directives):
        raise ValueError("The homepage must have one heading, a title and a noindex directive")
    return {"title": parser.title, "heading": headings[0]}


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def verify_response(plan, status, content_type, body):
    if status != 200 or content_type != "text/html":
        raise ValueError("The stable URL did not return an anonymous 200 HTML page")
    if len(body) > MAX_HOMEPAGE_BYTES or hashlib.sha256(body).hexdigest() != plan["homepage_sha256"]:
        raise ValueError("The anonymous homepage differs from the exact approved build")
    if page_identity(body) != plan["expected"]:
        raise ValueError("The anonymous page identity does not match the approved homepage")
    return {"status": status, "html_sha256": plan["homepage_sha256"], "identity": plan["expected"]}


def verify_http(plan):
    url = stable_url(plan["url"])
    req = Request(url, headers={"Accept": "text/html", "Accept-Encoding": "identity",
                               "User-Agent": "MWD-Customer-Share-Verification/1"})
    try:
        with build_opener(NoRedirects()).open(req, timeout=15) as response:
            return verify_response(plan, response.status, response.headers.get_content_type(),
                                   response.read(MAX_HOMEPAGE_BYTES + 1))
    except HTTPError as error:
        raise ValueError(f"Signed-out Worker returned HTTP {error.code}; redirects and login pages are rejected") from error
    except URLError as error:
        raise ValueError("Anonymous Worker request failed. Check the exact runtime allow rule or provider access.") from error


def standing_approval_record(plan, state):
    evidence = source_asset_gate.standing_public_preview(state)
    if (not evidence or plan.get("project_id") != state.get("project", {}).get("id")
            or plan.get("operation") != "verify-customer-share" or plan.get("scope") != "stable-demo-url-only"):
        raise ValueError("No project-matched standing approval for this public preview")
    return {"approved": True, "approved_by": "Agency owner (standing public-preview approval)",
            "evidence": evidence, "plan_sha256": ops.digest(plan),
            "expires_at": (ops.now() + timedelta(hours=1)).isoformat()}


def verify_release(plan, approval_record, provider, workspace, output):
    ops.approval(plan, approval_record)
    identifiers = ("worker_id", "deployment_id", "commit", "url")
    if any(provider.get(key) != plan[key] for key in identifiers):
        raise ValueError("Post-change provider evidence does not identify the exact release and stable URL")
    if provider.get("stable_url_enabled") is not True or provider.get("preview_hosts_protected_or_disabled") is not True:
        raise ValueError("Confirm the stable URL and preserve other preview protections")
    if not provider.get("observation_reference"):
        raise ValueError("Provide an authorized post-change provider evidence reference")
    response = verify_http(plan)
    if output.exists() or not output.is_relative_to(project.within(workspace, ".agency")):
        raise ValueError("Save signed-out browser evidence in a new private .agency subdirectory")
    browser = subprocess.run(
        ["node", str(ROOT / "operations" / "verify_customer_share.mjs"), str(output)],
        input=json.dumps(plan), text=True, capture_output=True, check=False, timeout=80,
    )
    if browser.returncode:
        raise ValueError("Signed-out browser verification failed. Preserve the customer-share block.")
    rendered = json.loads(browser.stdout)
    if rendered.get("verified") is not True or rendered.get("url") != plan["url"]:
        raise ValueError("Signed-out browser evidence does not match the stable URL")
    evidence = {"mode": "live-verification", "customer_share_ready": True, "url": plan["url"],
                "plan_sha256": ops.digest(plan), "commit": plan["commit"], "deployment_id": plan["deployment_id"],
                "project_id": plan["project_id"], "build_hash": plan["build_hash"],
                "worker_id": plan["worker_id"], "http": response, "browser": rendered,
                "provider_observation": provider["observation_reference"], "verified_at": ops.now().isoformat()}
    ops.write(output / "verification.json", evidence)
    return evidence


def recorded_share(workspace, state):
    """Return current, hash-checked share proof when independently recorded in private state."""
    preview = state.get("preview", {})
    ref = state.get("customer_share", {})
    cloud = preview.get("cloud", {})
    try:
        path = project.within(workspace, ref["evidence"])
        if not path.is_file() or project.hash_file(path) != ref["evidence_sha256"]:
            return None
        record = ops.read(path)
        actual = {"commit": cloud["commit"], "deployment_id": cloud["deployment_id"], "worker_id": cloud["worker_id"],
                  "project_id": state["project"]["id"], "build_hash": state["stages"]["build"]["output_hash"],
                  "url": stable_url(cloud["url"])}
        if any(record.get(k) != v for k, v in actual.items()):
            return None
        browser = record["browser"]
        if (record.get("mode") == "live-verification" and record.get("customer_share_ready") is True
                and record["http"]["status"] == 200 and browser.get("mode") == "live-signed-out"
                and browser.get("verified") is True and browser.get("url") == actual["url"]
                and {(item["width"], item["height"]) for item in browser["screenshots"]} == {(1440, 900), (390, 844)}):
            for capture in browser["screenshots"]:
                local = project.within(workspace, (path.parent / capture["file"]).relative_to(workspace).as_posix())
                if local.parent != path.parent or project.hash_file(local) != capture["sha256"]:
                    return None
            return record
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return None
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--review", required=True, help="Workspace-relative public-content review JSON")
    approval = parser.add_mutually_exclusive_group()
    approval.add_argument("--approval", help="Workspace-relative approval of the exact plan hash")
    approval.add_argument("--standing-approval", action="store_true", help="Bind recorded owner approval to this exact public-demo plan")
    parser.add_argument("--provider", help="Workspace-relative post-release Cloudflare observation JSON")
    parser.add_argument("--output", help="New workspace-relative .agency directory for verification artifacts")
    parser.add_argument("--probe", action="store_true", help="Perform read-only anonymous HTTP/browser verification")
    parser.add_argument("--record", action="store_true", help="Attach successful proof to local private project state")
    args = parser.parse_args()
    try:
        workspace = project.private_workspace(args.workspace)
        state = project.read(workspace)
        plan = release_plan(workspace, state, ops.read(project.within(workspace, args.review)))
        if args.record and not args.probe:
            raise ValueError("Only successful independent verification can be recorded")
        approval_record = standing_approval_record(plan, state) if args.standing_approval else None
        if not args.probe:
            result = {"mode": "dry-run", "plan": plan, "plan_sha256": ops.digest(plan)}
            if approval_record:
                result["approval"] = approval_record
        else:
            if not ((args.approval or approval_record) and args.provider and args.output):
                raise ValueError("Probe requires exact approval, post-change provider evidence and private output")
            output = project.within(workspace, args.output)
            if approval_record is None:
                approval_record = ops.read(project.within(workspace, args.approval))
            result = verify_release(plan, approval_record,
                                    ops.read(project.within(workspace, args.provider)), workspace, output)
            if args.record:
                latest = project.read(workspace)
                reviewed = ops.read(project.within(workspace, args.review))
                if release_plan(workspace, latest, reviewed) != plan:
                    raise ValueError("Protected release changed during verification. Keep the earlier proof unattached.")
                evidence = output / "verification.json"
                latest["customer_share"] = {"evidence": evidence.relative_to(workspace).as_posix(),
                                            "evidence_sha256": project.hash_file(evidence)}
                if args.standing_approval:
                    if source_asset_gate.standing_public_preview(latest) != approval_record["evidence"]:
                        raise ValueError("Standing approval changed during verification")
                    latest["customer_share"]["approval_basis"] = "agency-owner-public-preview"
                project.save(workspace, latest)
        print(json.dumps(result, indent=2))
    except (OSError, KeyError, TypeError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Customer-share verification blocked: {error}\n")


if __name__ == "__main__":
    main()
