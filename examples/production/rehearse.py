#!/usr/bin/env python3
"""Build the three commercial packages with distinct, fictional scopes and no network writes."""

import argparse
import json
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts import build_client_site as assembly, commercial_packages as packages, project_workflow as project
from scripts import resource_library, site_inventory


def fixture_image(path, phase):
    """Original abstract scene for layout tests. It represents no real project."""
    def chunk(kind, data):
        return struct.pack("!I", len(data)) + kind + data + struct.pack("!I", zlib.crc32(kind + data))
    width, height = 800, 500
    pixels = bytearray()
    for y in range(height):
        pixels.append(0)
        for x in range(width):
            if y < 175 + x // 5:
                rgb = (226 - y // 9, 221 - y // 6, 190 - y // 10)
            elif phase == "after" and abs(x - 380 + y // 4) < (y - 185) // 2:
                rgb = (174 + (x % 5) * 3, 145 + (y // 4) % 9, 101)
            else:
                rgb = (45 + (x + y) % 37, 61 + x // 26, 50 + y // 17)
            pixels.extend(rgb)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b""))


def prepare(workspace, package):
    workspace.mkdir()
    spec = packages.specification(package)
    public_name = {"starter": "Alder Yard Studio", "professional": "Copper Slope Works",
                   "signature": "Juniper Courtyard Studio"}[package]
    id_ = "fixture-" + package
    state = project.new_state(public_name, id_, "new", "", "landscaping", "fictional", "new", None, package)
    state["sources"] = [{"id": "fixture", "reference": "Agency-created fictional configuration and illustrations",
                         "reviewed_on": "2026-12-03"}]
    config = {"schema_version": 1, "design": "field" if package == "professional" else "garden",
              "mark": "".join(word[0] for word in public_name.split()[:2]), "identity_fact": "name",
              "tagline_fact": "tagline", "inquiry_route": "/", "pages": []}
    facts = []

    def fact(id_, text, field=None):
        facts.append({"id": id_, "status": "verified", "field": field or id_, "value": text, "source_ids": ["fixture"]})
        return id_

    fact("name", public_name, "identity")
    fact("tagline", "Fictional design practice")
    fact("summary", "Explore a fictional landscape studio and try its project inquiry example.")
    fact("sitework", "Site preparation")
    fact("sitework-detail", "Explore how access and grade can shape the placement of a garden path.")
    fact("planting", "Planting design")
    fact("planting-detail", "Consider seasonal color, practical upkeep, and shade before selecting a planting plan.")
    fact("coverage", "Cedar Plain is the fictional service area for this rehearsal.", "service_area")
    fact("area-detail", "This fictional area has slope and drainage conditions that affect path design.", "service_area.local_value")
    fact("courtyard-project", "Illustrated courtyard renewal with a path and planting beds.", "project")
    fact("caption", "Agency illustration for a fictional site. No real project is shown.")
    fact("timeline-soon", "In the next month")
    fact("timeline-later", "This season")
    fact("review-quote", "The fictional plan made it easier to compare garden options.", "testimonial")
    fact("review-byline", "Fictional review example", "testimonial.attribution")
    fact("review-permission", "Agency-authored quotation for this fictional fixture", "testimonial.rights")
    services = {"type": "services", "items": [
        {"title_fact": "sitework", "description_fact": "sitework-detail"},
        {"title_fact": "planting", "description_fact": "planting-detail"},
    ]}
    for phase in ("before", "after"):
        name = f"illustration-{phase}.png"
        path = workspace / name
        fixture_image(path, phase)
        state["assets"].append({"id": phase, "path": name, "kind": "illustration", "rights": "original",
                                "reference": "Fixture generator", "rights_evidence": "Original agency illustration",
                                "phase": phase, "project_id": "courtyard-fixture", "pair_verified": True,
                                "sha256": project.hash_file(path)})

    def image(id_):
        return {"asset": id_, "alt": f"Fictional landscape diagram, {id_} phase",
                "size": [800, 500], "caption_fact": "caption"}

    def page(route, label, heading, summary, sections, **other):
        headline = fact("headline-" + (route.strip("/") or "home").replace("/", "-"), heading)
        config["pages"].append({"path": route, "label": label, "headline_fact": headline, "summary_fact": summary,
                                "image": image("after"), "sections": sections, **other})
        state["routes"].append({"path": route, "decision": "add"})
        state["seo"]["pages"].append({"route": route, "title": f"{label} | {public_name}",
                                      "description": f"Explore the fictional {label.lower()} concept from {public_name}."})

    inquiry = {"type": "inquiry", "options": ["sitework", "planting"]}
    if package != "starter":
        inquiry.update(style="guided", timeframe_options=["timeline-soon", "timeline-later"])
    testimonials = {"type": "testimonials", "heading": "Example feedback",
                    "items": [{"quote_fact": "review-quote", "attribution_fact": "review-byline",
                               "permission_fact": "review-permission"}]}
    page("/", "Home", "Make room for the outdoors.", "summary", [services, testimonials, inquiry])
    if package != "starter":
        page("/services/", "Services", "Find the right work for the site.", "sitework-detail", [services])
        page("/projects/", "Projects", "A courtyard in two stages.", "courtyard-project",
             [{"type": "gallery", "heading": "Project illustrations", "items": [image("after")]},
              {"type": "comparison", "heading": "Compare the two stages", "before": image("before"), "after": image("after"),
               "interactive": True}])
    if package == "signature":
        page("/projects/courtyard/", "Courtyard case study", "How the courtyard took shape.", "courtyard-project",
             [{"type": "copy", "heading": "Design choices", "facts": ["courtyard-project", "planting-detail"]}],
             kind="case-study", project_fact="courtyard-project")
        page("/cedar-plain/", "Cedar Plain", "Design for a sloped site.", "area-detail",
             [{"type": "copy", "heading": "Local considerations", "facts": ["coverage", "area-detail"]}],
             kind="service-area", coverage_fact="coverage", local_value_fact="area-detail")
    state["scope"]["routes"] = [row["path"] for row in config["pages"]]
    state["facts"] = facts
    state["scope"]["preview_opt_out"] = True
    project.save(workspace, state)
    config_path = workspace / ".agency" / "site.json"
    config_path.write_text(json.dumps(config, indent=2) + "\n")
    return config, config_path, spec


def rehearse(root, library):
    catalog, warning = resource_library.catalogs(library)
    if warning:
        raise ValueError("An authorized resource library checkout is required for the browser-ready rehearsal")
    output = {}
    for name in packages.PACKAGE_IDS:
        workspace = root / name
        config, config_path, spec = prepare(workspace, name)
        resource_library.vendor(catalog, "headline-drop-bounce", "1.0.0", workspace, "vendor/agency", "static-html")
        if name != "starter":
            resource_library.vendor(catalog, "media-motion", "1.0.0", workspace, "vendor/agency", "static-html")
            resource_library.vendor(catalog, "business-interactions", "1.0.0", workspace, "vendor/agency", "static-html")
        result = assembly.SiteBuild(workspace, config).build(workspace / "dist", config_path)
        state = project.read(workspace)
        check = site_inventory.seo_check(workspace / "dist", state)
        if not check["passed"]:
            raise ValueError(check["errors"])
        (workspace / ".agency" / "build.json").write_text(json.dumps(result, indent=2) + "\n")
        (workspace / ".agency" / "routes.json").write_text(json.dumps(result["routes"]) + "\n")
        result["page_limit"] = spec["max_pages"]
        output[name] = result
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--library", type=Path, required=True)
    args = parser.parse_args()
    root = project.private_workspace(args.output)
    root.mkdir(exist_ok=True)
    print(json.dumps(rehearse(root, args.library), indent=2))
