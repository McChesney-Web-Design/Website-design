#!/usr/bin/env python3
"""Execute an approved, reviewed release using an already installed locked Wrangler."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.error
import urllib.request

from ops import OpsError, approval, check, deploy_plan, digest, git, need, now, read, select, target, write

WRANGLER_VERSION = "4.168.0"


def provider_get(account, token, suffix):
    req = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4/accounts/{account}/{suffix}",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            data = json.load(response)
    except (urllib.error.URLError, ValueError) as exc:
        raise OpsError("Cloudflare verification unavailable") from exc
    need(data.get("success") is True and "result" in data, "unexpected provider response")
    return data["result"]


def command(client, repo, build):
    project = client["hosting"]["project"]
    if client["hosting"]["kind"] == "pages":
        return ["pages", "deploy", str(Path(build).resolve()), "--project-name", project, "--branch", "main"]
    # Workers config is explicit and committed; no alternate environments or unrelated routes.
    config = read(Path(repo) / "wrangler.json")
    need(config.get("name") == project and config.get("account_id") == client["hosting"]["account"],
         "Worker config target mismatch")
    need(config.get("workers_dev") is False and config.get("preview_urls") is False, "unapproved public preview enabled")
    need(not config.get("env") and not config.get("route"), "use explicit reviewed routes")
    need(not config.get("build") and isinstance(config.get("routes", []), list),
         "custom build hooks prohibited for credential-bearing release")
    need(not config.get("routes"), "domain routes require separately authorized provider configuration")
    need((Path(repo) / config["assets"]["directory"]).resolve() == Path(build).resolve(), "Worker build path mismatch")
    return ["deploy", "--config", "wrangler.json"]


def verify_provider_target(client, account, token):
    project = client["hosting"]["project"]
    if client["hosting"]["kind"] == "pages":
        result = provider_get(account, token, f"pages/projects/{project}")
        need(isinstance(result, dict) and result.get("name") == project and result.get("production_branch") == "main",
             "Pages project or production branch mismatch")
        need(not result.get("source"), "Direct Upload project required; Git-integrated project needs separate controls")
    else:
        result = provider_get(account, token, f"workers/scripts/{project}/settings")
        need(isinstance(result, dict), "unexpected Worker settings")


def verify_cli(repo, client):
    git(repo, "ls-files", "--error-unmatch", "package-lock.json")
    if client["hosting"]["kind"] == "worker":
        git(repo, "ls-files", "--error-unmatch", "wrangler.json")
    lock = read(repo / "package-lock.json")
    need(lock.get("packages", {}).get("node_modules/wrangler", {}).get("version") == WRANGLER_VERSION,
         "review and lock Wrangler version before execution")
    local = repo / "node_modules/.bin/wrangler"
    installed = read(repo / "node_modules/wrangler/package.json")
    need(local.is_file() and installed["version"] == WRANGLER_VERSION, "run npm ci without secrets before approval")
    return local


def verify_scope(repo):
    state = repo / ".agency/project.json"
    if state.exists():
        project = read(state)
        need(isinstance(project, dict) and isinstance(project.get("scope"), dict),
             "invalid private project scope")
        need(project["scope"].get("preview_opt_out", False) is False, "project opts out of deployment")


def verify_observation(path, plan, phase):
    from scripts import release_continuity

    data = read(path)
    need(isinstance(data, dict), "invalid release observation")
    need(data.get("no_deploy", False) is False, "release opts out of deployment")
    approved = plan["target"]
    expected = {
        "repository": approved["repository"], "branch": "main", "worker": approved["project"],
        "url": f"https://{approved['domain']}/", "account": approved["account"], "kind": approved["kind"],
    }
    for key in ("expected", "observed"):
        evidence = data.get(key)
        need(isinstance(evidence, dict) and all(evidence.get(k) == v for k, v in expected.items()),
             "release target differs from approved production plan")
    need(data.get("candidate_sha") == plan["commit"] and data.get("build_sha256") == plan["build_sha256"],
         "release observation differs from approved commit or build")
    need(data.get("remote_head_sha") == plan["commit"], "release candidate must be current approved main")
    need(not release_continuity.errors(data, phase), "release continuity verification failed")
    return data


def timestamp(value):
    need(isinstance(value, str), "missing release observation timestamp")
    when = dt.datetime.fromisoformat(value)
    need(when.tzinfo is not None, "release timestamp requires a timezone")
    return when


def verify_completed_release(observation_path, receipt_path, plan, approval_record, client):
    receipt = read(receipt_path)
    need(isinstance(receipt, dict) and receipt.get("status") == "awaiting-verification",
         "no successful promotion awaiting verification")
    need(receipt.get("plan_sha256") == digest(plan) and receipt.get("approval_sha256") == digest(approval_record),
         "pending release differs from approved plan or authorization")
    approval(plan, approval_record, current=timestamp(receipt.get("started_at")))
    post = verify_observation(observation_path, plan, "post")
    need(timestamp(receipt.get("finished_at")) <= timestamp(post.get("observed_at")) <= now(),
         "post-release evidence must be collected after this promotion")
    deployment_id = post.get("deployment_id")
    need(isinstance(deployment_id, str) and deployment_id.strip(), "missing active deployment ID")
    result = check(client)
    need(result["ok"], "live smoke checks failed")
    write(receipt_path, {**receipt, "status": "verified", "active_sha": post["active_sha"],
                         "active_version": post["active_version"], "deployment_id": deployment_id,
                         "post_sha256": digest(post),
                         "verified_at": now().isoformat()})
    print(json.dumps({"status": "verified", "smoke": result}, indent=2))
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for a in ("registry", "client", "repo", "build", "commit", "plan", "approval", "backup"):
        p.add_argument("--" + a, required=True)
    action = p.add_mutually_exclusive_group()
    action.add_argument("--execute", action="store_true", help="promote with explicit operator authorization")
    action.add_argument("--verify-release", action="store_true", help="verify a pending promotion without deploying")
    p.add_argument("--observation", type=Path, help="private PR #40 pre or post observation JSON")
    p.add_argument("--receipt", type=Path, help="private receipt path for this promotion")
    args = p.parse_args()
    try:
        from ops import verify_backup
        client = select(read(args.registry), args.client)
        actual = deploy_plan(client, args.repo, args.build, args.commit)
        need(actual == read(args.plan), "approved plan no longer matches build")
        approval_record = read(args.approval)
        need(isinstance(approval_record, dict), "missing explicit production approval")
        if not args.verify_release:
            approval(actual, approval_record)
        prior = verify_backup(args.backup, target(client))
        need(prior["plan"]["operation"] == "deploy-production", "invalid rollback inventory")
        cmd = command(client, args.repo, args.build)
        if not (args.execute or args.verify_release):
            print(json.dumps({"mode": "dry-run", "target": target(client), "command": cmd,
                              "previous_release": prior["plan"]["commit"]}, indent=2))
            return 0
        need(args.observation and args.receipt, "private release observation and receipt required")
        repo = Path(args.repo).resolve()
        build = Path(args.build).resolve()
        observation_path = args.observation.resolve()
        receipt_path = args.receipt.resolve()
        need(observation_path != receipt_path and not observation_path.is_relative_to(build)
             and not receipt_path.is_relative_to(build), "release evidence must be private and outside the build")
        verify_scope(repo)
        if args.verify_release:
            return verify_completed_release(observation_path, receipt_path, actual, approval_record, client)
        pre = verify_observation(observation_path, actual, "pre")
        need(client["status"] in ("active", "onboarding"), "client not eligible for deploy")
        token = os.environ.get("CLOUDFLARE_API_TOKEN")
        account = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
        need(token and account == client["hosting"]["account"], "missing token or wrong account")
        local = verify_cli(repo, client)
        verify_provider_target(client, account, token)  # existing explicitly provisioned target only
        launch_env = {k: v for k, v in os.environ.items() if k in (
            "PATH", "HOME", "TMPDIR", "SYSTEMROOT", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN")}
        launch_env["CI"] = "true"
        need(deploy_plan(client, repo, build, args.commit) == actual, "approved checkout or build changed")
        ref = "refs/heads/main"
        need(git(repo, "ls-remote", "--exit-code", "origin", ref) == f"{pre['remote_head_sha']}\t{ref}",
             "deployment branch moved or could not be verified")
        verify_scope(repo)
        started = now()
        approval(actual, approval_record, current=started)
        receipt = {"status": "promotion-started", "plan_sha256": digest(actual),
                   "approval_sha256": digest(approval_record), "pre_sha256": digest(pre),
                   "started_at": started.isoformat()}
        # Reserve this receipt before launching. An ambiguous failure must be reconciled
        # through provider readback before an operator attempts another production release.
        with os.fdopen(os.open(receipt_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as stream:
            json.dump(receipt, stream)
        subprocess.run([str(local), *cmd], cwd=repo, env=launch_env, check=True, timeout=900)
        write(receipt_path, {**receipt, "status": "awaiting-verification", "finished_at": now().isoformat()})
        print(json.dumps({"status": "awaiting-verification", "provider_command_completed": True}))
        return 3
    except (OpsError, OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        # Avoid printing credential-bearing command output or provider bodies.
        print("Release blocked or failed. Review private approval, target, backup and provider evidence.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
