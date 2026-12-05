#!/usr/bin/env python3
"""Run the complete local three-package rehearsal with private, fictional evidence."""

import argparse
import hashlib
import json
import subprocess
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from examples.production import rehearse, rehearse_handoff, rehearse_sales
from operations.customer_share import page_identity
from scripts import check_private_demo, project_workflow as project


class FixtureHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def node(script, args=(), data=None):
    args = [str(value) for value in args]
    return subprocess.run(["node", str(ROOT / script), *args], cwd=ROOT, input=data,
                          text=True, check=True, stdout=subprocess.PIPE, timeout=100).stdout


def check(root, library, *, include_sales=False):
    builds = rehearse.rehearse(root, library)
    results = {"mode": "fictional-loopback", "builds": builds, "packages": {}, "provider_changes": False}
    for package in builds:
        workspace = root / package
        site = workspace / "dist"
        offline = check_private_demo.check(site, served=True)
        if offline["status"] != "pass":
            raise ValueError(f"Static check failed for {package}: {offline['issues']}")
        home = (site / "index.html").read_bytes()
        handler = partial(FixtureHandler, directory=site)
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                url = f"http://127.0.0.1:{server.server_port}/"
                qa = json.loads(node("scripts/browser_qa.mjs", [
                    "--url", url, "--routes", workspace / ".agency/routes.json", "--output", workspace / "browser",
                    "--widths", "320,375,390,430,768,1024,1440", "--demo-inquiry", "/",
                ]))
                temporal = node("examples/production/verify-browser.mjs", [url, workspace / "captures"])
                plan = {"url": url, "expected": page_identity(home), "homepage_sha256": hashlib.sha256(home).hexdigest()}
                anonymous = json.loads(node("operations/verify_customer_share.mjs", [
                    workspace / "share-fixture", "--fixture",
                ], json.dumps(plan)))
                anonymous["homepage_sha256"] = plan["homepage_sha256"]
            finally:
                server.shutdown()
                worker.join()
        if not qa.get("passed") or anonymous["mode"] != "fictional-loopback" or not anonymous.get("verified"):
            raise ValueError(f"Browser verification failed for {package}")
        results["packages"][package] = {"structural": offline, "browser": qa, "temporal": temporal.strip(),
                                        "anonymous_fixture": anonymous}
        if include_sales:
            results["packages"][package]["sales_rehearsal"] = rehearse_sales.run(workspace, library, builds[package], qa, anonymous)
    results["maintenance"] = rehearse_handoff.run(root / "starter", root / "fictional-attachments")
    save(root / "rehearsal-report.json", results)
    return results


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path, help="Fresh directory outside the toolkit")
    cli.add_argument("--library", type=Path, required=True, help="Authorized local resource library checkout")
    cli.add_argument("--sales", action="store_true", help="Include fictional sales rendering and preview dry-run (requires Pillow and fonts)")
    args = cli.parse_args()
    try:
        root = project.private_workspace(args.output)
        library = args.library.expanduser().resolve()
        if args.sales and root.is_relative_to(library):
            raise ValueError("Keep rendered sales fixtures outside both repositories")
        root.mkdir(mode=0o700, parents=True, exist_ok=False)
        results = check(root, library, include_sales=args.sales)
        checks = sum(package["browser"]["page_viewport_checks"] for package in results["packages"].values())
        print(json.dumps({"mode": results["mode"], "page_viewport_checks": checks,
                          "packages": list(results["packages"]), "report": str(root / "rehearsal-report.json")}, indent=2))
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as error:
        cli.exit(1, f"Rehearsal failed: {error}\n")


if __name__ == "__main__":
    main()
