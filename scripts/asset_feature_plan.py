"""Deterministic routing from manually reviewed private asset ledger; never infers image content."""
from collections import defaultdict

RIGHTS = {"owner-approved", "licensed", "original"}
SKILL = "project-transformation-showcase"

def cleared(a):
    return bool(a.get("reference") and a.get("rights") in RIGHTS and a.get("rights_evidence")
                and a.get("quality") == "usable" and a.get("kind") not in {"generated", "illustration"})

def assess(assets):
    groups = defaultdict(list)
    for a in assets:
        if a.get("project_id") and a.get("phase") in {"before", "after"} and a.get("pair_verified") is True:
            groups[a["project_id"]].append(a)
    pairs, blocked = [], []
    for pid, group in sorted(groups.items()):
        before = [a for a in group if a["phase"] == "before"]
        after = [a for a in group if a["phase"] == "after"]
        if not before or not after:
            continue
        options = [(b, a) for b in before for a in after if b.get("id") and a.get("id")
                   and b["id"] != a["id"] and cleared(b) and cleared(a)]
        if not options:
            blocked.append({"project_id": pid, "reason": "No distinct usable rights-cleared pair"})
            continue
        options.sort(key=lambda p: (not all(x.get("viewpoint") == "same" for x in p),
                                    str(p[0]["id"]), str(p[1]["id"])))
        b, a = options[0]
        mode = "scan" if b.get("viewpoint") == a.get("viewpoint") == "same" else "crossfade"
        pairs.append({"project_id": pid, "before": b["id"], "after": a["id"], "mode": mode})
    pairs.sort(key=lambda p: (p["mode"] != "scan", str(p["project_id"])))
    for i, pair in enumerate(pairs):
        pair.update({"role": "featured" if i == 0 else "secondary",
                     "desktop_trigger": "delayed-viewport" if i == 0 else "hover",
                     "mobile_trigger": "delayed-viewport", "replay": True})
    usable = [a for a in assets if cleared(a)]
    finished = [a["id"] for a in usable if a.get("id") and a.get("phase") in {"after", "finished"}]
    videos = [a["id"] for a in usable if a.get("id") and a.get("kind") == "video"]
    proof = [a["id"] for a in usable if a.get("id") and a.get("role") in {"team", "equipment", "process"}]
    features = []
    if pairs:
        features.append({"feature": SKILL, "decision": "include-by-default-within-scope",
                         "resource_queries": ["project-transformation-showcase", "media-motion", "photo-slideshow"],
                         "pairs": pairs})
    if len(finished) >= 2:
        features.append({"feature": "project-gallery-or-slideshow", "asset_ids": finished,
                         "decision": "consider; integrate with showcase if selected"})
    if videos:
        features.append({"feature": "video-hero", "asset_ids": videos, "decision": "consider"})
    if proof:
        features.append({"feature": "company-proof-photography", "asset_ids": proof, "decision": "consider"})
    return {"features": features, "blocked_pairs": blocked,
            "note": "Recommendations only; review actual evidence, scope, brand and rights. Missing metadata is not proof of absence."}
