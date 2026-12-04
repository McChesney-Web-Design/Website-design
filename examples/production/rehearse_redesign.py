#!/usr/bin/env python3
"""Rehearse a local existing-site redesign, indexing staging, and route preservation."""

import argparse
import datetime as dt
import json
import subprocess
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from operations import ops
from scripts import project_workflow as project, site_inventory, stage_production_seo

NAME = "Cedarbank Garden Studio"
ORIGIN = "https://cedarbank-fixture.example"
BRAND = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 80"><rect width="80" height="80" rx="12" fill="#246251"/><path d="M18 62L39 24l23 38" fill="none" stroke="#fff" stroke-width="6"/></svg>'
HOME = '<p>Garden planning and practical site advice.</p><a href="/services/#estimate">See estimate information</a>'
SERVICES = ('<p>Consider access, intended use, and maintenance when planning an outdoor space.</p>'
            '<details id="estimate"><summary>Estimate information</summary><p>Choose the type of work to discuss before planning your next step.</p></details>')


def create_pages(folder, pages, revised):
    (folder / "assets").mkdir(parents=True)
    (folder / "assets/logo.svg").write_text(BRAND, encoding="utf-8")
    theme = ("body{margin:0;color:#133829;background:#f6f0db;font:18px/1.6 system-ui}"
             "header,main{max-width:50rem;padding:1rem;margin:auto}header{border-bottom:2px solid #246251}"
             "details{padding:1rem;border:1px solid #246251}a:focus-visible,summary:focus-visible{outline:3px solid #bc553a}"
             if revised else "body{max-width:70ch;margin:1rem auto;padding:0 1rem;color:#222;font:16px/1.5 serif}")
    for route, (title, description, content) in pages.items():
        path = folder / route.strip("/") / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{description}">
<meta name="robots" content="noindex,nofollow"><style>{theme}</style></head>
<body><header><a href="/">Home</a> <img width="40" height="40" src="/assets/logo.svg" alt=""> <span>{NAME}</span></header>
<main><h1>{title}</h1>{content}</main></body></html>""", encoding="utf-8")
    (folder / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")


class FixtureHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, mapping=None, **kwargs):
        self.mapping = mapping or {}
        super().__init__(*args, **kwargs)

    def log_message(self, *_args):
        pass

    def do_GET(self):
        route = urlsplit(self.path).path
        if route in self.mapping:
            target, status = self.mapping[route]
            self.send_response(status)
            self.send_header("Location", target)
            self.end_headers()
            return
        super().do_GET()


def browser_check(base, staged, out):
    rules = [line.split() for line in (staged / "_redirects").read_text().splitlines()]
    mapping = {old: (new, int(code)) for old, new, code in rules}
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(FixtureHandler, directory=base)) as old:
        with ThreadingHTTPServer(("127.0.0.1", 0), partial(FixtureHandler, directory=staged, mapping=mapping)) as new:
            threads = [Thread(target=server.serve_forever, daemon=True) for server in (old, new)]
            for thread in threads:
                thread.start()
            try:
                result = subprocess.run(["node", str(ROOT / "examples/production/verify-redesign.mjs"),
                                         f"http://127.0.0.1:{old.server_port}/", f"http://127.0.0.1:{new.server_port}/", str(out)],
                                        check=True, text=True, stdout=subprocess.PIPE, timeout=45)
                return json.loads(result.stdout)
            finally:
                for server in (old, new):
                    server.shutdown()
                for thread in threads:
                    thread.join()


def rehearse(workspace, browser=False):
    workspace.mkdir(parents=True, exist_ok=False)
    common = {
        "/": ("Garden planning", "Plan a useful outdoor space.", HOME),
        "/services/": ("Garden services", "Understand garden work and estimate preparation.", SERVICES),
    }
    original = {**common, "/legacy-tips/": ("Older garden tips", "Review the original garden tips.", "<p>Plan for shade.</p>")}
    revised = {**common, "/guide/": ("Garden planning guide", "Find current guidance on space and planting.", "<p>Plan for shade and seasonal maintenance.</p>")}
    create_pages(workspace / "original", original, revised=False)
    create_pages(workspace / "candidate", revised, revised=True)
    state = project.new_state(NAME, "cedarbank-fixture", "existing", ORIGIN, "landscaping", "fictional", "redesign", None, "professional")
    state["project"]["production_origin"] = ORIGIN
    state["scope"]["routes"] = list(revised)
    state["routes"] = [{"path": "/", "decision": "refine"}, {"path": "/services/", "decision": "preserve"},
                       {"path": "/guide/", "decision": "refine", "original": "/legacy-tips/"}]
    state["seo"] = {"pages": [
        {"route": route, "title": title, "description": desc, "canonical": ORIGIN + route}
        for route, (title, desc, _) in revised.items()
    ], "redirects": [{"from": "/legacy-tips/", "to": "/guide/", "status": 301}]}
    checks = [
        {"kind": "asset", "before": "assets/logo.svg", "after": "assets/logo.svg"},
        {"kind": "identity-text", "route": "/", "value": NAME},
        {"kind": "anchor", "route": "/services/", "value": "estimate"},
        {"kind": "link", "route": "/", "value": "/services/#estimate"},
    ]
    state["preservation"] = [{"decision": "preserve", "reason": "Preserve recognized identity and service path",
                              "evidence": "Local authorized fictional capture", "check": check} for check in checks]
    project.save(workspace, state)
    plan = project.make_plan(state, workspace)
    assert {"audit", "baseline", "build"} <= {step["stage"] for step in plan["steps"]}
    measured = site_inventory.preservation_check(workspace / "original", workspace / "candidate", state)
    if not measured["passed"]:
        raise ValueError(measured["errors"])
    seo_plan = stage_production_seo.make_plan(workspace, state, "candidate", "indexed-fixture", fixture=True)
    approved = {"approved": True, "approved_by": "Fictional QA fixture", "plan_sha256": ops.digest(seo_plan),
                "expires_at": (ops.now() + dt.timedelta(hours=1)).isoformat()}
    result = stage_production_seo.stage(workspace, state, "candidate", "indexed-fixture", approved, fixture=True)
    assert site_inventory.seo_check(workspace / "candidate", state)["passed"]
    report = {"mode": "fictional-rehearsal", "preservation": measured, "indexing_staging": result, "published": False,
              "browser": browser_check(workspace / "original", workspace / "indexed-fixture", workspace / "evidence") if browser else None}
    out = workspace / "redesign-report.json"
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path, help="Fresh directory outside the toolkit")
    parser.add_argument("--browser", action="store_true")
    args = parser.parse_args()
    try:
        report = rehearse(project.private_workspace(args.workspace), args.browser)
        print(json.dumps(report, indent=2))
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Redesign rehearsal failed: {error}\n")


if __name__ == "__main__":
    main()
