#!/usr/bin/env python3
"""Map selected verified research claims into the existing private project ledger."""

import argparse
import csv
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

try:
    from . import project_workflow as project
except ImportError:
    import project_workflow as project


def indexed_csv(file, identity, required):
    with file.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or not required <= set(reader.fieldnames) or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError(f"Unexpected research table columns: {file.name}")
        items = {}
        for line, row in enumerate(reader, 2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Malformed row {line} in {file.name}")
            key = row[identity].strip()
            if not key or key in items:
                raise ValueError(f"Missing or duplicate research ID at row {line} in {file.name}")
            items[key] = row
        return items


def add_row(rows, item):
    existing = next((row for row in rows if row["id"] == item["id"]), None)
    if existing:
        if any(existing.get(key) != value for key, value in item.items()):
            raise ValueError(f"Existing ledger record differs. Review before replacing {item['id']}.")
        return False
    rows.append(item)
    return True


def import_reviewed(workspace, package_path, mapping_path, apply=False):
    state = project.read(workspace)
    issues = project.issue_list(state)
    if issues:
        raise ValueError("; ".join(issues))
    selection = json.loads(project.within(workspace, mapping_path).read_text(encoding="utf-8"))
    if selection.get("project_id") != state["project"]["id"] or selection.get("reviewed") is not True:
        raise ValueError("Select claims explicitly for the current reviewed project")
    selected = selection.get("facts")
    if not isinstance(selected, list) or not selected:
        raise ValueError("Provide at least one reviewed claim mapping")
    manifest = project.within(workspace, package_path + "/SOURCE-MANIFEST.csv")
    claims_file = project.within(workspace, package_path + "/CLAIMS.csv")
    sources = indexed_csv(manifest, "source_id", {"source_id", "url", "accessed_on"})
    claims = indexed_csv(claims_file, "claim_id", {"claim_id", "claim", "status", "source_ids", "owner_action"})
    imported_ids = []
    added = {"facts": 0, "sources": 0}
    for mapping in selected:
        claim = claims.get(mapping["claim_id"])
        if not claim or claim["status"].strip().lower() != "verified":
            raise ValueError(f"Only a verified research claim can enter the fact ledger: {mapping['claim_id']}")
        if claim["owner_action"].strip().lower() not in {"", "none", "n/a", "not required"}:
            raise ValueError(f"Resolve the research claim’s outstanding owner action: {mapping['claim_id']}")
        field = mapping["field"]
        fact_id = mapping["fact_id"]
        if not all(isinstance(key, str) and key.strip() for key in (field, fact_id)) or fact_id in imported_ids:
            raise ValueError("Provide distinct stable fact IDs and field names")
        text = claim["claim"].strip()
        if not text or mapping.get("value", text) != text:
            raise ValueError("Import the entire verified claim as written to preserve context")
        references = list(dict.fromkeys(i.strip() for i in claim["source_ids"].split(";") if i.strip()))
        if not references or any(ref not in sources for ref in references):
            raise ValueError(f"Claim is missing source traceability: {mapping['claim_id']}")
        source_ids = []
        for ref in references:
            source = sources[ref]
            url = source["url"].strip()
            parsed = urlsplit(url)
            if not project.https_url(url) or parsed.query or parsed.fragment:
                raise ValueError("Use reviewed HTTPS source URLs without query strings or fragments")
            reviewed = date.fromisoformat(source["accessed_on"].strip())
            lease = "research-" + project.digest([package_path, ref])[:20]
            source_ids.append(lease)
            added["sources"] += add_row(state["sources"], {"id": lease, "reference": url, "reviewed_on": reviewed.isoformat()})
        item = {"id": fact_id, "field": field, "value": text, "status": "verified", "source_ids": source_ids,
                "research_claim": mapping["claim_id"]}
        added["facts"] += add_row(state["facts"], item)
        imported_ids.append(fact_id)
    issues = project.issue_list(state)
    if issues:
        raise ValueError("; ".join(issues))
    if apply and any(added.values()):
        project.save(workspace, state)
    return {"project_id": state["project"]["id"], "mode": "apply" if apply else "dry-run",
            "fact_ids": imported_ids, "new_records": added}


def main():
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--workspace", required=True, type=Path)
    cmd.add_argument("--research", required=True, help="Workspace-relative reviewed research package directory")
    cmd.add_argument("--mapping", required=True, help="Workspace-relative JSON selection with explicit reviewed claim-to-fact mappings")
    cmd.add_argument("--apply", action="store_true")
    args = cmd.parse_args()
    try:
        result = import_reviewed(project.private_workspace(args.workspace), args.research, args.mapping, args.apply)
        print(json.dumps(result, indent=2))
    except (KeyError, TypeError, ValueError, OSError) as error:
        cmd.exit(1, f"Research import blocked: {error}\n")


if __name__ == "__main__":
    main()
