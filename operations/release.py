#!/usr/bin/env python3
"""Execute an approved, reviewed release using an already installed locked Wrangler."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.error
import urllib.request

from ops import OpsError, approval, deploy_plan, need, read, select, target, check, git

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


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for a in ("registry", "client", "repo", "build", "commit", "plan", "approval", "backup"):
        p.add_argument("--" + a, required=True)
    p.add_argument("--execute", action="store_true", help="requires explicit operator authorization")
    args = p.parse_args()
    try:
        from ops import verify_backup
        client = select(read(args.registry), args.client)
        actual = deploy_plan(client, args.repo, args.build, args.commit)
        need(actual == read(args.plan), "approved plan no longer matches build")
        approval(actual, read(args.approval))
        prior = verify_backup(args.backup, target(client))
        need(prior["plan"]["operation"] == "deploy-production", "invalid rollback inventory")
        cmd = command(client, args.repo, args.build)
        if not args.execute:
            print(json.dumps({"mode": "dry-run", "target": target(client), "command": cmd,
                              "previous_release": prior["plan"]["commit"]}, indent=2))
            return 0
        need(client["status"] in ("active", "onboarding"), "client not eligible for deploy")
        token = os.environ.get("CLOUDFLARE_API_TOKEN")
        account = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
        need(token and account == client["hosting"]["account"], "missing token or wrong account")
        repo = Path(args.repo).resolve()
        local = verify_cli(repo, client)
        verify_provider_target(client, account, token)  # existing explicitly provisioned target only
        launch_env = {k: v for k, v in os.environ.items() if k in (
            "PATH", "HOME", "TMPDIR", "SYSTEMROOT", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN")}
        launch_env["CI"] = "true"
        subprocess.run([str(local), *cmd], cwd=repo, env=launch_env, check=True, timeout=900)
        result = check(client)
        print(json.dumps({"provider_command_completed": True, "smoke": result,
                          "next": "Record verified provider deployment ID and reconcile release inventory."}, indent=2))
        return 0 if result["ok"] else 1
    except (OpsError, OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        # Avoid printing credential-bearing command output or provider bodies.
        print("Release blocked or failed. Review private approval, target, backup and provider evidence.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
