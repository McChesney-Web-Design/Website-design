#!/usr/bin/env python3
"""Provision only an explicitly approved empty Pages Direct Upload project."""
import argparse
import hashlib
import json
import os
import re
import sys
from urllib.request import Request, urlopen
from urllib.error import URLError
from urllib.parse import urlsplit
from ops import OpsError, approval, need, read, select, target


def preview_plan(identity, snapshot):
    """Pure preflight for a new independent prospect Worker. Never mutates providers.

    identity is the canonical verified source HTTPS origin (or stable tenant path).
    snapshot is an agent-collected, current provider/registry observation; not authority.
    """
    u = urlsplit(identity)
    need(u.scheme == "https" and u.hostname and not u.username and not u.password and not u.query and not u.fragment and not u.port,
         "use a verified canonical HTTPS business identity without credentials, query or port")
    host = u.hostname.lower().removeprefix("www.")
    canonical = host + u.path.rstrip("/")
    suffix = hashlib.sha256(canonical.encode()).hexdigest()[:10]
    slug = re.sub(r"[^a-z0-9]+", "-", host.split(".")[0].lower()).strip("-")[:29]
    need(bool(slug), "business identity has no valid slug")
    project = f"{slug}-{suffix}"
    namespace = snapshot.get("github_namespace")
    need(isinstance(namespace, str) and re.fullmatch(r"[A-Za-z0-9-]+", namespace), "verified agency namespace required")
    repo = f"{namespace}/{project}-website"
    need(snapshot.get("github_free") is True and snapshot.get("github_zero_spend_verified") is True,
         "GitHub Free and hard zero additional spending must be verified")
    need(snapshot.get("workers_free") is True and snapshot.get("access_free") is True,
         "Workers and Access Free plans must be verified")
    need(snapshot.get("cloudflare_zero_spend_verified") is True and snapshot.get("agency_namespace_authorized") is True,
         "Cloudflare zero spending and agency-only namespace authorization required")
    need(snapshot.get("inventory_complete") is True, "exact complete repository/Worker inventory required")
    repos, workers = snapshot.get("repos"), snapshot.get("workers")
    need(isinstance(repos, list) and isinstance(workers, list), "provider inventory missing")
    names = [r for r in repos if r.get("full_name", "").casefold() == repo.casefold()]
    matches = [w for w in workers if w.get("name") == project]
    need(len(names) <= 1 and len(matches) <= 1, "ambiguous provider targets; reconcile before retry")
    if names:
        r = names[0]
        need(r.get("private") is True and r.get("project_id") == project and r.get("id"), "repository collision, visibility or association mismatch")
    if matches:
        w = matches[0]
        need(w.get("project_id") == project and w.get("id") and names and w.get("repository_id") == names[0]["id"],
             "Worker collision or association mismatch")
        need(w.get("access_all_traffic") is True or w.get("all_urls_disabled") is True, "Worker not protected or closed; stop before content")
    else:
        count = snapshot.get("workers_count")
        need(type(count) is int and 0 <= count < 100, "Worker capacity unavailable or exhausted")
    for k in ("build_minutes_remaining", "access_seats_remaining"):
        remaining = snapshot.get(k)
        need(type(remaining) is int and remaining > 0, f"free allowance unverified or exhausted: {k}")
    return {"mode": "dry-run", "project_id": project, "repository": repo, "private": True,
            "repository_action": "reuse" if names else "create-private", "worker": project,
            "worker_action": "reuse" if matches else "create-closed-placeholder",
            "workers_dev": False, "preview_urls": False, "routes": [], "content_deploy": False,
            "next": "Verify exact provider authorization, create/reconcile private repo, then create closed harmless Worker; prove all-traffic Access before content."}


def plan(client):
    need(client["hosting"]["kind"] == "pages" and client["status"] == "onboarding",
         "only an onboarding Pages project can be provisioned")
    return {"mode":"dry-run","operation":"create-empty-pages-project","target":target(client),
            "payload":{"name":client["hosting"]["project"],"production_branch":"main"},
            "deploy":False,"change_dns":False,"create_account":False,"cost_approval_required":True}


def create(client, approved_plan, record, token, account):
    need(approved_plan == plan(client), "provision plan target mismatch")
    approval(approved_plan, record)
    need(token and account == client["hosting"]["account"], "missing credential or incorrect account")
    req = Request(f"https://api.cloudflare.com/client/v4/accounts/{account}/pages/projects",
                  method="POST", headers={"Authorization":f"Bearer {token}","Content-Type":"application/json"},
                  data=json.dumps(approved_plan["payload"]).encode())
    try:
        with urlopen(req, timeout=20) as response:
            value = json.load(response)
        result = value.get("result") or {}
        need(value.get("success") is True and result.get("name") == client["hosting"]["project"]
             and result.get("production_branch") == "main" and not result.get("source")
             and bool(result.get("id")), "unexpected project response; inspect account before retry")
        return {"created":True,"project_id":result["id"],"target":target(client),"deployed":False,
                "next":"Verify project in dashboard; no publication or DNS change performed."}
    except (OSError, URLError, ValueError, TypeError) as exc:
        # Do not retry an ambiguous mutation; operator reconciles provider state first.
        raise OpsError("provisioning failed or unverified; inspect account before retry") from exc


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry")
    p.add_argument("--client")
    p.add_argument("--preview-identity", help="Dry-run only: canonical business HTTPS URL")
    p.add_argument("--snapshot", help="Private current provider observation JSON (no credentials)")
    p.add_argument("--approval")
    p.add_argument("--execute",action="store_true")
    a = p.parse_args()
    try:
        if a.preview_identity:
            need(a.snapshot and not a.execute and not a.registry and not a.client, "preview plan is dry-run only; use current private snapshot")
            print(json.dumps(preview_plan(a.preview_identity, read(a.snapshot)), indent=2))
            sys.exit(0)
        need(a.registry and a.client, "registry and client required for paid Pages action")
        c = select(read(a.registry),a.client)
        proposal = plan(c)
        if a.execute:
            need(a.approval, "written authorization record required")
            proposal = create(c,proposal,read(a.approval),os.environ.get("CLOUDFLARE_API_TOKEN"),os.environ.get("CLOUDFLARE_ACCOUNT_ID"))
        print(json.dumps(proposal,indent=2))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print("Provisioning blocked or unverified; inspect exact private approval and provider.",file=sys.stderr)
        sys.exit(2)
