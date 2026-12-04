#!/usr/bin/env python3
"""Prepare an approved, indexable copy of a protected production candidate. Never deploys."""

import argparse
import html
import json
import re
import shutil
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from operations import ops
from scripts import commercial_packages, project_workflow as project, site_inventory

DEMO_LABELS = re.compile(r"\b(?:unofficial (?:website )?(?:demo|demonstration)|demo only|private redesign concept|"
                         r"this demonstration does not (?:collect|request|send))\b", re.I)


class HeadEdits(HTMLParser):
    """Locate the few metadata tags we own while preserving the rest of the HTML bytes."""

    def __init__(self, markup):
        super().__init__(convert_charrefs=False)
        self.line_offsets = [0]
        for match in re.finditer("\n", markup):
            self.line_offsets.append(match.end())
        self.inside = False
        self.ends = []
        self.removals = []
        self.robots = []
        self.feed(markup)
        self.close()

    def character_index(self):
        line, col = self.getpos()
        return self.line_offsets[line - 1] + col

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "head":
            if self.inside or self.ends:
                raise ValueError("Expected one HTML head")
            self.inside = True
        if tag == "meta" and ((values.get("name") or "").casefold() in {"googlebot", "bingbot"}
                              or (values.get("http-equiv") or "").casefold() == "x-robots-tag"):
            raise ValueError("Review conflicting crawler directives before staging")
        is_robots = tag == "meta" and (values.get("name") or "").casefold() == "robots"
        is_canonical = tag == "link" and "canonical" in (values.get("rel") or "").casefold().split()
        if is_robots or is_canonical:
            if not self.inside:
                raise ValueError("Crawler metadata must be inside the HTML head")
            start = self.character_index()
            self.removals.append((start, start + len(self.get_starttag_text()), ""))
            if is_robots:
                self.robots.append(set(filter(None, re.split(r"[\s,]+", (values.get("content") or "").casefold()))))

    def handle_endtag(self, tag):
        if tag == "head" and self.inside:
            self.ends.append(self.character_index())
            self.inside = False


def indexable_html(markup, canonical):
    edits = HeadEdits(markup)
    if len(edits.ends) != 1 or len(edits.robots) != 1 or not {"noindex"} <= edits.robots[0] <= {"noindex", "nofollow"}:
        raise ValueError("Review the candidate's expected simple noindex policy before staging")
    insert = edits.ends[0]
    tags = '<meta name="robots" content="index,follow">\n' + f'<link rel="canonical" href="{html.escape(canonical, quote=True)}">\n'
    for start, end, value in sorted([*edits.removals, (insert, insert, tags)], reverse=True):
        markup = markup[:start] + value + markup[end:]
    return markup


def inspect_candidate(source, state):
    for path in source.rglob("*"):
        if any(part.startswith(".") and part != ".well-known" for part in path.relative_to(source).parts):
            raise ValueError("Hidden files or directories must not enter the production candidate")
    checked = site_inventory.seo_check(source, state)
    if not checked["passed"]:
        raise ValueError("Protected candidate SEO check failed: " + "; ".join(checked["errors"]))
    pages = {page["route"]: page for page in site_inventory.inventory(source)["pages"]}
    for route, page in pages.items():
        path = source / page["file"]
        document = site_inventory.parse(path)
        if DEMO_LABELS.search(" ".join(document.text)) or any("data-preview-estimate" in attrs
                                                             or attrs.get("id") == "estimate-action" for _, attrs in document.elements):
            raise ValueError(f"Remove demonstration-only labeling and interactions before production staging: {route}")
    headers = source / "_headers"
    if headers.exists() and re.search(r"(?im)^\s*x-robots-tag\s*:", headers.read_text(encoding="utf-8")):
        raise ValueError("Review the source X-Robots-Tag policy before staging")
    return pages


def make_plan(workspace, state, source_path, output_path, fixture=False):
    source = project.within(workspace, source_path)
    output = project.within(workspace, output_path)
    if (output.exists() or output.is_relative_to(source) or source.is_relative_to(output)
            or Path(output_path).parts[0].startswith(".")):
        raise ValueError("Use a fresh staging directory separate from the current candidate and private records")
    faults = project.issue_list(state)
    if faults:
        raise ValueError("; ".join(faults))
    purpose = state["project"]["purpose"]
    host = urlsplit(state["project"].get("production_origin", "")).hostname or ""
    if fixture:
        if purpose != "fictional" or not host.endswith((".example", ".invalid", ".test")):
            raise ValueError("Fixture staging requires a fictional project and a reserved test hostname")
    elif purpose != "paid":
        raise ValueError("Only a paid project enters production SEO staging")
    package = state["scope"].get("package")
    mode = commercial_packages.specification(package)["mode"] if package else state["mode"]
    source_sha = project.hash_artifact(workspace, source_path)
    if not fixture:
        for key in ("scope", "content"):
            if state["approvals"].get(key, {}).get("status") != "approved":
                raise ValueError("Record the paid scope and content approvals before production staging")
        build = state["stages"].get("build", {})
        if (state["implementation"].get("output_dir") != source_path or build.get("artifacts", {}).get(source_path) != source_sha
                or not build.get("output_hash") or state["qa"].get("build_hash") != build["output_hash"]):
            raise ValueError("Production SEO staging requires the exact current QA-tested candidate")
        for name in ("build", "qa"):
            valid, reason = project.status_of(state, workspace, name, mode)
            if not valid:
                raise ValueError(f"Current {name} evidence required: {reason}")
        if project.evaluate_scorecard(state["qa"])["unpassed_gates"]:
            raise ValueError("Resolve mandatory candidate QA gates before production staging")
    generated = site_inventory.seo_files(state, production=True)
    pages = inspect_candidate(source, state)
    existing_redirects = source / "_redirects"
    if existing_redirects.exists() and (existing_redirects.read_text(encoding="utf-8") != generated.get("_redirects")):
        raise ValueError("Reconcile the reviewed redirect plan with the existing redirect file before staging")
    for brief in state["seo"]["pages"]:
        page = source / pages[brief["route"]]["file"]
        indexable_html(page.read_bytes().decode("utf-8"), brief["canonical"])
    return {"operation": "stage-production-indexing", "mode": "fixture" if fixture else "paid-review",
            "project_id": state["project"]["id"], "origin": state["project"]["production_origin"],
            "source": source_path, "source_sha256": source_sha, "target": output_path, "seo_sha256": ops.digest(state["seo"]),
            "planned_canonicals": sorted(brief["canonical"] for brief in state["seo"]["pages"]),
            "generated_files": sorted(generated), "updates_provider": False}


def stage(workspace, state, source, output, approval, fixture=False):
    plan = make_plan(workspace, state, source, output, fixture)
    ops.approval(plan, approval)
    source_path = project.within(workspace, source)
    target = project.within(workspace, output)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        copy = Path(tmp) / "staged"
        shutil.copytree(source_path, copy, symlinks=True)
        if project.hash_artifact(Path(tmp), "staged") != plan["source_sha256"]:
            raise ValueError("Candidate changed during staging")
        pages = {page["route"]: page for page in site_inventory.inventory(copy)["pages"]}
        for brief in state["seo"]["pages"]:
            file = copy / pages[brief["route"]]["file"]
            file.write_bytes(indexable_html(file.read_bytes().decode("utf-8"), brief["canonical"]).encode("utf-8"))
        for name, text in site_inventory.seo_files(state, production=True).items():
            (copy / name).write_text(text, encoding="utf-8")
        checked = site_inventory.seo_check(copy, state, production=True)
        if not checked["passed"]:
            raise ValueError("Staged production SEO check failed: " + "; ".join(checked["errors"]))
        staged_sha = project.hash_artifact(Path(tmp), "staged")
        if target.exists():
            raise ValueError("Staging target already exists")
        copy.rename(target)
    return {"plan_sha256": ops.digest(plan), "artifact": output, "artifact_sha256": staged_sha,
            "mode": plan["mode"], "seo_check": checked, "requires_exact_artifact_release_qa_and_approval": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--source", required=True, help="Protected client candidate directory, relative to the workspace")
    parser.add_argument("--output", required=True, help="Fresh staging directory relative to the workspace")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--approval", help="Workspace-relative approval JSON for the exact staging plan")
    parser.add_argument("--fixture", action="store_true")
    args = parser.parse_args()
    try:
        workspace = project.private_workspace(args.workspace)
        state = project.read(workspace)
        if args.apply:
            if not args.approval:
                raise ValueError("Applying requires exact staging approval")
            result = stage(workspace, state, args.source, args.output, ops.read(project.within(workspace, args.approval)), args.fixture)
        else:
            plan = make_plan(workspace, state, args.source, args.output, args.fixture)
            result = {"plan": plan, "plan_sha256": ops.digest(plan)}
        print(json.dumps(result, indent=2))
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.exit(1, f"Production SEO staging blocked: {error}\n")


if __name__ == "__main__":
    main()
