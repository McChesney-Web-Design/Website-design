#!/usr/bin/env python3
"""Provision only an explicitly approved empty Pages Direct Upload project."""
import argparse
import json
import os
import sys
from urllib.request import Request, urlopen
from urllib.error import URLError
from ops import OpsError, approval, need, read, select, target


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
    p.add_argument("--registry",required=True)
    p.add_argument("--client",required=True)
    p.add_argument("--approval")
    p.add_argument("--execute",action="store_true")
    a = p.parse_args()
    try:
        c = select(read(a.registry),a.client)
        proposal = plan(c)
        if a.execute:
            need(a.approval, "written authorization record required")
            proposal = create(c,proposal,read(a.approval),os.environ.get("CLOUDFLARE_API_TOKEN"),os.environ.get("CLOUDFLARE_ACCOUNT_ID"))
        print(json.dumps(proposal,indent=2))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print("Provisioning blocked or unverified; inspect exact private approval and provider.",file=sys.stderr)
        sys.exit(2)
