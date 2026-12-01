"""Private client CI deployment adapter, only after human workflow/environment authorization."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import json
from ops import read, select, deploy_plan, need, check
from release import command, verify_provider_target, verify_cli


def run():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("registry", "client", "plan"):
        p.add_argument("--" + k, required=True)
    a = p.parse_args()
    client = select(read(a.registry), a.client)
    plan = read(a.plan)
    repo = Path.cwd()
    need(os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("GITHUB_REF") == "refs/heads/main"
         and os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch", "CI release must be manually dispatched")
    need(os.environ.get("GITHUB_REPOSITORY", "").lower() == client["repository"].lower(), "wrong repository")
    need(client["status"] in ("active", "onboarding"), "client inactive")
    need(plan == deploy_plan(client, repo, repo / "dist", os.environ["GITHUB_SHA"]), "approved build mismatch")
    account, token = os.environ.get("CLOUDFLARE_ACCOUNT_ID"), os.environ.get("CLOUDFLARE_API_TOKEN")
    need(token and account == client["hosting"]["account"], "missing token or wrong account")
    executable = verify_cli(repo, client)
    verify_provider_target(client, account, token)
    deploy = command(client, repo, repo / "dist")
    launch_env = {k: v for k, v in os.environ.items() if k in (
        "PATH", "HOME", "TMPDIR", "SYSTEMROOT", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN")}
    launch_env["CI"] = "true"
    subprocess.run([str(executable), *deploy], check=True, timeout=900, env=launch_env)
    result = check(client)
    print(json.dumps(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    try:
        sys.exit(run())
    except (ValueError, OSError, KeyError, subprocess.SubprocessError):
        print("CI release blocked or failed; review private release evidence.", file=sys.stderr)
        sys.exit(2)
