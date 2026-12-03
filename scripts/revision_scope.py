"""Track consolidated revision rounds without counting agency defect corrections."""

from datetime import date

try:
    from . import commercial_packages as packages, project_workflow as project
except ImportError:
    import commercial_packages as packages
    import project_workflow as project

KINDS = ("customer-round", "agency-defect", "out-of-scope")
STATUSES = ("requested", "accepted", "completed")


def record(state, workspace, round_id, kind, status, summary, evidence=()):
    if not round_id.strip() or kind not in KINDS or status not in STATUSES or not summary.strip():
        raise ValueError("Provide a stable round ID, type, status and summary")
    package = packages.specification(state["scope"].get("package"))
    if kind == "customer-round" and status != "requested" and state["project"]["purpose"] not in {"paid", "fictional"}:
        raise ValueError("A presales request cannot consume a paid revision round")
    rounds = state["revisions"]
    old = next((row for row in rounds if row.get("id") == round_id), None)
    if old and old.get("kind") != kind:
        raise ValueError("Keep the original type for this consolidated round")
    if old and STATUSES.index(status) < STATUSES.index(old["status"]):
        raise ValueError("Revision status cannot move backward")
    if status == "completed" and (not old or old["status"] == "requested"):
        raise ValueError("Accept the revision scope before marking it complete")
    evidence_hashes = {path: project.hash_artifact(workspace, path) for path in evidence}
    prior = old.get("evidence", {}) if old else {}
    if any(project.hash_artifact(workspace, path) != sha for path, sha in prior.items()):
        raise ValueError("Preserve earlier revision evidence before adding new evidence")
    combined = prior | evidence_hashes
    if status != "requested" and not combined:
        raise ValueError("Accepted and completed revisions need private scope/evidence")
    increment = kind == "customer-round" and status in {"accepted", "completed"} and (
        not old or old["status"] == "requested")
    consumed = sum(item.get("kind") == "customer-round" and item.get("status") in {"accepted", "completed"}
                   for item in rounds)
    if increment and consumed >= package["revision_rounds"]:
        raise ValueError("Included revision rounds are used. Record a separately scoped request.")
    row = {"id": round_id, "kind": kind, "status": status, "summary": summary.strip(),
           "evidence": combined, "updated_on": date.today().isoformat()}
    if old:
        old.update(row)
    else:
        rounds.append(row)
    return {"revision": row, "included_rounds": package["revision_rounds"], "used_rounds": consumed + int(increment)}
