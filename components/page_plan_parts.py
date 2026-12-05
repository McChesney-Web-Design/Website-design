"""Compile one opt-in, evidence-led path across the existing site assembler."""
from html import escape

JOURNEYS = {
    "planned-project": ("Request an estimate", "split"),
    "commercial-estimating": ("Contact estimating", "capability"),
    "inspection": ("Request an inspection", "split"),
    "recurring-service": ("Ask about service plans", "split"),
    "urgent-service": ("Call the team", "split"),
}
PROOF_LABELS = {
    "fact": "What to know", "project": "From the work", "capability": "How we work",
    "inspection": "What we check", "plan": "What is included",
}


def compile_plan(raw, routes, inquiry, fact, original):
    """Resolve facts and validate graph; task notes are intentionally never rendered."""
    if raw is None:
        return None
    if not isinstance(raw, dict) or raw.get("journey") not in JOURNEYS:
        raise ValueError("Choose one supported evidence-led journey")
    journey = raw["journey"]
    cta, default_layout = JOURNEYS[journey]
    coverage = fact(raw.get("coverage_fact"), "service_area")
    rows = raw.get("routes")
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("Page plan requires a route record for every approved route")
    paths = [row.get("path") for row in rows]
    if any(not isinstance(path, str) for path in paths) or set(paths) != set(routes) or len(paths) != len(routes):
        raise ValueError("Page plan routes must match approved site routes exactly once")
    planned = {}
    for row in rows:
        path = row["path"]
        task = row.get("task")
        if not isinstance(task, str) or not task.strip() or len(task) > 180:
            raise ValueError(f"Record the concise visitor task for {path}")
        layout = row.get("hero_layout", default_layout)
        if layout not in {"split", "editorial", "capability"}:
            raise ValueError(f"Unsupported hero layout for {path}")
        proof = row.get("proof")
        if proof is None and (path != inquiry or len(routes) == 1):
            raise ValueError(f"Provide an evidence-backed proof block for {path}")
        if proof is not None:
            if not isinstance(proof, dict) or proof.get("kind") not in PROOF_LABELS:
                raise ValueError(f"Unsupported proof kind for {path}")
            image = proof.get("image")
            if proof["kind"] == "project" and not image:
                raise ValueError("Project proof requires an authentic company work image")
            if image is not None:
                if not isinstance(image, dict):
                    raise ValueError("Proof images use the standard figure schema")
                original(image.get("asset"), "company-photo")
                if image.get("mobile_asset"):
                    original(image["mobile_asset"], "company-photo")
            support = proof.get("supporting_facts", [])
            if not isinstance(support, list) or len(support) > 3:
                raise ValueError("Use up to three verified supporting facts per proof block")
            proof = {
                "kind": proof["kind"], "title": fact(proof.get("title_fact")),
                "description": fact(proof.get("description_fact")),
                "support": [fact(fid) for fid in support], "image": image,
            }
        next_route = row.get("next_route")
        if next_route is not None and (not isinstance(next_route, str) or next_route not in routes or next_route == path or path == inquiry):
            raise ValueError(f"Invalid next route for {path}")
        planned[path] = {"layout": layout, "proof": proof, "next_route": next_route or inquiry}
    for start in planned:
        current, seen = start, set()
        while current != inquiry:
            if current in seen:
                raise ValueError("Each planned route must lead to inquiry without a cycle")
            seen.add(current)
            current = planned[current]["next_route"]
    kinds = {row["proof"]["kind"] for row in planned.values() if row["proof"]}
    if journey == "commercial-estimating" and len(routes) == 1:
        row = planned["/"]["proof"]
        if row["kind"] != "project" or not raw.get("capability_fact"):
            raise ValueError("A one-page commercial plan needs a verified capability and a real project")
        row["support"].insert(0, fact(raw["capability_fact"]))
    elif journey == "commercial-estimating":
        if not {"capability", "project"} <= kinds:
            raise ValueError("Commercial estimating requires capability proof and an actual project")
        current, chain = "/", []
        while True:
            row = planned[current]
            if row["proof"]:
                chain.append(row["proof"]["kind"])
            if current == inquiry:
                break
            current = row["next_route"]
        if "capability" not in chain or "project" not in chain or chain.index("capability") > chain.index("project"):
            raise ValueError("Commercial homepage path must lead from capability to actual project to estimating")
    if journey == "inspection" and "inspection" not in kinds:
        raise ValueError("An inspection plan needs verified evidence of what the crew checks")
    if journey == "recurring-service" and "plan" not in kinds:
        raise ValueError("A recurring service plan needs verified inclusions")
    return {"journey": journey, "coverage": coverage, "cta": cta, "routes": planned}


def proof_section(proof, figure):
    image = figure(proof["image"]) if proof["image"] else ""
    items = "".join(f"<li>{escape(item)}</li>" for item in proof["support"])
    supporting = f"<ul>{items}</ul>" if items else ""
    return (
        '<section id="work" class="assembly-section page-plan-proof" aria-labelledby="page-plan-proof-title">'
        f'<div><p class="eyebrow">{PROOF_LABELS[proof["kind"]]}</p>'
        f'<h2 id="page-plan-proof-title">{escape(proof["title"])}</h2>'
        f'<p>{escape(proof["description"])}</p>{supporting}</div>{image}</section>'
    )


def end_section(label, href):
    return (
        '<section class="assembly-section page-plan-end" aria-label="Next step">'
        f'<a class="primary" href="{escape(href, quote=True)}">{escape(label)}'
        ' <span aria-hidden="true">↗</span></a></section>'
    )
