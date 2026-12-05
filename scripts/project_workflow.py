#!/usr/bin/env python3
"""Offline project planner and evidence ledger. No AI calls, crawls or deployments."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import date
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

try:
    from . import commercial_packages as packages, source_asset_gate
except ImportError:
    import commercial_packages as packages, source_asset_gate

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, "") and str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
CONFIG = json.loads((ROOT / "workflows/project-plan.json").read_text())
STAGES = {s["id"]: s for s in CONFIG["stages"]}
MODES = CONFIG["modes"]
TASKS = CONFIG["tasks"]
STATE = ".agency/project.json"
FACT_STATES = {"verified", "reported", "inferred", "industry", "unknown", "contradictory", "approval-required"}
RIGHTS = {"owner-approved", "licensed", "original", "illustration", "unknown", "excluded"}
DECISIONS = {"preserve", "refine", "reconstruct", "replace", "add", "remove", "repair"}
CONSTRUCTION_TRADES = ("construction", "contractor", "excavat", "grading", "land clearing", "lot development", "septic", "utilities",
                       "landscap", "hardscap", "roof", "concrete", "remodel", "home build", "hvac", "plumb", "electric", "tree service")
WEIGHTS = {"visual": 20, "brand": 15, "seo": 20, "mobile_accessibility": 15, "conversion": 10, "performance": 10, "content": 10}
GATES = ("build", "links", "functionality", "claims", "images", "overflow", "navigation", "forms",
         "preview_privacy", "metadata", "accessibility", "security_configuration", "responsive_motion")
QUESTIONS = (
    ("priority_services", "Which services or project types should we prioritize?", 10, True, "Changes page structure and lead quality."),
    ("target_customers", "Which customer and job types are the best fit?", 9, True, "Directs copy and portfolio proof."),
    ("service_area", "Which cities/counties do you actually serve, and which jobs justify traveling farther?", 10, True, "Prevents misleading local pages."),
    ("lead_process", "Who receives estimates, how should people contact you, and what information is useful?", 10, True, "Determines the conversion path and integration."),
    ("brand", "Which existing brand elements must remain, or may we refine them?", 8, False, "Prevents accidental rebranding."),
    ("photo_rights", "Can we use your logo and project photos, and do you have approved original files?", 9, True, "Controls authentic imagery and rights."),
    ("differentiators", "What can we show that proves why customers choose you?", 7, False, "Prioritizes specific proof, not generic claims."),
    ("credentials", "Which licenses, insurance, credentials or warranty claims can you document?", 9, True, "Avoids unsupported trust claims."),
    ("business_goals", "What business outcome matters most from the new site?", 8, False, "Makes the redesign measurable."),
    ("hosting", "Who owns the current domain, hosting and email, and are there integrations to retain?", 6, False, "Required before cutover; no changes now."),
)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def field(state, key):
    value = state
    for name in key.split("."):
        if not isinstance(value, dict) or name not in value:
            return None
        value = value[name]
    return value


def construction_trade(industry):
    return any(tag in str(industry).casefold() for tag in CONSTRUCTION_TRADES)


def snapshot(state, paths):
    return {name: field(state, name) for name in paths}


def private_workspace(path):
    path = Path(path).expanduser().resolve()
    if path == ROOT or ROOT in path.parents:
        raise ValueError("Use a separate private client workspace, not the agency toolkit.")
    return path


def within(workspace, relative):
    if not isinstance(relative, str) or not relative or "\\" in relative:
        raise ValueError(f"Expected a workspace-relative path: {relative!r}")
    p = PurePosixPath(relative)
    if p.is_absolute() or ".." in p.parts or p.as_posix() == ".":
        raise ValueError(f"Unsafe workspace-relative path: {relative!r}")
    target = workspace / p
    if any((workspace.joinpath(*p.parts[:i])).is_symlink() for i in range(1, len(p.parts) + 1)):
        raise ValueError(f"Symlink is not reusable evidence: {relative}")
    if not target.resolve().is_relative_to(workspace):
        raise ValueError(f"Artifact leaves workspace: {relative}")
    return target


def hash_file(path):
    sha = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def hash_artifact(workspace, relative):
    path = within(workspace, relative)
    if path.is_file():
        return hash_file(path)
    if path.is_dir():
        files = []
        for item in sorted(path.rglob("*")):
            if item.is_symlink():
                raise ValueError(f"Symlink inside evidence: {item.relative_to(workspace)}")
            if item.is_file():
                files.append([item.relative_to(path).as_posix(), hash_file(item)])
        if files:
            return digest(files)
    raise ValueError(f"Missing or empty artifact: {relative}")


def read(workspace):
    return json.loads(within(workspace, STATE).read_text(encoding="utf-8"))


def save(workspace, state):
    target = within(workspace, STATE)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent, delete=False) as f:
        json.dump(state, f, indent=2, ensure_ascii=False)
        f.write("\n")
        name = f.name
    os.replace(name, target)


def route_ok(value):
    return isinstance(value, str) and value.startswith("/") and not value.startswith("//") and not (
        any(c in value for c in ("?", "#", "\\", "%", " ")) or ".." in PurePosixPath(value).parts
    )


def https_url(value):
    try:
        p = urlsplit(value)
        return p.scheme == "https" and bool(p.hostname) and p.username is None and p.password is None
    except (ValueError, TypeError):
        return False


def issue_list(state):
    """Validate structure and cross-ledger references; never certify truth of supplied evidence."""
    errors = []
    if not isinstance(state, dict) or state.get("schema_version") != 1:
        return ["Unsupported or missing schema_version"]
    p = state.get("project", {})
    if not isinstance(p, dict):
        return ["project must be an object"]
    for key in ("id", "name", "kind", "purpose", "redesign_level"):
        if not isinstance(p.get(key), str) or not p[key].strip():
            errors.append(f"project.{key} is required")
    if p.get("kind") not in {"new", "existing"}:
        errors.append("project.kind must be new or existing")
    if p.get("kind") == "existing":
        try:
            parsed = urlsplit(p.get("source_url", ""))
            if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
                errors.append("existing project needs a public HTTP(S) source_url without credentials")
        except (TypeError, ValueError):
            errors.append("invalid source_url")
    if p.get("purpose") not in {"paid", "presales", "fictional"}:
        errors.append("project.purpose must be paid, presales or fictional")
    if p.get("redesign_level") not in {"refinement", "preserve", "redesign", "rebrand"}:
        errors.append("invalid redesign_level")
    origin = p.get("production_origin", "")
    if origin and (not https_url(origin) or urlsplit(origin).path not in ("", "/") or urlsplit(origin).query or urlsplit(origin).fragment):
        errors.append("production_origin must be an HTTPS origin, not a page URL")
    if state.get("mode") not in MODES or state.get("task") not in TASKS:
        errors.append("invalid mode or task")
    arrays = ("sources", "facts", "questions", "assets", "routes", "preservation", "claims", "feedback", "revisions", "tasks")
    objects = ("scope", "industry", "brand", "discovery", "reconstruction", "seo", "creative", "content", "implementation",
               "critique", "qa", "preview", "sales", "handoff", "approvals", "stages", "usage", "learning")
    for name in arrays:
        if not isinstance(state.get(name), list):
            errors.append(f"{name} must be an array")
    for name in objects:
        if not isinstance(state.get(name), dict):
            errors.append(f"{name} must be an object")
    if errors:
        return errors
    reuse = state.get("resource_reuse")
    if reuse is not None and (not isinstance(reuse, dict) or not isinstance(reuse.get("review"), dict) or not isinstance(reuse.get("selected"), list)):
        errors.append("resource_reuse must contain review and selected resource list")
    if not isinstance(state["scope"].get("routes"), list) or any(not route_ok(r) for r in state["scope"].get("routes", [])):
        errors.append("scope.routes must contain valid paths")
    elif state["scope"].get("package") is not None:
        try:
            limit_issue = packages.page_limit_issue(state["scope"]["package"], state["scope"]["routes"])
        except ValueError as exc:
            limit_issue = str(exc)
        if limit_issue:
            errors.append(limit_issue)
    for key in ("source_files", "shared_files"):
        values = state["implementation"].get(key)
        if not isinstance(values, list) or not all(isinstance(x, str) and x for x in values):
            errors.append(f"implementation.{key} must be a list of relative paths")

    def indexed(name):
        found = {}
        for row in state[name]:
            if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"]:
                errors.append(f"{name}: every entry needs a string id")
                continue
            if row["id"] in found:
                errors.append(f"{name}: duplicate id {row['id']}")
            found[row["id"]] = row
        return found

    sources, facts, assets, claims, _ = (indexed(k) for k in ("sources", "facts", "assets", "claims", "questions"))
    for sid, source in sources.items():
        if not isinstance(source.get("reference"), str) or not source["reference"]:
            errors.append(f"source {sid}: reference required")
        try:
            date.fromisoformat(source["reviewed_on"])
        except (KeyError, TypeError, ValueError):
            errors.append(f"source {sid}: reviewed_on ISO date required")
    for fid, fact in facts.items():
        if fact.get("status") not in FACT_STATES or not fact.get("field") or "value" not in fact:
            errors.append(f"fact {fid}: field, classification and value required")
        refs = fact.get("source_ids", [])
        if not isinstance(refs, list) or any(not isinstance(x, str) or x not in sources for x in refs):
            errors.append(f"fact {fid}: references missing source")
        elif fact.get("status") in {"verified", "industry"} and not refs:
            errors.append(f"fact {fid}: verified/industry fact requires evidence")
    for aid, asset in assets.items():
        if asset.get("rights") not in RIGHTS or not asset.get("reference"):
            errors.append(f"asset {aid}: provenance and rights classification required")
        if asset.get("used") and asset.get("rights") in {"owner-approved", "licensed", "original", "illustration"} and not asset.get("rights_evidence"):
            errors.append(f"asset {aid}: usage requires rights evidence")
        if asset.get("kind") in {"generated", "illustration"} and asset.get("presented_as_actual"):
            errors.append(f"asset {aid}: synthetic imagery cannot represent actual company work")
    routes = set()
    for row in state["routes"]:
        if not isinstance(row, dict) or not route_ok(row.get("path")):
            errors.append("routes: expected safe absolute site paths")
            continue
        if row["path"] in routes:
            errors.append(f"duplicate route {row['path']}")
        routes.add(row["path"])
        if row.get("decision") not in DECISIONS:
            errors.append(f"route {row['path']}: preservation decision required")
    for row in state["preservation"]:
        if not isinstance(row, dict) or row.get("decision") not in DECISIONS or not row.get("reason") or not row.get("evidence"):
            errors.append("preservation: each decision requires a reason and evidence")
    pages = state["seo"].get("pages")
    if not isinstance(pages, list):
        errors.append("seo.pages must be an array")
    else:
        seen = {key: set() for key in ("route", "title", "description")}
        for row in pages:
            if not isinstance(row, dict):
                errors.append("seo page must be an object")
                continue
            if not route_ok(row.get("route")) or row.get("route") not in routes:
                errors.append(f"SEO page references unknown route: {row.get('route')}")
            for key in seen:
                value = row.get(key)
                if not isinstance(value, str) or not value.strip() or value.strip().casefold() in seen[key]:
                    errors.append(f"SEO page {row.get('route')}: missing or duplicate {key}")
                else:
                    seen[key].add(value.strip().casefold())
            if row.get("canonical") and (not https_url(row["canonical"]) or (origin and route_ok(row.get("route")) and row["canonical"] != origin.rstrip("/") + row["route"])):
                errors.append(f"SEO page {row.get('route')}: canonical conflicts with approved origin/route")
    for cid, claim in claims.items():
        refs = claim.get("fact_ids", [])
        if not isinstance(refs, list) or not all(isinstance(f, str) and f in facts for f in refs):
            errors.append(f"claim {cid}: missing fact reference")
            continue
        if claim.get("kind") not in {"business", "industry"} or claim.get("status") not in {"verified", "assumption", "unresolved", "excluded"} or not claim.get("text"):
            errors.append(f"claim {cid}: kind, status and text required")
        if claim.get("status") == "verified":
            acceptable = {"verified"} if claim.get("kind") == "business" else {"industry", "verified"}
            if not refs or any(facts[x].get("status") not in acceptable for x in refs):
                errors.append(f"claim {cid}: verified claim lacks appropriate verified evidence")
        if not isinstance(claim.get("routes", []), list) or any(not isinstance(r, str) or r not in routes for r in claim.get("routes", [])):
            errors.append(f"claim {cid}: unknown routes")
    if not isinstance(state["stages"], dict) or any(s not in STAGES or not isinstance(r, dict) for s, r in state["stages"].items()):
        errors.append("invalid stage registry")
    if any(not isinstance(a, dict) for a in state["approvals"].values()):
        errors.append("approval entries must be objects")
    if not isinstance(state["learning"].get("events"), list) or not all(isinstance(e, dict) and e.get("id") for e in state["learning"].get("events", [])):
        errors.append("learning.events must be an array")
    try:
        evaluate_scorecard(state["qa"])
    except (ValueError, TypeError) as exc:
        errors.append(str(exc))
    return errors


def score_status(qa):
    gates = qa.get("gates", {})
    if not isinstance(gates, dict):
        raise ValueError("qa.gates must be an object")
    statuses = {}
    for gate in GATES:
        entry = gates.get(gate, {})
        status = entry.get("status", "untested") if isinstance(entry, dict) else "invalid"
        if status not in {"pass", "fail", "untested", "na"}:
            raise ValueError(f"invalid gate status: {gate}")
        if status in {"pass", "na"} and not entry.get("evidence"):
            raise ValueError(f"gate {gate}: pass/na requires evidence")
        # Only a legitimately absent form can be inapplicable; other gates remain mandatory.
        if status == "na" and gate != "forms":
            raise ValueError(f"gate {gate}: cannot be inapplicable")
        statuses[gate] = status
    return statuses


def evaluate_scorecard(qa):
    statuses = score_status(qa)
    ratings = qa.get("dimensions", {})
    if not isinstance(ratings, dict) or set(ratings) - WEIGHTS.keys():
        raise ValueError("invalid QA dimension keys")
    earned, rated_max = 0, 0
    for dimension, maximum in WEIGHTS.items():
        entry = ratings.get(dimension, {})
        if not isinstance(entry, dict):
            raise ValueError(f"invalid dimension: {dimension}")
        points = entry.get("points")
        if points is None:
            continue
        if type(points) not in (int, float) or not 0 <= points <= maximum or not entry.get("evidence"):
            raise ValueError(f"dimension {dimension}: score must be within weight and cite evidence")
        if entry.get("kind") not in {"judgment", "measurement", "mixed"}:
            raise ValueError(f"dimension {dimension}: identify judgment vs measurement")
        earned += points
        rated_max += maximum
    blocked = [key for key, status in statuses.items() if status not in {"pass", "na"}]
    total = earned if rated_max == 100 else None
    return {"awarded_points": earned, "rated_max": rated_max, "score": total, "unpassed_gates": blocked,
            "professional_target_met": total is not None and total >= 90 and not blocked,
            "aspirational_target_met": total is not None and total >= 95 and not blocked}


def initial_questions(state, limit=3):
    """Choose questions with the greatest impact; don't ask a resolved field twice."""
    known = {}
    for fact in state["facts"]:
        key = fact["field"]
        # Preserve contradictions even if another source or owner supplied a value.
        if fact["status"] == "contradictory":
            known[key] = "contradictory"
        elif known.get(key) != "contradictory" and fact["status"] == "verified" and fact.get("value") not in (None, "", [], {}):
            known[key] = "verified"
    prior = {q.get("field"): q for q in state["questions"]}
    pending = []
    for key, prompt, priority, blocking, why in QUESTIONS:
        old = prior.get(key, {})
        paid_blocker = blocking and state["project"]["purpose"] == "paid"
        resolved = known.get(key) == "verified" or (old.get("status") == "not-applicable" and old.get("reason") and old.get("owner_confirmed"))
        if not paid_blocker and old.get("status") in {"answered", "deferred", "not-applicable"}:
            resolved = True
        if known.get(key) != "contradictory" and resolved:
            continue
        if old.get("status") == "open":
            prompt = old.get("prompt", prompt)
        pending.append({"id": old.get("id", key), "field": key, "prompt": prompt, "priority": priority,
                        "blocking": paid_blocker, "why": why,
                        "status": "open", "contradictory": known.get(key) == "contradictory"})
    return sorted(pending, key=lambda q: (-q["blocking"], -q["priority"], q["field"]))[:limit]


def inputs_hash(state, stage):
    dependencies = {d: state["stages"].get(d, {}).get("output_hash") for d in stage["depends"]}
    fields = snapshot(state, stage["inputs"])
    if stage["id"] == "build" and state.get("resource_reuse", {}).get("review"):
        fields["resource_reuse"] = state["resource_reuse"]
    if stage["id"] == "build" and "source_assets" in state.get("brand", {}):
        fields["source_assets"] = state["brand"]["source_assets"]
    package = state.get("scope", {}).get("package")
    if package and stage["id"] in {"intake", "research", "discovery", "seo", "direction", "content", "build", "qa", "pitch", "handoff"}:
        fields["commercial_package"] = packages.specification(package)
    return digest({"fields": fields, "dependencies": dependencies, "version": CONFIG["version"]})


def output_hash(state, stage, artifacts):
    # Discovery may add facts without invalidating prior external research; its
    # updated facts still invalidate the dependent SEO/content stages.
    keys = ["sources"] if stage["id"] == "research" else stage["outputs"]
    return digest({"fields": snapshot(state, keys), "artifacts": artifacts})


def evidence_paths(state, stage, extras=()):
    paths = list(stage["artifact"]) + list(extras)
    if stage["id"] == "build":
        paths += [state["implementation"]["output_dir"], *state["implementation"]["source_files"]]
    return sorted(set(paths))


def status_of(state, workspace, name, mode, today=None):
    stage = STAGES[name]
    record = state["stages"].get(name, {})
    if record.get("status") != "complete":
        return False, record.get("status", "not started")
    if record.get("version") != CONFIG["version"]:
        return False, "workflow contract changed"
    if stage.get("scope_sensitive") and MODES.get(record.get("mode"), {"rank": 0})["rank"] < MODES[mode]["rank"]:
        return False, "previous scope was narrower"
    today = today or date.today()
    if stage.get("fresh_days"):
        try:
            elapsed = (today - date.fromisoformat(record["completed_on"])).days
            if elapsed < 0 or elapsed >= stage["fresh_days"]:
                return False, "evidence needs freshness review"
        except (KeyError, ValueError, TypeError):
            return False, "missing evidence date"
    if name == "research":
        for source in state["sources"]:
            try:
                age = (today - date.fromisoformat(source["reviewed_on"])).days
                if age < 0 or age >= source.get("refresh_after_days", stage["fresh_days"]):
                    return False, f"source {source['id']} needs targeted refresh"
            except (ValueError, TypeError):
                return False, "invalid source freshness information"
    if record.get("input_hash") != inputs_hash(state, stage):
        return False, "relevant inputs changed"
    try:
        artifacts = {p: hash_artifact(workspace, p) for p in evidence_paths(state, stage, record.get("artifacts", {}))}
    except (ValueError, KeyError, OSError, TypeError) as exc:
        return False, f"evidence unavailable: {exc}"
    if record.get("output_hash") != output_hash(state, stage, artifacts):
        return False, "output or evidence changed"
    return True, "valid saved evidence"


def record_stage(state, workspace, name, mode=None, status="complete", extras=(), note="", today=None):
    stage = STAGES[name]
    mode = mode or state["mode"]
    if stage.get("existing_only") and state["project"]["kind"] != "existing":
        raise ValueError(f"{name} is not applicable to a new site")
    if status != "complete":
        if not note.strip():
            raise ValueError("Blocked/failed/pending stage requires a note")
        state["stages"][name] = {"status": status, "note": note, "mode": mode,
                                "version": CONFIG["version"], "input_hash": inputs_hash(state, stage)}
        return
    if name == "qa":
        # A report can record failed/untested gates. Completion means evaluated, not ready.
        build = state["stages"].get("build", {})
        if not status_of(state, workspace, "build", mode, today)[0]:
            raise ValueError("Record the current build before binding QA evidence")
        state["qa"]["build_hash"] = build["output_hash"]
    missing = [key for key in stage["required"] if field(state, key) in (None, "", [], {})]
    if missing:
        raise ValueError(f"{name} missing required deliverables: {', '.join(missing)}")
    if name == "build":
        if "resource_reuse" in state and not state["resource_reuse"].get("review") and state["task"] != "revision":
            raise ValueError("Complete targeted resource reuse review before recording build (workflows/resource-reuse.md)")
        output = within(workspace, state["implementation"]["output_dir"])
        if not output.is_dir() or not (output / "index.html").is_file():
            raise ValueError("Build output must contain index.html")
        asset_errors = source_asset_gate.issues(state, workspace)
        if asset_errors:
            raise ValueError("; ".join(asset_errors))
    if name == "preview" and state["preview"]["method"] not in {"loopback", "authenticated", "not-available"}:
        raise ValueError("Preview must be loopback/authenticated, or explicitly unavailable")
    paths = evidence_paths(state, stage, extras)
    # Visual/preview evidence cannot be inferred from a status label.
    if (name in {"baseline", "critique"} or (name == "preview" and state["preview"]["method"] != "not-available")) and not paths:
        raise ValueError(f"{name} requires actual evidence artifact(s)")
    artifacts = {p: hash_artifact(workspace, p) for p in paths}
    state["stages"][name] = {
        "status": "complete", "mode": mode, "version": CONFIG["version"],
        "completed_on": (today or date.today()).isoformat(), "input_hash": inputs_hash(state, stage),
        "output_hash": output_hash(state, stage, artifacts), "artifacts": artifacts, "note": note
    }
    counts = state["usage"].setdefault("counts", {})
    counts["stage_runs"] = counts.get("stage_runs", 0) + 1


def affected_pages(state, changed, requested, category):
    """Explicit route-file mappings win; unknown/shared dependencies widen the check."""
    all_routes = sorted({r["path"] for r in state["routes"] if r.get("decision") != "remove"})
    shared = set(state["implementation"].get("shared_files", []))
    changed = list(changed)
    if category in {"navigation", "shared", "unknown", "form"} or any(c in shared for c in changed):
        return all_routes
    affected = set(requested)
    for path in changed:
        owners = {r["path"] for r in state["routes"] if path in r.get("files", [])}
        if not owners:
            return all_routes
        affected.update(owners)
    return sorted(affected) if affected and affected <= set(all_routes) else all_routes


def compare_design(fingerprint, references, limit=3):
    """Compare declared categorical design characteristics, not image pixels."""
    traits = fingerprint.get("traits", {})
    components = fingerprint.get("components", [])
    if not isinstance(traits, dict) or not traits or not all(isinstance(v, str) and v for v in traits.values()):
        raise ValueError("creative.fingerprint.traits must describe the actual visual system")
    if not isinstance(components, list) or any(not isinstance(v, str) for v in components):
        raise ValueError("creative.fingerprint.components must name reused component variants")
    comparisons = []
    for other in references:
        if other.get("id") == fingerprint.get("id"):
            continue
        matches = sorted(k for k, v in traits.items() if str(other.get("traits", {}).get(k, "")).strip().casefold() == v.strip().casefold())
        comparisons.append({"id": other["id"], "matching_traits": matches,
                            "shared_components": sorted(set(components) & set(other.get("components", []))),
                            "review_suggested": len(matches) >= 4,
                            "evidence": other.get("evidence", "")})
    return {"note": "Trait overlap is a focused review signal, not a perceptual similarity score or automatic rejection.",
            "comparisons": sorted(comparisons, key=lambda x: (-len(x["matching_traits"]), x["id"]))[:limit]}


def launch_issues(state, workspace):
    """Release authorization is deliberately stricter than an unofficial preview."""
    problems = issue_list(state)
    if problems:
        return problems
    problems.extend(source_asset_gate.issues(state, workspace, public=True))
    if state["project"]["purpose"] != "paid":
        problems.append("Only a paid, approved client project enters launch.")
    if not state["project"].get("production_origin"):
        problems.append("Confirm production HTTPS origin.")
    package = state["scope"].get("package")
    workflow_mode = packages.specification(package)["mode"] if package else "professional"
    for name in ("build", "qa", "preview"):
        ok, why = status_of(state, workspace, name, workflow_mode)
        if not ok:
            problems.append(f"{name}: {why}")
    score = evaluate_scorecard(state["qa"])
    problems.extend(f"mandatory gate: {x}" for x in score["unpassed_gates"])
    if state["qa"].get("build_hash") != state["stages"].get("build", {}).get("output_hash"):
        problems.append("QA is not bound to the current build.")
    if not state["preview"].get("privacy_verified") or state["preview"].get("method") not in {"loopback", "authenticated"}:
        problems.append("Preview privacy has not been verified; noindex is not access control.")
    if initial_questions(state, 50) and any(q["blocking"] for q in initial_questions(state, 50)):
        problems.append("Resolve material client discovery blockers.")
    for item in state["claims"]:
        if item.get("used") and item["status"] != "verified":
            problems.append(f"Unverified published claim: {item['id']}")
    used_facts = {fid for c in state["claims"] if c.get("used") for fid in c.get("fact_ids", [])}
    for fact in state["facts"]:
        if fact["id"] in used_facts and fact.get("requires_owner_confirmation") and not fact.get("owner_confirmed"):
            problems.append(f"Owner confirmation required: {fact['id']}")
    for item in state["assets"]:
        if item.get("used") and item["rights"] not in RIGHTS - {"unknown", "excluded"}:
            problems.append(f"Asset rights not approved: {item['id']}")
    if state["project"]["redesign_level"] == "rebrand" and state["approvals"].get("brand", {}).get("status") != "approved":
        problems.append("Explicit rebrand approval required.")
    for key in ("scope", "content", "launch"):
        if state["approvals"].get(key, {}).get("status") != "approved":
            problems.append(f"{key} approval required.")
    build_hash = state["stages"].get("build", {}).get("output_hash")
    if not build_hash or state["approvals"].get("launch", {}).get("build_hash") != build_hash:
        problems.append("Launch approval must name the exact current build hash.")
    if not state["seo"]["pages"] or any(not r.get("canonical") for r in state["seo"]["pages"]):
        problems.append("Production page-level canonical plan incomplete.")
    agreed = set(state["scope"].get("routes", [])) or {r["path"] for r in state["routes"] if r.get("decision") != "remove"}
    if not agreed or not agreed <= {r["route"] for r in state["seo"]["pages"]} or not agreed <= set(state["implementation"].get("routes", [])):
        problems.append("In-scope pages must be implemented and planned in SEO.")
    return problems


def sales_ready_issues(state, workspace, *, include_delivery=True, preview_only=False):
    """Check recorded evidence, not live provider facts; missing evidence fails closed."""
    problems = issue_list(state)
    if problems:
        return problems
    problems.extend(source_asset_gate.issues(state, workspace, public=True, customer_preview=True))
    required = ("intake", "research", "industry", "brand", "discovery", "seo", "direction",
                "content", "build", "critique", "qa", "preview")
    if not preview_only:
        required += ("pitch", "closeout")
    if state["project"]["kind"] == "existing":
        required += ("audit",)
        if state["project"]["redesign_level"] in {"preserve", "refinement"}:
            required += ("baseline",)
    package = state["scope"].get("package")
    workflow_mode = packages.specification(package)["mode"] if package else "professional"
    for name in required:
        ok, why = status_of(state, workspace, name, workflow_mode)
        if not ok:
            problems.append(f"{name}: {why}")
    problems.extend(f"mandatory QA gate: {x}" for x in evaluate_scorecard(state["qa"])["unpassed_gates"])
    preview = state["preview"]
    cloud = preview.get("cloud", {})
    cloud = cloud if isinstance(cloud, dict) else {}
    if preview.get("method") != "authenticated" or preview.get("privacy_verified") is not True:
        problems.append("Actual authenticated remote preview required; loopback is QA only.")
    if cloud.get("provider") != "cloudflare" or cloud.get("repository_private") is not True:
        problems.append("Cloudflare and independent verified private GitHub repository required.")
    repo = cloud.get("repository", "")
    agency_repos = {"dmcchesney96/website-design", "mcchesney-web-design/website-design", "mcchesney-web-design/agency-resource-library"}
    if not isinstance(repo, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) or repo.casefold() in agency_repos:
        problems.append("Independent GitHub repository owner/name required.")
    url = cloud.get("url", "")
    if not isinstance(url, str) or not https_url(url) or not (urlsplit(url).hostname or "").endswith(".workers.dev"):
        problems.append("Verified Cloudflare workers.dev preview URL required.")
    commit = cloud.get("commit", "")
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        problems.append("Exact deployed Git commit required.")
    if not all(isinstance(cloud.get(k), str) and cloud[k].strip() for k in ("worker_id", "deployment_id", "repository_id")):
        problems.append("Immutable repository, Worker and deployment identifiers required.")
    build_hash = state["stages"].get("build", {}).get("output_hash")
    if not build_hash or cloud.get("build_hash") != build_hash or state["qa"].get("build_hash") != build_hash:
        problems.append("Deployment and QA must bind to exact current build evidence.")
    for key in ("access_before_content", "unauthenticated_denied", "authenticated_verified", "all_hostnames_checked", "free_capacity_verified", "zero_spend_verified"):
        if cloud.get(key) is not True:
            problems.append(f"Provider verification missing: {key}")
    def recorded_file(path, stage):
        try:
            if not within(workspace, path).is_file() or hash_artifact(workspace, path) != state["stages"].get(stage, {}).get("artifacts", {}).get(path):
                return False
            return True
        except (ValueError, OSError, TypeError):
            return False
    if preview_only:
        if not recorded_file(cloud.get("evidence"), "preview"):
            problems.append("Missing current recorded protected preview artifact.")
        return problems
    for path, stage in ((cloud.get("evidence"), "preview"), (".agency/sales-evidence.json", "pitch"),
                        ("sales-kit/manifest.json", "pitch"), (state["sales"].get("handover"), "pitch")):
        if not recorded_file(path, stage):
            problems.append(f"Missing current recorded {stage} artifact: {path or 'unspecified'}")
    try:
        packet = json.loads(within(workspace, ".agency/sales-evidence.json").read_text())
        manifest = json.loads(within(workspace, "sales-kit/manifest.json").read_text())
        try:
            from . import sales_kit
        except ImportError:
            import sales_kit
        sales_kit.validate(packet)
        if (packet.get("release") != commit or packet.get("preview_url") != url
                or packet["readiness"].get("presentation") != "pass"
                or (package and packet.get("package") != package)
                or packet.get("project_kind", "existing") != state["project"]["kind"]):
            problems.append("Sales kit must match exact deployed commit and preview, with presentation gate passed.")
        if manifest.get("private") is not True or manifest.get("input_sha256") != hash_artifact(workspace, ".agency/sales-evidence.json"):
            problems.append("Sales kit manifest does not match the private input.")
        outputs = manifest.get("outputs", {})
        for name in ("index.html", "proposal.html", "report.md", "outreach-meeting-video.md"):
            if outputs.get(name) != hash_artifact(workspace, "sales-kit/" + name):
                problems.append(f"Missing or stale sales output: {name}")
        if state["project"]["kind"] == "existing":
            seen = set()
            for comparison in packet["comparisons"]:
                viewport = str(comparison.get("viewport", "")).replace("×", "x").replace(" ", "")
                if viewport in {"1440x900", "390x844"} and urlsplit(comparison["after_url"]).hostname == urlsplit(url).hostname:
                    if recorded_file(comparison.get("annotation"), "pitch"):
                        seen.add(viewport)
            if seen != {"1440x900", "390x844"}:
                problems.append("Matched annotated original/deployed desktop and mobile evidence required.")
        else:
            for capture in packet.get("captures", []):
                if capture["preview_url"] != url or capture["release"] != commit:
                    problems.append("Website captures must match the exact preview and release.")
                path = ".agency/" + capture["file"]
                if not recorded_file(path, "pitch") or capture["sha256"] != hash_artifact(workspace, path):
                    problems.append("Website capture requires current recorded image bytes.")
    except (ValueError, KeyError, TypeError, OSError, AttributeError):
        problems.append("Sales kit or comparison evidence incomplete or invalid.")
    try:
        if not within(workspace, ".agency/progress.md").is_file():
            problems.append("Persistent progress checkpoint required.")
    except (ValueError, OSError):
        problems.append("Persistent progress checkpoint required.")
    scope = state["scope"]
    if include_delivery and (scope.get("customer_share_requested") is True or scope.get("outreach_requested") is True):
        from operations.customer_share import recorded_share

        if recorded_share(workspace, state) is None:
            problems.append("Requested customer share requires independent signed-out verification of the current release.")
    if include_delivery and scope.get("outreach_requested") is True:
        from scripts.project_completion import outreach_status

        outreach = outreach_status(workspace, state)
        if outreach["status"] not in {"prepared for handoff", "verified Gmail draft"}:
            problems.append("Requested outreach requires current, recorded draft evidence.")
        elif not outreach.get("banner"):
            problems.append("The plain-link draft is available, but full sales readiness requires a verified banner.")
    return problems


def choose_mode(task, mode=None, stored=None):
    return mode or stored or ("express" if task in {"audit", "demo", "revision"} else "professional")


def make_plan(state, workspace, task=None, mode=None, category=None, changed=(), routes=(), today=None, revision_id=None, retry_blocked=False):
    task = task or state["task"]
    if task == "resume":
        task = state["task"]
    mode = choose_mode(task, mode, state["mode"] if task == state["task"] else None)
    if task == "revision" and category is None and not changed and not routes and state.get("active_revision"):
        active = state["active_revision"]
        category, changed, routes = active["category"], active["changed"], active["routes"]
        revision_id = active.get("id")
    category = category or "unknown"
    revision_key = digest([category, sorted(changed), sorted(routes), revision_id])
    same_revision = state.get("active_revision", {}).get("key") == revision_key
    selected = list(TASKS[task])
    p = state["project"]
    full_package_build = bool(state["scope"].get("package")) and task in {"new", "redesign"}
    if full_package_build and task == "new" and p["purpose"] == "presales":
        selected.insert(selected.index("closeout"), "pitch")
    if p["kind"] == "new":
        selected = [s for s in selected if not STAGES[s].get("existing_only")]
    if p["redesign_level"] in {"redesign", "rebrand"}:
        selected = [s for s in selected if s != "baseline"]
    if p["purpose"] != "presales":
        selected = [s for s in selected if s != "pitch"]
    pending_events = [e for e in state["learning"].get("events", [])
                      if e.get("id") not in state["learning"].get("reviewed_event_ids", [])]
    if task != "launch" and mode == "express" and not pending_events and not full_package_build:
        selected = [s for s in selected if s != "closeout"]
    if pending_events and "closeout" not in selected:
        selected.append("closeout")
    if task == "revision":
        if category in {"facts", "copy", "seo"}:
            selected = ["seo", "content", *selected]
        if category == "facts":
            selected.insert(0, "discovery")
        if category == "seo":
            selected = [s for s in selected if s != "critique"]
    if task in {"visual", "seo"} and (not state["facts"] or not state["routes"]) and p["kind"] == "existing":
        # Narrow changes on a previously unseen site need targeted source context.
        selected = ["intake", "research", "audit", *selected]
    steps, pending = [], set()
    launch_blockers = launch_issues(state, workspace) if task == "launch" else []
    if task == "launch" and launch_blockers and not pending_events:
        selected = [s for s in selected if s != "closeout"]
    for name in selected:
        stage = STAGES[name]
        valid, reason = status_of(state, workspace, name, mode, today)
        if task == "revision" and not same_revision and name in {"build", "critique", "qa", "preview"}:
            valid, reason = False, "requested incremental change"
        old = state["stages"].get(name, {})
        if (not valid and old.get("status") == "blocked" and old.get("input_hash") == inputs_hash(state, stage)
                and not retry_blocked and not set(stage["depends"]) & pending):
            action, reason = "blocked", old.get("note", "previous blocker remains")
        elif not valid:
            action = "run"
        elif set(stage["depends"]) & pending:
            action, reason = "recheck", "after changed upstream output; reuse if unchanged"
        else:
            action = "reuse"
        if task == "launch" and launch_blockers and name == "handoff":
            action, reason = "blocked", "release gates/approval not satisfied"
        if name == "preview" and state.get("scope", {}).get("preview_opt_out") is True:
            action, reason = "blocked", "owner explicitly opted out of hosted preview"
        if name == "direction" and p["redesign_level"] == "rebrand" and state["approvals"].get("brand", {}).get("status") != "approved":
            action, reason = "blocked", "explicit rebrand approval required"
        if action != "blocked" and name not in {"preview", "pitch", "closeout"} and any(s["action"] == "blocked" and s["stage"] in stage["depends"] for s in steps):
            action, reason = "blocked", "prerequisite approval/action blocked"
        if action in {"run", "recheck"}:
            pending.add(name)
        step = {"stage": name, "action": action, "reason": reason}
        if action in {"run", "recheck"}:
            references = stage["references"]
            if not construction_trade(p["industry"]):
                references = [r for r in references if r not in {"knowledge/industries/construction.md", "knowledge/design/benchmarks.md"}]
            step.update({"skills": stage["skills"], "references": references, "completion": stage["completion"]})
            reuse_policy = CONFIG["resource_reuse"]
            if name in reuse_policy["applies_to"] and (task != "revision" or category in reuse_policy["revision_categories"]):
                step["reuse_first"] = "Before new assets/features, search public and authorized private catalog; record reuse/adapt/create decisions in private manifest. See workflows/resource-reuse.md."
                step["references"] = [*references, reuse_policy["reference"]]
            if name in {"research", "brand", "direction", "build", "qa"} and source_asset_gate.required(state):
                step["references"] = [*step["references"], "workflows/source-assets.md"]
                step["source_assets"] = "Resolve original company logo and photos before design. Transfer approved media and verify it in actual served markup. Record precise gaps and do not silently substitute."
            if name == "industry" and not references:
                step["industry_note"] = "No matching trade profile; use focused authoritative industry research, never unrelated construction knowledge."
            if stage.get("optional_skills"):
                step["optional_skills"] = stage["optional_skills"]
        steps.append(step)
    limits = {k: v for k, v in MODES[mode].items() if k != "rank"}
    counts = state["usage"].get("counts", {})
    exceeded = {k: {"used": counts[k], "soft_limit": v} for k, v in limits.items()
                if isinstance(v, int) and k in counts and counts[k] > v}
    result = {"project": p["name"], "task": task, "mode": mode, "soft_budgets": limits,
              "budget_overruns": exceeded, "usage_note": "Operational proxies, not credits or tokens",
              "questions": initial_questions(state) if "discovery" in selected else [], "steps": steps,
              "reused_stages": sum(s["action"] == "reuse" for s in steps), "launch_blockers": launch_blockers}
    if state["scope"].get("package"):
        result["commercial_package"] = packages.specification(state["scope"]["package"])
    try:
        from .asset_feature_plan import assess as assess_assets
    except ImportError:
        from asset_feature_plan import assess as assess_assets
    asset_plan = assess_assets(state.get("assets", []))
    result["asset_feature_plan"] = asset_plan
    if any(f["feature"] == "project-transformation-showcase" for f in asset_plan["features"]):
        for step in steps:
            if step["stage"] in {"direction", "build"} and step["action"] in {"run", "recheck"}:
                step["skills"] = [*step["skills"], "project-transformation-showcase"]
                step["asset_feature_instruction"] = "Include the planned transformations by default within scope; record implementation or reason for exclusion. Reuse approved assets, test desktop and mobile."
    result["qa_readiness"] = evaluate_scorecard(state["qa"])
    # Cheap targeted retrieval. Private client-specific requirements never leave
    # this project's manifest; owner preferences remain in the private index.
    try:
        from . import agency_learning as learning
    except ImportError:
        import agency_learning as learning
    topics = [task, category] if task == "revision" else [task, *[s["stage"] for s in steps if s["action"] == "run"]]
    if p["kind"] == "new":
        topics = [x for x in topics if x not in {"redesign", "audit", "reconstruction", "brand", "visual"}]
    if task == "revision" and category in {"typography", "image", "navigation"}:
        topics.append("visual")
    result["relevant_lessons"] = learning.select(learning.load_index() + learning.read_owner(workspace), p["industry"], topics, kind=p["kind"])
    result["learning_events"] = pending_events
    if task == "revision":
        result["affected_routes"] = affected_pages(state, changed, routes, category)
        result["checks"] = CONFIG["revision_checks"][category]
        result["revision"] = {"key": revision_key, "id": revision_id, "category": category, "changed": list(changed), "routes": list(routes)}
        if not state["routes"]:
            result["revision_limit"] = "Locate existing code and map affected routes before editing; no broad research triggered."
    return result


def new_state(name, project_id, kind, source_url, industry, purpose, task, mode, package=None):
    state = json.loads((ROOT / "templates/project-state.json").read_text())
    state["project"].update(id=project_id, name=name, kind=kind, source_url=source_url, industry=industry, purpose=purpose)
    state["task"] = task
    if package:
        state["scope"]["package"] = package
    package_mode = packages.specification(package)["mode"] if package and task in {"new", "redesign"} else None
    state["mode"] = choose_mode(task, mode, package_mode)
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, type=Path, help="Separate private client project directory")
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init")
    init.add_argument("--name", required=True)
    init.add_argument("--id", required=True)
    init.add_argument("--kind", choices=["new", "existing"], default="existing")
    init.add_argument("--url", default="")
    init.add_argument("--industry", default="")
    init.add_argument("--purpose", choices=["presales", "paid", "fictional"], default="presales")
    init.add_argument("--task", choices=TASKS, default="redesign")
    init.add_argument("--mode", choices=MODES)
    init.add_argument("--package", choices=packages.PACKAGE_IDS)
    init.add_argument("--request", help="Read an explicitly named commercial package from the user's request")
    plan = sub.add_parser("plan")
    plan.add_argument("--task", choices=[*TASKS, "resume"])
    plan.add_argument("--mode", choices=MODES)
    plan.add_argument("--package", choices=packages.PACKAGE_IDS)
    plan.add_argument("--request", help="Read an explicitly named commercial package from the user's request")
    plan.add_argument("--change", choices=CONFIG["revision_checks"])
    plan.add_argument("--changed", action="append", default=[])
    plan.add_argument("--route", action="append", default=[])
    plan.add_argument("--revision-id", help="Agent-supplied identifier for a new request, even on the same paths")
    plan.add_argument("--retry-blocked", action="store_true", help="Retry only when an actual blocker changed")
    plan.add_argument("--remember", action="store_true", help="Save mode and task for resume (no external work)")
    plan.add_argument("--customer-share-requested", action="store_true", help="Require signed-out evidence for explicitly requested sharing")
    plan.add_argument("--outreach-requested", action="store_true", help="Require current draft evidence for explicitly requested outreach")
    record = sub.add_parser("record")
    record.add_argument("stage", choices=STAGES)
    record.add_argument("--mode", choices=MODES)
    record.add_argument("--status", choices=["complete", "blocked", "failed", "pending"], default="complete")
    record.add_argument("--evidence", action="append", default=[], help="Workspace-relative artifact; repeatable")
    record.add_argument("--note", default="")
    revision = sub.add_parser("record-revision", help="Record one consolidated, evidence-backed revision round")
    revision.add_argument("--id", required=True)
    revision.add_argument("--kind", required=True, choices=("customer-round", "agency-defect", "out-of-scope"))
    revision.add_argument("--status", required=True, choices=("requested", "accepted", "completed"))
    revision.add_argument("--summary", required=True)
    revision.add_argument("--evidence", action="append", default=[])
    validate = sub.add_parser("validate")
    validation_mode = validate.add_mutually_exclusive_group()
    validation_mode.add_argument("--launch", action="store_true")
    validation_mode.add_argument("--sales-ready", action="store_true")
    validation_mode.add_argument("--source-assets-ready", action="store_true",
                                 help="Check scoped authentic logo/photo delivery against served HTML.")
    validation_mode.add_argument("--customer-share-ready", action="store_true")
    sub.add_parser("questions")
    sub.add_parser("score")
    sub.add_parser("compare-design", help="Compare declared traits against a small curated fingerprint index; not pixel similarity")
    event = sub.add_parser("event")
    event.add_argument("event_type", choices=["milestone", "completion", "significant-problem", "consequential-feedback", "release"])
    event.add_argument("--summary", required=True)
    event.add_argument("--evidence", action="append", default=[])
    usage = sub.add_parser("usage")
    usage.add_argument("counter", choices=["external_research", "competitors", "directions", "optional_reviews", "delegations", "builds", "tests", "tool_calls"])
    usage.add_argument("--add", type=int, default=1)
    usage.add_argument("--reason", default="")
    args = parser.parse_args()
    try:
        workspace = private_workspace(args.workspace)
        if args.command in {"init", "plan"}:
            requested = packages.from_request(args.request or "")
            if args.package and requested and requested != args.package:
                raise ValueError("Explicit package conflicts with the request")
            requested = args.package or requested
        if args.command == "init":
            if (workspace / STATE).exists():
                raise ValueError("Project already exists; resume it instead of overwriting history.")
            state = new_state(args.name, args.id, args.kind, args.url, args.industry, args.purpose, args.task, args.mode, requested)
            errors = issue_list(state)
            if errors:
                raise ValueError("; ".join(errors))
            save(workspace, state)
            result = {"created": str(workspace / STATE), "mode": state["mode"]}
        else:
            state = read(workspace)
            if args.command == "plan":
                if args.customer_share_requested or args.outreach_requested:
                    state["scope"]["customer_share_requested"] = True
                if args.outreach_requested:
                    state["scope"]["outreach_requested"] = True
            if args.command == "plan" and requested and requested != state["scope"].get("package"):
                state["scope"]["package"] = requested
                task = args.task if args.task not in {None, "resume"} else state["task"]
                if task in {"new", "redesign"} and args.mode is None:
                    args.mode = packages.specification(requested)["mode"]
            errors = issue_list(state)
            if errors:
                print(json.dumps({"valid": False, "errors": errors}, indent=2))
                return 1
            if args.command == "plan":
                result = make_plan(state, workspace, args.task, args.mode, args.change, args.changed, args.route,
                                   revision_id=args.revision_id, retry_blocked=args.retry_blocked)
                if args.remember:
                    if result["task"] == "revision":
                        revision = result["revision"]
                        if state.get("active_revision", {}).get("key") != revision["key"]:
                            for step in result["steps"]:
                                if step["action"] == "run":
                                    state["stages"].get(step["stage"], {}).update(status="pending")
                        state["active_revision"] = revision
                    state.update(task=result["task"], mode=result["mode"])
                    save(workspace, state)
            elif args.command == "record":
                record_stage(state, workspace, args.stage, args.mode, args.status, args.evidence, args.note)
                save(workspace, state)
                result = state["stages"][args.stage]
            elif args.command == "record-revision":
                from scripts import revision_scope

                result = revision_scope.record(state, workspace, args.id, args.kind, args.status, args.summary, args.evidence)
                save(workspace, state)
            elif args.command == "validate":
                if args.source_assets_ready:
                    errors = source_asset_gate.issues(state, workspace)
                elif args.customer_share_ready:
                    from operations.customer_share import recorded_share

                    errors = sales_ready_issues(state, workspace, include_delivery=False)
                    if recorded_share(workspace, state) is None:
                        errors.append("No current anonymous HTTP and browser verification for this exact release.")
                else:
                    errors = launch_issues(state, workspace) if args.launch else sales_ready_issues(state, workspace) if args.sales_ready else []
                result = {"valid": not errors, "errors": errors}
                print(json.dumps(result, indent=2))
                return int(bool(errors))
            elif args.command == "questions":
                result = initial_questions(state)
            elif args.command == "score":
                result = evaluate_scorecard(state["qa"])
            elif args.command == "compare-design":
                fingerprint = state["creative"].get("fingerprint")
                if not fingerprint:
                    raise ValueError("Record selected creative.fingerprint (traits and component IDs) first")
                references = json.loads((ROOT / "knowledge/design/fingerprints.json").read_text())["examples"]
                result = compare_design(fingerprint, references)
            elif args.command == "event":
                event = {"type": args.event_type, "summary": args.summary, "evidence": args.evidence}
                event["id"] = digest(event)[:20]
                events = state["learning"]["events"]
                if not any(x["id"] == event["id"] for x in events):
                    events.append(event)
                    save(workspace, state)
                result = event
            else:
                if args.add < 1:
                    raise ValueError("Usage increments must be positive")
                counts = state["usage"].setdefault("counts", {})
                counts[args.counter] = counts.get(args.counter, 0) + args.add
                if args.reason:
                    state["usage"].setdefault("overrides", []).append({"counter": args.counter, "reason": args.reason, "date": date.today().isoformat()})
                result = counts
                save(workspace, state)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (OSError, KeyError, TypeError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}, indent=2), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
