#!/usr/bin/env python3
"""Private client operations CLI. No DNS mutation, publishing or email by default."""
import argparse
import datetime as dt
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts import care_plans


class OpsError(ValueError):
    pass


def need(condition, message):
    if not condition:
        raise OpsError(message)


def now():
    return dt.datetime.now(dt.timezone.utc)


def read(path):
    with Path(path).open(encoding="utf-8") as stream:
        return json.load(stream)


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, indent=2, sort_keys=True)
            stream.write("\n")
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def slug(value):
    return isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", value)


def domain(value):
    return isinstance(value, str) and len(value) <= 253 and bool(re.fullmatch(
        r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}", value))


def safe_path(value):
    return isinstance(value, str) and value.startswith("/") and not value.startswith("//") and not any(
        c in value for c in ("?", "#", "\\", "\r", "\n", " "))


def validate(registry):
    need(isinstance(registry, dict) and registry.get("version") == 1, "registry version must be 1")
    clients = registry.get("clients")
    need(isinstance(clients, list), "clients must be a list")
    ids, domains, repos, accounts, projects = set(), set(), set(), set(), set()
    for client in clients:
        need(isinstance(client, dict), "client must be an object")
        for k in ("id", "domain", "repository", "hosting", "plan", "paths", "status"):
            need(k in client, f"missing {k}")
        cid, host, repo = client["id"], client["domain"], client["repository"]
        need(slug(cid) and cid not in ids, "invalid or duplicate client ID")
        need(domain(host) and host not in domains, "invalid or duplicate domain")
        need(isinstance(repo, str) and re.fullmatch(r"[\w.-]+/[\w.-]+", repo) and repo.lower() not in repos,
             "invalid or duplicate repository")
        hosting = client["hosting"]
        need(isinstance(hosting, dict) and hosting.get("kind") in ("pages", "worker"), "invalid hosting kind")
        account, project = hosting.get("account"), hosting.get("project")
        need(isinstance(account, str) and re.fullmatch(r"[0-9a-f]{32}", account), "invalid account ID")
        need(slug(project), "invalid project")
        # Separate client-owned accounts are intentionally mandatory in this starter.
        need(account not in accounts and (account, project) not in projects, "shared account/project not allowed")
        try:
            care_plans.terms(client["plan"], client.get("plan_version", 1))
        except ValueError as exc:
            raise OpsError(str(exc)) from exc
        need(client["status"] in ("onboarding", "active", "offboarding", "closed"), "unknown status")
        paths = client["paths"]
        need(isinstance(paths, list) and 1 <= len(paths) <= 20 and all(safe_path(p) for p in paths)
             and len(set(paths)) == len(paths) and "/" in paths, "invalid approved paths")
        def reject_secrets(value):
            if isinstance(value, dict):
                for key, inner in value.items():
                    need(not re.search(r"(?:password|api[_-]?key|token|secret|credential)(?:$|[_-](?!reference$))",
                                       key.lower()), "secret values forbidden in registry")
                    reject_secrets(inner)
            elif isinstance(value, list):
                for item in value:
                    reject_secrets(item)
        reject_secrets(client)
        ids.add(cid); domains.add(host); repos.add(repo.lower()); accounts.add(account); projects.add((account, project))
    return clients


def select(registry, cid):
    for client in validate(registry):
        if client["id"] == cid:
            return client
    raise OpsError("exact client ID not found")


def target(client):
    return {"client": client["id"], "domain": client["domain"], "repository": client["repository"],
            "account": client["hosting"]["account"], "project": client["hosting"]["project"],
            "kind": client["hosting"]["kind"]}


def records(snapshot, host):
    need(isinstance(snapshot, dict) and snapshot.get("domain") == host
         and snapshot.get("complete_authorized_export") is True, "complete authorized zone export required")
    rows = snapshot.get("records")
    need(isinstance(rows, list) and rows, "empty DNS export")
    normal = []
    for row in rows:
        need(isinstance(row, dict) and all(k in row for k in ("type", "name", "content", "ttl")), "incomplete record")
        need(isinstance(row["name"], str) and (row["name"] == host or row["name"].endswith("." + host)),
             "record is outside client domain")
        need(isinstance(row["type"], str) and isinstance(row["content"], str)
             and isinstance(row["ttl"], int) and row["ttl"] >= 1, "invalid record")
        normal.append(json.dumps(row, sort_keys=True))
    need(len(normal) == len(set(normal)), "duplicate DNS record")
    return set(normal)


def dns_plan(client, before, after):
    host = client["domain"]
    old, new = records(before, host), records(after, host)
    need(before.get("dnssec") == after.get("dnssec") and "dnssec" in before, "DNSSEC change requires separate review")
    need(before.get("nameservers") == after.get("nameservers") and before.get("nameservers"),
         "nameserver change requires separate registrar migration review")
    removed, added = [json.loads(x) for x in sorted(old - new)], [json.loads(x) for x in sorted(new - old)]
    allowed = {"A", "AAAA", "CNAME"}
    web_hosts = {host, "www." + host}
    for row in removed + added:
        need(row["name"] in web_hosts and row["type"] in allowed, "protected or unrelated record change blocked")
    blockers = []
    for row in before["records"]:
        value = row["content"].lower().rstrip(".")
        if row["type"] in ("MX", "SRV") and value.split()[-1:] and value.split()[-1] in web_hosts:
            blockers.append("Mail/service record depends on an apex/www address")
        if row["type"] == "TXT" and "v=spf1" in value and re.search(r"(?:^|\s)[+?~-]?(?:a|mx)(?=[:/\s]|$)", value):
            blockers.append("SPF includes address-dependent mechanism; mail review required")
    if any(row["name"] == host for row in removed + added):
        blockers.append("Apex change: confirm provider attachment, MX/SPF and DNSSEC before cutover")
    for name in web_hosts:
        types = [json.loads(r)["type"] for r in new if json.loads(r)["name"] == name]
        if "CNAME" in types and (types.count("CNAME") > 1 or "A" in types or "AAAA" in types):
            raise OpsError("conflicting CNAME and address records")
    need(any(json.loads(r)["type"] in allowed and json.loads(r)["name"] == host for r in new),
         "proposed export has no apex web record")
    return {"mode": "dry-run", "target": target(client), "remove": removed, "add": added,
            "unchanged_records": len(old & new), "before_sha256": digest(before), "after_sha256": digest(after),
            "manual_review": sorted(set(blockers)), "apply_supported": False,
            "next": "Confirm complete provider export, email and rollback; explicitly approve exact manual cutover."}


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True, stderr=subprocess.DEVNULL).strip()


def tree_manifest(folder):
    folder = Path(folder)
    need(folder.is_dir() and not folder.is_symlink(), "build directory missing or symlink")
    result = {}
    for p in sorted(folder.rglob("*")):
        need(not p.is_symlink(), "symlinks forbidden in release")
        if p.is_file():
            need(not any(part.startswith(".env") for part in p.relative_to(folder).parts), "environment file in release")
            result[p.relative_to(folder).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    need("index.html" in result, "release lacks index.html")
    return result


def deploy_plan(client, repo, build, commit):
    repo, build = Path(repo).resolve(), Path(build).resolve()
    need(build.is_relative_to(repo) and build != repo, "build must be inside checkout")
    remote = git(repo, "remote", "get-url", "origin")
    expected = client["repository"].lower()
    need(remote.lower() in (f"https://github.com/{expected}.git", f"https://github.com/{expected}",
                            f"git@github.com:{expected}.git"), "repository origin mismatch")
    need(git(repo, "rev-parse", "HEAD") == commit and re.fullmatch(r"[a-f0-9]{40}", commit), "commit mismatch")
    need(not git(repo, "status", "--porcelain"), "checkout contains uncommitted files")
    manifest = tree_manifest(build)
    return {"mode": "dry-run", "operation": "deploy-production", "target": target(client),
            "commit": commit, "build_sha256": digest(manifest), "files": len(manifest),
            "output_dir": build.relative_to(repo).as_posix()}


def approval(plan, record, current=None):
    current = current or now()
    need(record.get("approved") is True and bool(record.get("approved_by")), "explicit approval missing")
    need(record.get("plan_sha256") == digest(plan), "approval does not match exact plan")
    try:
        expiry = dt.datetime.fromisoformat(record["expires_at"])
        need(expiry.tzinfo is not None and current < expiry <= current + dt.timedelta(days=7), "approval expired or too broad")
    except (KeyError, TypeError, ValueError) as exc:
        raise OpsError("invalid approval expiry") from exc
    return True


def backup(folder, destination, plan):
    folder, destination = Path(folder).resolve(), Path(destination).resolve()
    need(not destination.exists() and not destination.is_relative_to(folder), "backup destination must be new and outside build")
    manifest = tree_manifest(folder)
    need(plan.get("build_sha256") == digest(manifest), "release digest mismatch")
    destination.mkdir(parents=True)
    shutil.copytree(folder, destination / "files")
    write(destination / "manifest.json", {"plan": plan, "files": manifest, "created_at": now().isoformat()})
    verify_backup(destination, plan["target"])
    return {"backup": str(destination), "files": len(manifest), "verified": True}


def verify_backup(folder, expected_target):
    folder = Path(folder)
    manifest = read(folder / "manifest.json")
    need(manifest["plan"]["target"] == expected_target, "backup belongs to another client")
    actual = tree_manifest(folder / "files")
    need(actual == manifest["files"] and digest(actual) == manifest["plan"]["build_sha256"],
         "backup missing or corrupted")
    return manifest


def check(client, timeout=10):
    host = client["domain"]
    results = []
    for path in client["paths"]:
        start = time.monotonic()
        conn = http.client.HTTPSConnection(host, timeout=timeout, context=ssl.create_default_context())
        try:
            conn.connect()
            cert = conn.sock.getpeercert()
            expiry = ssl.cert_time_to_seconds(cert["notAfter"])
            conn.request("GET", path, headers={"User-Agent": "ManagedWebsiteHealth/1"})
            response = conn.getresponse()
            # Do not follow redirects or retrieve/store customer data.
            response.read(4096)
            results.append({"path": path, "status": response.status, "ok": 200 <= response.status < 400,
                            "ms": round((time.monotonic() - start) * 1000),
                            "tls_days": int((expiry - time.time()) / 86400)})
        except (OSError, http.client.HTTPException, ValueError):
            results.append({"path": path, "ok": False, "error": "connection_or_tls_failure"})
        finally:
            conn.close()
    return {"client": client["id"], "at": now().isoformat(), "checks": results, "ok": all(x["ok"] for x in results)}


def monitor_record(client, state, sample):
    need(sample.get("client") == client["id"] and isinstance(sample.get("ok"), bool), "invalid or wrong-client observation")
    when = dt.datetime.fromisoformat(sample["at"])
    need(when.tzinfo is not None, "observation needs timezone")
    need(state.get("client", client["id"]) == client["id"], "wrong-client monitoring state")
    observations = state.get("observations", [])
    if observations:
        need(when > dt.datetime.fromisoformat(observations[-1]["at"]), "duplicate/out-of-order observation")
    fails = state.get("consecutive_failures", 0)
    incident = state.get("incident", False)
    event = None
    fails = 0 if sample["ok"] else fails + 1
    if fails >= 2 and not incident:
        incident, event = True, "incident-open"
    elif sample["ok"] and incident:
        incident, event = False, "incident-recovered"
    return {"client": client["id"], "consecutive_failures": fails, "incident": incident,
            "event": event, "observations": (observations + [{"at": sample["at"], "ok": sample["ok"]}])[-10000:]}


def allowance(client, entries, month):
    need(re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month), "month must be YYYY-MM")
    used = 0
    for entry in entries:
        if entry.get("client") != client["id"]:
            continue
        need(isinstance(entry.get("minutes"), int) and entry["minutes"] >= 0, "invalid time entry")
        if entry.get("date", "").startswith(month + "-") and entry.get("category") == "minor-content":
            used += entry["minutes"]
    cap = care_plans.terms(client["plan"], client.get("plan_version", 1))["included_minutes"]
    return {"included": cap, "used": used, "remaining": max(0, cap - used), "overage": max(0, used - cap)}


def report(client, state, entries, month):
    need(state.get("client", client["id"]) == client["id"], "wrong-client state")
    time_result = allowance(client, entries, month)
    period = dt.date.fromisoformat(month + "-01")
    next_month = (period.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    expected = (next_month - period).days * 96
    # Coverage is capped at distinct 15-minute slots; closely spaced samples cannot inflate it.
    slots = {}
    for sample in state.get("observations", []):
        need(isinstance(sample.get("ok"), bool), "invalid monitor observation")
        when = dt.datetime.fromisoformat(sample["at"]).astimezone(dt.timezone.utc)
        if when.strftime("%Y-%m") == month:
            slot = int(when.timestamp()) // 900
            slots[slot] = slots.get(slot, True) and sample["ok"]
    measured = round(100 * sum(slots.values()) / len(slots), 2) if slots else None
    terms = care_plans.terms(client["plan"], client.get("plan_version", 1))
    return {"client": client["id"], "period_utc": month, "plan": client["plan"], "plan_terms": terms,
            "sampled_availability_percent": measured, "monitor_coverage_percent": round(100 * len(slots) / expected, 2),
            "sampled_slots": len(slots), "expected_full_month_slots": expected, "incident_open": state.get("incident", False),
            "minor_update_minutes": time_result, "traffic": None, "search": None,
            "form_delivery": "unverified", "performance": "unmeasured", "maintenance": "requires evidence review",
            "note": "Availability is sampled, not an SLA. Missing data is not downtime or uptime. UTC full-month coverage."}


def portfolio(registry):
    clients = validate(registry)
    active = [c for c in clients if c["status"] == "active"]
    monthly = sum(care_plans.terms(c["plan"], c.get("plan_version", 1))["monthly_price_usd"] for c in active)
    return {"active": len(active), "monthly_revenue_usd": monthly,
            "clients": [{**target(c), "plan": c["plan"], "status": c["status"],
                         "operations": c.get("operations", {})} for c in clients]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate")
    sub.add_parser("portfolio")
    for name, args in {
        "dns-plan": ["before", "after"], "deploy-plan": ["repo", "build", "commit"],
        "verify-approval": ["plan", "record"], "backup": ["build", "destination", "plan"],
        "verify-backup": ["folder"], "check": [], "monitor-record": ["state", "sample"],
        "allowance": ["entries", "month"], "report": ["state", "entries", "month"],
    }.items():
        cmd = sub.add_parser(name)
        cmd.add_argument("client")
        for arg in args:
            cmd.add_argument(arg)
    args = parser.parse_args()
    try:
        registry = read(args.registry)
        if args.command in ("validate", "portfolio"):
            result = {"valid_clients": len(validate(registry))} if args.command == "validate" else portfolio(registry)
        else:
            c = select(registry, args.client)
            command = args.command
            if command == "dns-plan":
                result = dns_plan(c, read(args.before), read(args.after))
            elif command == "deploy-plan":
                result = deploy_plan(c, args.repo, args.build, args.commit)
            elif command == "verify-approval":
                plan = read(args.plan)
                need(plan.get("target") == target(c), "wrong client approval")
                result = {"approved": approval(plan, read(args.record)), "plan": plan}
            elif command == "backup":
                plan = read(args.plan)
                need(plan.get("target") == target(c), "wrong client backup")
                result = backup(args.build, args.destination, plan)
            elif command == "verify-backup":
                result = verify_backup(args.folder, target(c))
            elif command == "check":
                result = check(c)
            elif command == "monitor-record":
                state = read(args.state) if Path(args.state).exists() else {}
                result = monitor_record(c, state, read(args.sample))
                write(args.state, result)
            elif command == "allowance":
                result = allowance(c, read(args.entries), args.month)
            elif command == "report":
                result = report(c, read(args.state), read(args.entries), args.month)
        print(json.dumps(result, indent=2))
    except (OpsError, OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"Operations blocked: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
