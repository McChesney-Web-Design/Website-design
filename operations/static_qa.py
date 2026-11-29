#!/usr/bin/env python3
"""Basic offline HTML and asset checks; complement with browser QA."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import sys


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.title = self.description = self.lang = self.viewport = False
        self.errors = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = bool(attrs.get("lang"))
        if tag == "title":
            self.title = True
        if tag == "meta":
            if attrs.get("name") == "description" and attrs.get("content"):
                self.description = True
            if attrs.get("name") == "viewport":
                self.viewport = True
        if tag == "img" and "alt" not in attrs:
            self.errors.append("image missing alt attribute")
        for k in ("href", "src"):
            if tag in ("a", "link", "script", "img", "source") and attrs.get(k):
                self.links.append(attrs[k])


def check(root):
    root = Path(root).resolve()
    errors = []
    if not (root / "index.html").is_file():
        errors.append("missing index.html")
    for file in root.rglob("*.html"):
        p = Page()
        p.feed(file.read_text(encoding="utf-8"))
        for field in ("title", "description", "lang", "viewport"):
            if not getattr(p, field):
                p.errors.append(f"missing {field}")
        for link in p.links:
            url = urlsplit(link)
            if url.scheme or url.netloc or not url.path:
                continue
            path = unquote(url.path)
            candidate = ((root / path.lstrip("/")) if path.startswith("/") else (file.parent / path)).resolve()
            if not candidate.is_relative_to(root):
                p.errors.append(f"link leaves build: {link}")
            elif not (candidate.is_file() or (candidate / "index.html").is_file() or candidate.with_suffix(".html").is_file()):
                p.errors.append(f"missing local link or asset: {link}")
        errors.extend(f"{file.relative_to(root)}: {error}" for error in p.errors)
    return errors


if __name__ == "__main__":
    errors = check(sys.argv[1])
    print("\n".join(errors) if errors else "Offline HTML/assets checks passed")
    sys.exit(bool(errors))
