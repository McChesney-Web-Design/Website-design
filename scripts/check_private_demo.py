#!/usr/bin/env python3
"""Offline structural QA for static, unofficial presales concepts.

This is a conservative guardrail, not a security audit or browser test. It never
contacts a live site; external anchors are listed but not followed.
"""
from __future__ import annotations

import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit


class Document(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.elements = []
        self.text = []

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.text.append(data)


def parse(path):
    doc = Document()
    doc.feed(path.read_text(encoding="utf-8"))
    return doc


def check(root):
    root = Path(root).resolve()
    pages = sorted(root.rglob("*.html"))
    issues = []
    titles = {}
    external = set()
    docs = {}
    counts = {"pages": len(pages), "local_references": 0, "images": 0, "telephone_links": 0}

    def fail(path, message):
        issues.append({"path": path.relative_to(root).as_posix(), "issue": message})

    def local_reference(path, value, resource=False):
        try:
            parsed = urlsplit(value)
        except ValueError:
            fail(path, f"Malformed reference: {value}")
            return
        if parsed.scheme or parsed.netloc:
            if resource:
                fail(path, f"External resource in a private offline demo: {value}")
            elif parsed.scheme in {"http", "https"}:
                external.add(value)
            elif parsed.scheme == "tel":
                counts["telephone_links"] += 1
                if not re.fullmatch(r"\+?[0-9][0-9(). -]{6,20}", parsed.path):
                    fail(path, f"Malformed telephone link: {value}")
            elif parsed.scheme not in {"mailto"}:
                fail(path, f"Unexpected link scheme: {value}")
            return
        if not value:
            fail(path, "Empty local reference")
            return
        if parsed.path.startswith('/'):
            fail(path, f"Nonportable root-relative reference: {value}")
            return
        destination = (path.parent / unquote(parsed.path)).resolve() if parsed.path else path
        if not destination.is_relative_to(root):
            fail(path, f"Reference escapes demo root: {value}")
            return
        if destination.is_dir():
            destination /= 'index.html'
        counts["local_references"] += 1
        if not destination.is_file():
            fail(path, f"Missing local reference: {value}")
        elif parsed.fragment and destination.suffix == '.html':
            dest_doc = docs.get(destination) or parse(destination)
            if not any(a.get('id') == unquote(parsed.fragment) for _, a in dest_doc.elements):
                fail(path, f"Missing target fragment: {value}")

    if not pages or not (root / 'index.html').is_file():
        return {"status": "fail", "counts": counts, "issues": [{"path": ".", "issue": "Missing index.html or HTML files"}], "external_links_not_checked": []}
    for path in pages:
        docs[path] = parse(path)
    for path, doc in docs.items():
        items = doc.elements
        raw = path.read_text(encoding='utf-8')
        metas = {a.get('name', '').lower(): a.get('content', '') for t, a in items if t == 'meta'}
        page_title = re.search(r'<title[^>]*>(.*?)</title>', raw, re.I | re.S)
        title = page_title.group(1).strip() if page_title else ''
        if not title:
            fail(path, 'Missing page title')
        elif title in titles:
            fail(path, f'Duplicate title (also {titles[title]})')
        else:
            titles[title] = path.relative_to(root).as_posix()
        if not metas.get('description', '').strip():
            fail(path, 'Missing description')
        if 'noindex' not in metas.get('robots', '').lower():
            fail(path, 'Missing preview noindex')
        if 'viewport' not in metas:
            fail(path, 'Missing viewport metadata')
        if sum(t == 'h1' for t, _ in items) != 1:
            fail(path, 'Expected exactly one H1')
        if not re.search(r'\b(?:unofficial|private redesign concept|demo only)\b', ' '.join(doc.text), re.I):
            fail(path, 'Missing visible unofficial/demo disclosure')
        ids = [a['id'] for t, a in items if a.get('id')]
        if len(ids) != len(set(ids)):
            fail(path, 'Duplicate ID')
        labels = {a.get('for') for t, a in items if t == 'label'}
        for tag, attrs in items:
            if tag in {'form', 'iframe'}:
                fail(path, f'Unexpected {tag}; prefer a non-transmitting local demo interaction')
            if tag in {'input', 'textarea', 'select'}:
                if tag != 'select' and attrs.get('type') not in {'checkbox', 'radio', 'button', 'range'}:
                    fail(path, 'Free-text or personal-data entry in an unofficial demo')
                if not (attrs.get('id') in labels or attrs.get('aria-label') or attrs.get('aria-labelledby')):
                    fail(path, f'Unlabeled {tag}')
            if tag == 'img':
                counts['images'] += 1
                if 'alt' not in attrs:
                    fail(path, 'Image missing alt attribute')
            if tag in {'a', 'link'} and 'href' in attrs:
                local_reference(path, attrs['href'], resource=(tag == 'link'))
            if tag in {'img', 'script', 'source', 'video', 'audio'} and 'src' in attrs:
                local_reference(path, attrs['src'], resource=True)
    for css in root.rglob('*.css'):
        for target in re.findall(r'url\(\s*[\'"]?([^\)\'"]+)[\'"]?\s*\)', css.read_text(encoding='utf-8')):
            local_reference(css, target.strip(), resource=True)
    # Explicitly non-exhaustive smoke check for common browser transmission/storage APIs.
    for js in root.rglob('*.js'):
        if re.search(r'\b(?:fetch\s*\(|XMLHttpRequest\b|sendBeacon\s*\(|WebSocket\s*\(|localStorage\b|sessionStorage\b)', js.read_text(encoding='utf-8')):
            fail(js, 'Network/storage API needs review; do not collect or transmit preview information')
    return {"status": "fail" if issues else "pass", "counts": counts, "issues": issues, "external_links_not_checked": sorted(external)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site_root', type=Path)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    result = check(args.site_root)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"{result['status'].upper()}: {result['counts']}")
        for issue in result['issues']:
            print(f"{issue['path']}: {issue['issue']}")
        print(f"External links recorded without visiting: {len(result['external_links_not_checked'])}")
    return 0 if result['status'] == 'pass' else 1


if __name__ == '__main__':
    raise SystemExit(main())
