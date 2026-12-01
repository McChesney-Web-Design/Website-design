#!/usr/bin/env python3
"""Selective agency learning lookup and private closeout. Never publishes or changes skills."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path

try:
    from . import project_workflow as project
except ImportError:
    import project_workflow as project

ROOT = project.ROOT
INDEX = ROOT / "knowledge/lessons.json"
CLASSES = {
    "company-requirement", "owner-preference", "industry-principle", "design-principle",
    "technical-solution", "component-improvement", "workflow-improvement", "efficiency-improvement",
    "hypothesis", "mistake-prevention"
}
STATUSES = {"private-recorded", "proposed", "implemented", "verified", "hypothesis"}
EVENTS = {"milestone", "completion", "significant-problem", "consequential-feedback", "release"}
CORE_TARGETS = ("AGENTS.md", ".github/", ".agents/skills/", "operations/", "standards/", "workflows/", "sources.json")


def load_index(path=INDEX):
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("version") != 1 or not isinstance(data.get("lessons"), list):
        raise ValueError("Unsupported learning index")
    return data["lessons"]


def validate_lesson(lesson, public=False):
    problems = []
    if not isinstance(lesson, dict):
        return ["lesson must be an object"]
    for key in ("id", "summary", "cause", "conditions", "limitations"):
        if not isinstance(lesson.get(key), str) or not lesson[key].strip():
            problems.append(f"missing {key}")
    classification, visibility = lesson.get("classification"), lesson.get("visibility")
    if classification not in CLASSES or visibility not in {"project", "owner", "agency"}:
        problems.append("invalid classification or visibility")
    if classification == "company-requirement" and visibility != "project":
        problems.append("Company requirements stay in their own project")
    if classification == "owner-preference" and visibility != "owner":
        problems.append("Owner preferences stay in the private owner index")
    if "resource_ids" in lesson and (not isinstance(lesson["resource_ids"], list) or not all(isinstance(x, str) and re.fullmatch(r"[a-z0-9-]+@\d+\.\d+\.\d+", x) for x in lesson["resource_ids"])):
        problems.append("resource_ids must identify resource@version")
    if "preference_strength" in lesson and (visibility != "owner" or lesson["preference_strength"] not in {"strong", "optional", "context-specific", "rejected"}):
        problems.append("Preference strength belongs in the owner-private index")
    if public and visibility != "agency":
        problems.append("Public index contains private lesson")
    kinds = lesson.get("project_kinds")
    if kinds is not None and (not isinstance(kinds, list) or not kinds or not all(x in {"new", "existing"} for x in kinds)):
        problems.append("Invalid project_kinds filter")
    if public and any(k in lesson for k in ("client", "client_name", "client_id", "owner", "owner_name", "private_evidence", "project_id", "personal_data")):
        problems.append("Private identifiers/evidence are not allowed in the public index")
    for key in ("topics", "industries", "evidence"):
        values = lesson.get(key)
        if not isinstance(values, list) or not values or not all(isinstance(x, str) and x.strip() for x in values):
            problems.append(f"{key} must be a nonempty list of strings")
    if public:
        # Only repository-contained, sanitized evidence paths. Never copy source
        # URLs, private paths, credentials or client-specific records into the index.
        for path in lesson.get("evidence", []):
            if not isinstance(path, str) or not public_target(path):
                problems.append("Public lesson requires sanitized repository evidence")
        # This check cannot detect all private data; author reviews free text.
        text = " ".join(str(lesson.get(k, "")) for k in ("summary", "cause", "conditions", "limitations"))
        if re.search(r"https?://|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|(?:\d[ -]?){10,}", text):
            problems.append("Remove source URLs and identifiable contact details from public lesson")
    action = lesson.get("action", {})
    if not isinstance(action, dict) or action.get("status") not in STATUSES or not action.get("target"):
        problems.append("Every lesson requires an actionable target and status")
        return problems
    status = action["status"]
    if status in {"implemented", "verified"} and not action.get("validation"):
        problems.append("Implemented/verified must name validation or review evidence")
    if status == "verified" and public and any(not public_target(x) for x in action.get("validation", [])):
        problems.append("Verified public lesson needs repository-contained validation")
    if public and not public_target(action["target"]):
        problems.append("Public action must point to an existing toolkit resource")
    if classification == "hypothesis" and status not in {"hypothesis", "proposed"}:
        problems.append("Hypotheses cannot be represented as verified rules")
    if visibility == "agency" and status in {"implemented", "verified"} and not public:
        # Project reviews reference an actual branch/PR or recorded test, not an aspirational 'applied'.
        if not action.get("change_ref") or not action.get("validation"):
            problems.append("Agency implementation requires actual change reference and verification")
        if str(action["target"]).startswith(CORE_TARGETS) and not action.get("approval_ref"):
            problems.append("Core agency changes require a branch/PR or recorded approval reference")
    return problems


def public_target(path):
    try:
        if any(part in {".git", ".agency", ".agency-private-knowledge", "private", "clients", "prospects", "artifacts", "node_modules"}
               or part.startswith(".env") for part in Path(path).parts):
            return False
        return project.within(ROOT, path).is_file() or project.within(ROOT, path).is_dir()
    except (ValueError, TypeError, OSError):
        return False


def validate_index(lessons):
    errors, ids = [], set()
    for lesson in lessons:
        key = lesson.get("id") if isinstance(lesson, dict) else None
        errors += [f"{key}: {x}" for x in validate_lesson(lesson, public=True)]
        if key in ids:
            errors.append(f"duplicate lesson id: {key}")
        ids.add(key)
    return errors


def select(lessons, industry, topics, limit=5, kind=None):
    """Small deterministic lookup; no unrelated full-text documents loaded."""
    wanted = {str(x).strip().casefold() for x in topics if x}
    trade = str(industry).casefold()
    candidates = []
    for lesson in lessons:
        if lesson.get("visibility") == "project":
            continue
        if kind and lesson.get("project_kinds") and kind not in lesson["project_kinds"]:
            continue
        trades = {x.casefold() for x in lesson.get("industries", [])}
        specific = any(t != "all" and (t in trade or trade in t and trade) for t in trades)
        if "all" not in trades and not specific:
            continue
        overlap = wanted & {t.casefold() for t in lesson.get("topics", [])}
        if not overlap:
            continue
        candidates.append((len(overlap) * 2 + int(specific), lesson))
    candidates.sort(key=lambda row: (-row[0], row[1]["id"]))
    return [{k: lesson[k] for k in ("id", "classification", "summary", "conditions", "limitations", "action", "visibility")}
            for _, lesson in candidates[:limit]]


def owner_store(workspace, path=None):
    # An explicitly configured owner-private location is preferred. The default
    # is a sibling of private projects, never a file in the public toolkit.
    raw = path or os.environ.get("AGENCY_PRIVATE_KNOWLEDGE")
    target = Path(raw).expanduser().resolve() if raw else (workspace.parent / ".agency-private-knowledge/owner-lessons.json").resolve()
    if target == ROOT or ROOT in target.parents or target.is_relative_to(workspace):
        raise ValueError("Owner preferences require a separate private agency knowledge location")
    return target


def read_owner(workspace, path=None):
    target = owner_store(workspace, path)
    if not target.is_file():
        return []
    entries = load_index(target)
    if any(x.get("visibility") != "owner" or validate_lesson(x) for x in entries):
        raise ValueError("Owner-private knowledge has invalid or improperly classified records")
    return entries


def write_owner(target, lessons):
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent, delete=False) as f:
        json.dump({"version": 1, "lessons": lessons}, f, indent=2, ensure_ascii=False)
        f.write("\n")
        name = f.name
    os.replace(name, target)


def closeout(state, workspace, review, private_store=None):
    """Commit a *private* retrospective and preference updates; agency changes are explicit PR work."""
    if not isinstance(review, dict) or review.get("event") not in EVENTS or not review.get("summary"):
        raise ValueError("Closeout requires a meaningful event and summary")
    lessons = review.get("lessons", [])
    if not isinstance(lessons, list) or (not lessons and not review.get("no_reusable_lesson")):
        raise ValueError("Identify real lessons or explicitly record no reusable lesson")
    if lessons and review.get("no_reusable_lesson"):
        raise ValueError("Conflicting closeout: lessons and no-new-lesson")
    required = ("state", "feedback", "technical", "design", "mistakes", "validation", "research", "privacy", "pending_proposals")
    checklist = review.get("checklist", {})
    if not isinstance(checklist, dict) or any(not isinstance(checklist.get(k), str) or not checklist[k].strip() for k in required):
        raise ValueError("Complete focused closeout checklist; document not-applicable and limitations")
    seen = set()
    for lesson in lessons:
        errors = validate_lesson(lesson)
        if errors:
            raise ValueError(f"Lesson {lesson.get('id')}: {'; '.join(errors)}")
        if lesson["id"] in seen:
            raise ValueError("duplicate closeout lesson")
        seen.add(lesson["id"])
    owners = [x for x in lessons if x["visibility"] == "owner"]
    if owners:
        existing = {x["id"]: x for x in read_owner(workspace, private_store)}
        existing.update({x["id"]: x for x in owners})
        write_owner(owner_store(workspace, private_store), list(existing.values()))
    report = {"title": "How Our Agency Improved", "event": review["event"], "summary": review["summary"],
              "no_reusable_lesson": bool(review.get("no_reusable_lesson")),
              "checklist": checklist, "lessons": lessons,
              "agency_actions": [{"id": x["id"], **x["action"]} for x in lessons if x["visibility"] == "agency"]}
    reuse = state.get("resource_reuse", {})
    report["resource_reuse"] = {"selected": reuse.get("selected", []), "review": reuse.get("review", {}),
                                "candidate_proposals": review.get("resource_candidates", [])}
    # Retain the history on meaningful milestones instead of replacing past observations.
    state["learning"].setdefault("history", []).append(report)
    state["learning"]["reviewed_event_ids"] = sorted({x["id"] for x in state["learning"].get("events", [])})
    state["learning"]["closeout"] = {"event": review["event"], "summary": review["summary"],
                                     "lesson_ids": [x["id"] for x in lessons],
                                     "pending": [x["id"] for x in lessons if x["action"]["status"] in {"proposed", "hypothesis"}]}
    output = project.within(workspace, ".agency/learning-report.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    project.record_stage(state, workspace, "closeout")
    project.save(workspace, state)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate-index")
    lookup = sub.add_parser("lookup")
    lookup.add_argument("--workspace", required=True, type=Path)
    lookup.add_argument("--topic", action="append", required=True)
    lookup.add_argument("--private-index")
    end = sub.add_parser("closeout")
    end.add_argument("--workspace", required=True, type=Path)
    end.add_argument("--review", required=True, help="Workspace-relative reviewed JSON")
    end.add_argument("--private-index")
    args = parser.parse_args()
    try:
        if args.command == "validate-index":
            errors = validate_index(load_index())
            print(json.dumps({"valid": not errors, "errors": errors}, indent=2))
            return int(bool(errors))
        workspace = project.private_workspace(args.workspace)
        state = project.read(workspace)
        errors = project.issue_list(state)
        if errors:
            raise ValueError("; ".join(errors))
        if args.command == "lookup":
            entries = load_index() + read_owner(workspace, args.private_index)
            result = select(entries, state["project"]["industry"], args.topic, kind=state["project"]["kind"])
        else:
            review = json.loads(project.within(workspace, args.review).read_text(encoding="utf-8"))
            result = closeout(state, workspace, review, args.private_index)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (ValueError, KeyError, OSError, TypeError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
