#!/usr/bin/env python3
"""Offline inventory and SEO consistency for authorized captures or built HTML.

Never fetches websites, contacts live endpoints or publishes anything. CSS
values are literal candidates, not computed styles; browser evidence is separate.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import html
import json
from pathlib import Path
import re
import sys
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET

try:
    from .check_private_demo import parse
    from . import project_workflow as project
except ImportError:
    from check_private_demo import parse
    import project_workflow as project

MEDIA = {".svg", ".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif", ".mp4", ".woff", ".woff2", ".ttf", ".ico"}


def route_for(root, file):
    rel = file.relative_to(root).as_posix()
    return "/" + rel[:-len("index.html")] if rel == "index.html" or rel.endswith("/index.html") else "/" + rel


def sitemap_urls(path):
    if not path.is_file():
        return []
    tree = ET.parse(path)
    return sorted(str(node.text).strip() for node in tree.iter() if node.tag.rsplit("}", 1)[-1] == "loc" and node.text)


def inventory(root):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError("Inventory needs an authorized local HTML directory")
    files = sorted(p for p in root.rglob("*") if p.is_file())
    if any(p.is_symlink() or not p.resolve().is_relative_to(root) for p in files):
        raise ValueError("Do not follow symlinks outside the inventory directory")
    pages, assets, styles, hashes = [], [], [], defaultdict(list)
    for path in files:
        rel = path.relative_to(root).as_posix()
        if path.suffix.lower() == ".html":
            doc = parse(path)
            metas = {(a.get("name") or "").lower(): (a.get("content") or "") for t, a in doc.elements if t == "meta"}
            canonicals = [a.get("href", "") for t, a in doc.elements if t == "link" and "canonical" in (a.get("rel") or "").split()]
            images = [{k: a[k] for k in ("src", "srcset", "alt", "width", "height", "loading", "class") if k in a}
                      for t, a in doc.elements if t in {"img", "source"}]
            links = sorted({a["href"] for t, a in doc.elements if t == "a" and a.get("href")})
            schema, schema_errors = [], []
            for item in doc.json_ld:
                try:
                    node = json.loads(item)
                    if not isinstance(node, (dict, list)):
                        raise ValueError("Structured data must be an object or array")
                    schema.append(node)
                except ValueError as exc:
                    schema_errors.append(str(exc))
            pages.append({"route": route_for(root, path), "file": rel, "sha256": project.hash_file(path), "title": doc.title,
                          "description": metas.get("description", ""), "robots": metas.get("robots", ""), "canonical": canonicals,
                          "headings": doc.headings, "links": links, "images": images,
                          "logo_candidates": [a for a in images if "logo" in " ".join(str(v) for v in a.values()).lower()],
                          "forms": len([1 for t, _ in doc.elements if t == "form"]),
                          "schema": schema, "schema_errors": schema_errors})
        elif path.suffix.lower() in MEDIA:
            sha = project.hash_file(path)
            assets.append({"file": rel, "bytes": path.stat().st_size, "sha256": sha})
            hashes[sha].append(rel)
        elif path.suffix.lower() == ".css":
            raw = path.read_text(encoding="utf-8")
            styles.append({"file": rel, "colors": sorted(set(re.findall(r"#[\da-fA-F]{3,8}\b|(?:rgba?|hsla?)\([^)]*\)", raw))),
                           "fonts": sorted(set(x.strip() for x in re.findall(r"font-family\s*:\s*([^;{}]+)", raw, re.I)))})
    return {"counts": {"pages": len(pages), "assets": len(assets), "stylesheets": len(styles)},
            "pages": pages, "assets": assets, "css_literal_candidates": styles, "duplicate_assets": [v for v in hashes.values() if len(v) > 1],
            "sitemap_urls": sitemap_urls(root / "sitemap.xml"), "note": "Offline inventory; computed styles, live status, rights and behaviors need separate evidence."}


def redirects(state):
    items = state["seo"].get("redirects", [])
    routes = {p["route"] for p in state["seo"]["pages"]}
    seen, result = set(), []
    if not isinstance(items, list):
        raise ValueError("seo.redirects must be an array")
    for item in items:
        old, target, status = item.get("from"), item.get("to"), item.get("status", 301)
        if not project.route_ok(old) or not project.route_ok(target) or old == target or old in seen or old in routes or target not in routes or status not in {301, 308}:
            raise ValueError(f"Invalid/duplicate redirect {old!r} -> {target!r}")
        seen.add(old)
        result.append((old, target, status))
    return result


def preservation_check(baseline, candidate, state):
    """Compare approved local versions and declared route/identity preservation."""
    issues = project.issue_list(state)
    if issues:
        return {"passed": False, "errors": issues}
    if state["project"]["kind"] != "existing":
        raise ValueError("Preservation comparison requires an existing-site project")
    if baseline == candidate:
        raise ValueError("Review the captured original and revised candidate separately")
    original = {page["route"]: page for page in inventory(baseline)["pages"]}
    revised = {page["route"]: page for page in inventory(candidate)["pages"]}
    if not original or not revised:
        raise ValueError("Both local versions must contain HTML")
    reviewed = {}
    for row in state["routes"]:
        old = row.get("original") or row["path"]
        if old in original and row["decision"] != "add":
            if old in reviewed:
                issues.append(f"Original route has multiple decisions: {old}")
            reviewed[old] = row
    forward = {old: (new, status) for old, new, status in redirects(state)}
    matches = {}
    for route in original:
        row = reviewed.get(route)
        if not row:
            issues.append(f"Original route lacks a recorded preservation decision: {route}")
        elif route in revised and row["path"] == route and row["decision"] != "remove":
            matches[route] = {"disposition": "retained", "target": route}
        elif route not in revised and route in forward and forward[route][0] in revised:
            target, status = forward[route]
            if row["decision"] != "remove" and row["path"] != target:
                issues.append(f"Redirect disagrees with the reviewed destination: {route}")
            else:
                matches[route] = {"disposition": "redirect-planned", "target": target, "status": status}
        else:
            issues.append(f"Original route is missing its retained page or approved permanent redirect: {route}")

    checks = []
    for item in state["preservation"]:
        assertion = item.get("check")
        if assertion is None or item["decision"] not in {"preserve", "refine", "reconstruct", "repair"}:
            continue
        kind = assertion["kind"]
        if kind == "asset":
            old_file = project.within(baseline, assertion["before"])
            new_file = project.within(candidate, assertion["after"])
            passed = old_file.is_file() and new_file.is_file() and project.hash_file(old_file) == project.hash_file(new_file)
            label = assertion["before"]
        else:
            label = assertion["route"]
            before = original.get(label)
            after = revised.get(matches.get(label, {}).get("target"))
            if not before or not after:
                passed = False
            else:
                docs = [parse(baseline / before["file"]), parse(candidate / after["file"])]
                value = assertion["value"]
                if not isinstance(value, str) or not value.strip():
                    raise ValueError("A preservation check needs an exact expected value")
                if kind == "anchor":
                    passed = all(any(attrs.get("id") == value for _, attrs in doc.elements) for doc in docs)
                elif kind == "link":
                    passed = all(any(tag == "a" and attrs.get("href") == value for tag, attrs in doc.elements) for doc in docs)
                elif kind == "identity-text":
                    normalized = " ".join(value.split()).casefold()
                    passed = all(normalized in " ".join(" ".join(doc.text).split()).casefold() for doc in docs)
                else:
                    raise ValueError(f"Unknown preservation check: {kind}")
        checks.append({"kind": kind, "selected": label, "passed": passed})
        if not passed:
            issues.append(f"Preservation check failed: {kind} {label}")
    return {"passed": not issues, "errors": issues, "routes": matches, "feature_checks": checks,
            "limitations": "Local structural evidence. Independently test retained interactions and actual redirects before release."}


def seo_files(state, production=False):
    """Generate repetitive SEO files locally, never deploy or change DNS."""
    errors = project.issue_list(state)
    if errors:
        raise ValueError("; ".join(errors))
    if not production:
        return {"robots.txt": "User-agent: *\nDisallow: /\n"}
    origin = state["project"].get("production_origin", "")
    pages = state["seo"]["pages"]
    if not origin or not pages or any(p.get("canonical") != origin.rstrip("/") + p["route"] for p in pages):
        raise ValueError("Production SEO staging requires approved origin and complete canonical plan")
    urls = "\n".join("  <url><loc>" + html.escape(p["canonical"]) + "</loc></url>" for p in sorted(pages, key=lambda x: x["route"]))
    result = {"robots.txt": f"User-agent: *\nAllow: /\nSitemap: {origin.rstrip('/')}/sitemap.xml\n",
              "sitemap.xml": '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "\n</urlset>\n"}
    mapping = redirects(state)
    if mapping:
        result["_redirects"] = "".join(f"{a} {b} {s}\n" for a, b, s in mapping)
    return result


def seo_check(root, state, production=False):
    root = Path(root).resolve()
    data = inventory(root)
    errors = project.issue_list(state)
    if errors:
        return {"passed": False, "errors": errors}
    actual = {p["route"]: p for p in data["pages"]}
    expected = {p["route"]: p for p in state["seo"]["pages"]}
    if not expected:
        errors.append("Missing page-level SEO plan")
    for route, brief in expected.items():
        page = actual.get(route)
        if not page:
            errors.append(f"{route}: planned page missing")
            continue
        for key in ("title", "description"):
            if page[key].strip() != brief[key].strip():
                errors.append(f"{route}: {key} differs from approved brief")
        if sum(h["level"] == 1 for h in page["headings"]) != 1:
            errors.append(f"{route}: expected one H1")
        if brief.get("canonical") and (production or page["canonical"]) and page["canonical"] != [brief["canonical"]]:
            errors.append(f"{route}: canonical differs from brief")
        if production and not brief.get("canonical"):
            errors.append(f"{route}: production canonical missing")
        noindex = "noindex" in page["robots"].lower()
        if noindex == production:
            errors.append(f"{route}: incorrect preview/production indexing directive")
        if page["schema_errors"]:
            errors.append(f"{route}: invalid JSON-LD")
        path_links = {urlsplit(urljoin(route, a)).path for a in page["links"] if not urlsplit(a).scheme and not urlsplit(a).netloc}
        for target in brief.get("internal_links", []):
            if target not in path_links:
                errors.append(f"{route}: planned internal link missing: {target}")
    for route in sorted(actual.keys() - expected.keys() - {"/404.html", "/404/"}):
        errors.append(f"{route}: unplanned HTML route")
    try:
        redirects(state)
    except (ValueError, TypeError) as exc:
        errors.append(str(exc))
    robots = (root / "robots.txt").read_text(encoding="utf-8") if (root / "robots.txt").is_file() else ""
    blanket = bool(re.search(r"(?im)^\s*Disallow:\s*/\s*$", robots))
    if production:
        if not robots or blanket:
            errors.append("Production robots missing or blocks all")
        if set(data["sitemap_urls"]) != {p.get("canonical") for p in expected.values()}:
            errors.append("Sitemap differs from canonical plan")
    elif not blanket or data["sitemap_urls"]:
        errors.append("Private preview needs robots Disallow: / and no published sitemap (not access control)")
    # Parse only, not a full schema.org validator. Attribute LocalBusiness fields
    # only to verified business facts, never to industry assumptions.
    verified = {f["field"]: f["value"] for f in state["facts"] if f["status"] == "verified"}
    for page in data["pages"]:
        queue = list(page["schema"])
        while queue:
            node = queue.pop()
            if isinstance(node, list):
                queue.extend(node)
            elif isinstance(node, dict):
                if isinstance(node.get("@graph"), list):
                    queue.extend(node["@graph"])
                values = node.get("@type", [])
                types = values if isinstance(values, list) else [values]
                if any(t in {"LocalBusiness", "GeneralContractor", "HomeAndConstructionBusiness", "Organization"} for t in types):
                    for prop, fact in [("name", "business_name"), ("telephone", "phone")]:
                        expected_value = verified.get(fact)
                        if node.get(prop) and (not expected_value or str(node[prop]).strip() != str(expected_value).strip()):
                            errors.append(f"{page['route']}: schema {prop} lacks matching verified business fact")
                    if node.get("aggregateRating") or node.get("review"):
                        errors.append(f"{page['route']}: review/rating schema needs explicit policy and evidence review")
    return {"passed": not errors, "pages": len(actual), "errors": errors, "limitations": "Offline consistency only; verify schema eligibility, factual copy, redirects, actual privacy and rendered behavior separately."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("inventory")
    scan.add_argument("root", type=Path)
    preserve = sub.add_parser("preservation-check")
    preserve.add_argument("--workspace", required=True, type=Path)
    preserve.add_argument("--baseline", required=True, help="Workspace-relative authorized original capture")
    preserve.add_argument("--candidate", required=True, help="Workspace-relative redesigned output")
    for name in ("seo-check", "seo-files"):
        command = sub.add_parser(name)
        command.add_argument("--workspace", required=True, type=Path)
        command.add_argument("--production", action="store_true", help="Local staging only; no publishing")
        if name == "seo-check":
            command.add_argument("--root", required=True, help="Workspace-relative built site")
        else:
            command.add_argument("--write-dir", help="Optional separate workspace-relative SEO artifact directory")
    args = parser.parse_args()
    try:
        if args.command == "inventory":
            result = inventory(args.root)
        else:
            workspace = project.private_workspace(args.workspace)
            state = project.read(workspace)
            if args.command == "preservation-check":
                result = preservation_check(project.within(workspace, args.baseline), project.within(workspace, args.candidate), state)
            elif args.command == "seo-check":
                result = seo_check(project.within(workspace, args.root), state, args.production)
            else:
                result = seo_files(state, args.production)
                if args.write_dir:
                    target = project.within(workspace, args.write_dir)
                    target.mkdir(parents=True, exist_ok=True)
                    for name, body in result.items():
                        destination = project.within(workspace, f"{args.write_dir}/{name}")
                        if destination.exists() and destination.read_text(encoding="utf-8") != body:
                            raise ValueError(f"Refusing to overwrite differing SEO artifact: {destination.name}")
                        destination.write_text(body, encoding="utf-8")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return int(isinstance(result, dict) and result.get("passed") is False)
    except (ValueError, TypeError, KeyError, OSError, ET.ParseError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
