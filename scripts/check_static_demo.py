#!/usr/bin/env python3
"""Read-only, dependency-free QA gate for a built private static marketing demo.

Unlike a single-entry crawler, this checks *every* HTML file, resolves directory
routes and cross-page fragments, and verifies preview/form safeguards. It does
not fetch the internet, prove authentication, test runtime JS, certify WCAG, or
replace visual/browser, performance, and production QA.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.references = []
        self.images = []
        self.labels = []
        self.controls = []
        self.aria_controls = []
        self.forms = []
        self.named_fields = []
        self.meta = {}
        self.title = ""
        self.in_title = False
        self.h1 = 0
        self.lang = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        if tag == "html":
            self.lang = attrs.get("lang", "")
        if tag == "title":
            self.in_title = True
        if tag == "h1":
            self.h1 += 1
        if tag == "meta" and attrs.get("name"):
            self.meta[attrs["name"].lower()] = attrs.get("content") or ""
        if tag == "label" and attrs.get("for"):
            self.labels.append(attrs["for"])
        if attrs.get("aria-controls"):
            self.aria_controls.extend(attrs["aria-controls"].split())
        if tag == "img":
            self.images.append(attrs)
        if tag == "form":
            self.forms.append(attrs)
        if tag in ("input", "select", "textarea", "button"):
            if attrs.get("name") and "disabled" not in attrs:
                self.named_fields.append((tag, attrs["name"]))
            if tag != "button" and attrs.get("type", "").lower() != "hidden":
                self.controls.append(attrs)
        for name in ("href", "src", "poster"):
            if attrs.get(name):
                self.references.append((name, attrs[name]))
        if attrs.get("srcset") and "data:" not in attrs["srcset"]:
            for candidate in attrs["srcset"].split(","):
                if candidate.strip():
                    self.references.append(("srcset", candidate.strip().split()[0]))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data


def route_for(root, file):
    rel = file.relative_to(root).as_posix()
    if rel == "index.html":
        return "/"
    if rel.endswith("/index.html"):
        return "/" + rel[:-len("index.html")]
    return "/" + rel


def local_target(root, route, value):
    parts = urlsplit(value)
    if parts.scheme or parts.netloc or value.startswith("//"):
        return None, ""
    resolved = urlsplit(urljoin(route, value))
    target = (root / unquote(resolved.path).lstrip("/")).resolve()
    if not target.is_relative_to(root):
        raise ValueError("reference escapes build root")
    if target.is_dir():
        target = target / "index.html"
    elif not target.exists() and not target.suffix:
        pretty = target / "index.html"
        if pretty.exists():
            target = pretty
        elif target.with_suffix(".html").exists():
            target = target.with_suffix(".html")
    return target, unquote(resolved.fragment)


def check(root):
    root = Path(root).resolve()
    files = sorted(root.rglob("*.html")) if root.is_dir() else []
    pages = {}
    errors = []
    warnings = []
    stats = Counter()
    if not files or not (root / "index.html").is_file():
        errors.append("missing build output or root index.html")
    for file in files:
        p = Page()
        try:
            p.feed(file.read_text(encoding="utf-8"))
        except (UnicodeError, OSError) as exc:
            errors.append(f"{file.name}: cannot parse ({exc})")
            continue
        pages[file] = p
    titles, descriptions = {}, {}
    robots = root / "robots.txt"
    if not robots.is_file() or not re.search(r"(?im)^\s*Disallow:\s*/\s*$", robots.read_text(encoding="utf-8") if robots.is_file() else ""):
        errors.append("private demo requires robots.txt Disallow: / (not access control)")
    for file, p in pages.items():
        route = route_for(root, file)
        prefix = route + ": "
        stats["pages"] += 1
        if not p.lang:
            errors.append(prefix + "missing html lang")
        if p.h1 != 1:
            errors.append(prefix + f"expected exactly one H1; found {p.h1}")
        if not p.title.strip():
            errors.append(prefix + "missing title")
        elif p.title.strip() in titles:
            errors.append(prefix + "duplicate title with " + titles[p.title.strip()])
        else:
            titles[p.title.strip()] = route
        description = p.meta.get("description", "").strip()
        if not description:
            errors.append(prefix + "missing description")
        elif description in descriptions:
            errors.append(prefix + "duplicate description with " + descriptions[description])
        else:
            descriptions[description] = route
        if not p.meta.get("viewport"):
            errors.append(prefix + "missing viewport")
        if "noindex" not in p.meta.get("robots", "").lower():
            errors.append(prefix + "private demo missing noindex")
        for ident, count in Counter(p.ids).items():
            if count > 1:
                errors.append(prefix + f"duplicate id #{ident}")
        for ident in p.labels + p.aria_controls:
            if ident not in p.ids:
                errors.append(prefix + f"missing label/control target #{ident}")
        for image in p.images:
            stats["images"] += 1
            if "alt" not in image or not image.get("width") or not image.get("height"):
                errors.append(prefix + f"image missing alt or explicit dimensions: {image.get('src','')}")
        for field in p.controls:
            ident = field.get("id")
            if not (ident and ident in p.labels) and not field.get("aria-label") and not field.get("aria-labelledby"):
                warnings.append(prefix + f"verify accessible label for form field {ident or '?'}")
        for form in p.forms:
            stats["forms"] += 1
            action = form.get("action") or ""
            if action and not action.startswith("#"):
                errors.append(prefix + "static demo form action must not target a delivery endpoint")
        if p.forms and p.named_fields:
            errors.append(prefix + "static demo form has serializable named controls; make it fail-closed without JS")
        for attr, ref in p.references:
            try:
                target, fragment = local_target(root, route, ref)
            except ValueError as exc:
                errors.append(prefix + f"{ref!r}: {exc}")
                continue
            if target is None:
                stats["external_refs_not_fetched"] += 1
                continue
            stats["local_refs"] += 1
            if not target.is_file():
                errors.append(prefix + f"missing local {attr} target {ref!r}")
                continue
            if fragment and target in pages:
                stats["anchors"] += 1
                if fragment not in pages[target].ids:
                    errors.append(prefix + f"missing cross-page fragment {ref!r}")
    return {"passed": not errors, **dict(stats), "errors": errors, "warnings": warnings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build_dir")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = check(args.build_dir)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"{'PASS' if result['passed'] else 'FAIL'}: {result.get('pages',0)} pages; "
              f"{result.get('local_refs',0)} local references; {result.get('anchors',0)} anchors; "
              f"{len(result['errors'])} errors; {len(result['warnings'])} warnings.")
        for error in result["errors"]:
            print("ERROR:", error)
        for warning in result["warnings"]:
            print("WARN:", warning)
        print("Static gate only—browser interaction, viewport, privacy/access and performance remain separate.")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
