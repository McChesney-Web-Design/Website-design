#!/usr/bin/env python3
"""Build two fictional, private, illustrated agency practice sites."""
import argparse
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from components import site_parts as ui

FIELD_BRAND = {"name": "Ridge & Grade", "mark": "R/G", "tagline": "Sitework concept", "contact": "/contact/", "cta": "Discuss a site"}
FIELD_NAV = [("/", "Home"), ("/services/", "Services"), ("/site-notes/", "Site notes"), ("/contact/", "Contact")]
GARDEN_BRAND = {"name": "Cedarline", "mark": "C", "tagline": "Outdoor spaces concept", "contact": "/#estimate", "cta": "Discuss a garden"}
GARDEN_NAV = [("/", "Home"), ("/#services", "Services"), ("/#approach", "Approach")]
FIELD_SERVICES = [
    {"title": "Excavation", "description": "Preparing the ground for a defined project — access, existing conditions and the intended work matter.", "href": "/services/excavation/"},
    {"title": "Grading", "description": "Shaping a site around planned elevations, usable space and drainage considerations.", "href": "/services/grading/"},
    {"title": "Septic installation", "description": "Onsite wastewater installation depends on the approved site evaluation, design and local requirements.", "href": "/services/septic/"},
]
FIELD_PROCESS = [
    ("Understand the site", "Start with the location, plans or photos, access and the outcome you have in mind."),
    ("Define the work", "Clarify scope, which approvals or other trades are involved, and the next decision."),
    ("Plan the handoff", "Discuss sequencing and project-specific constraints before any work begins."),
]
DETAILS = {
    "excavation": ("Excavation", "Excavation starts with the site.", "Site excavation can make room for a foundation, access or a planned development. A useful estimate starts with a clear purpose and actual site conditions.",
                   [("Access", "Where machinery and materials can reach the intended work."), ("Scope", "What needs to be moved, removed or left undisturbed."), ("Coordination", "Plans, known utilities and the responsibilities of other trades.")]),
    "grading": ("Grading", "Grading shapes what comes next.", "Grading prepares terrain for its intended use. Existing slope, elevations, soil and the owner's plans influence the appropriate scope.",
                 [("Intended use", "A building pad, approach or open area may call for different work."), ("Existing terrain", "Discuss water movement, access and features that should remain."), ("Project plans", "Confirm design elevations and requirements with the appropriate professionals.")]),
    "septic": ("Septic installation", "Septic installation starts with the property.", "Onsite wastewater systems depend on the property, site evaluation, system design and approval from the relevant local authority. No two sites can be assumed identical.",
               [("Site evaluation", "Confirm the location and documented suitability of the intended system."), ("Responsibility", "Identify who will design, permit, install and inspect the system."), ("Scope", "Use an approved plan to discuss the installation, access and timing.")])
}


def field_pages():
    picture = ui.figure("/assets/field-plan.svg", "Illustrated topographic field plan with excavator", "01 / Original concept illustration — not company project photography.")
    pages = {
        "/": ("Ridge & Grade | Sitework design concept", "Fictional contractor website practice: excavation, grading and septic installation with a clear inquiry path.",
              ui.hero("Site preparation / Local contractor concept", "Good ground changes everything.", "Excavation, grading and septic installation — three example services shaped around the questions that matter before the first machine arrives.",
                      FIELD_BRAND["cta"], FIELD_BRAND["contact"], picture)
              + ui.service_rows(FIELD_SERVICES, "From first cut to ready ground.")
              + ui.process(FIELD_PROCESS, "A clearer path to the first day.", "An example customer journey for a sitework inquiry.")
              + ui.cta("Tell us about the site.", "Explore a qualified project inquiry without sharing personal information.", "Try the inquiry", "/contact/")),
        "/services/": ("Sitework services | Ridge & Grade", "Explore the scope of fictional excavation, grading and septic service pages and the information a useful inquiry requires.",
                      '<section class="hero"><div class="hero-copy"><p class="eyebrow">Work / Scope</p><h1>Make the work clear.</h1><p class="intro">Three example service pages. Each explains its scope and the questions a contractor and customer should discuss.</p></div></section>'
                      + ui.service_rows(FIELD_SERVICES, "Explore by project type.")
                      + ui.cta("Not sure where to begin?", "Start with the project type and the site. The next step is a conversation, not a promise of a quote.", "Explore inquiry", "/contact/")),
        "/site-notes/": ("Site notes | Ridge & Grade", "An illustrated fictional sitework scenario describing the sequence and questions of preparing a property.",
                         '<section class="editorial"><div><p class="eyebrow">Field notes / Illustration 01</p><h1>Before the first cut.</h1><p class="intro">An example of how a contractor can explain a project: intended use, existing constraints, work scope and the next decision. This is an illustrated scenario, not an actual completed project.</p></div>' + picture + '</section>'
                         + ui.process(FIELD_PROCESS, "Show the thinking behind the work.", "Real websites should replace this illustrative story with authorized project facts and photographs.")
                         + ui.cta("Have a site in mind?", "Use the example inquiry to see how an initial project conversation can begin.", "Project inquiry", "/contact/")),
        "/contact/": ("Project inquiry | Ridge & Grade", "Try a safe, fictional project inquiry demonstration with preset choices and clear non-delivery feedback.",
                      '<section class="hero"><div class="hero-copy"><p class="eyebrow">Contact / Demo</p><h1>Let’s talk ground.</h1><p class="intro">It starts with the type of project and a few practical details. This fictional concept does not collect or transmit contact information.</p></div></section>'
                      + ui.estimate_panel(["Foundation excavation", "Grading and site preparation", "Septic installation", "Other sitework"])
                      + ui.cta("Explore the scope first.", "Review the example trade pages if you are still deciding what kind of help a site needs.", "View services", "/services/")),
    }
    for slug, (label, title, text, checks) in DETAILS.items():
        pages[f"/services/{slug}/"] = (
            f"{label} concept | Ridge & Grade",
            f"Learn about the fictional website's {label.lower()} service scope, project considerations and inquiry next step.",
            f'<section class="hero"><div class="hero-copy"><p class="eyebrow">Services / {ui.e(label)}</p><h1>{ui.e(title)}</h1><p class="intro">{ui.e(text)}</p><a class="primary" href="/contact/">Discuss an example project <span aria-hidden="true">↗</span></a></div></section>'
            + ui.process(checks, "What shapes the scope.", "General buyer considerations; project-specific capabilities and requirements always need confirmation.")
            + ui.cta("Begin with the site.", "Browse the other example services to understand the boundaries of the project.", "All services", "/services/"))
    return pages


def garden_pages():
    picture = ui.figure("/assets/garden-plan.svg", "Illustrated garden plan with trees, planted areas and a curving path", "An original landscape concept illustration — not a completed client garden.")
    services = [
        {"title": "Outdoor living", "description": "An inviting place to gather starts with the way a household wants to use its space."},
        {"title": "Paths & planting", "description": "Consider movement, existing vegetation, shade, seasonality and the character of the home."},
        {"title": "Site preparation", "description": "Plan access, terrain and project boundaries before choosing finishes."},
    ]
    return {"/": ("Cedarline | Outdoor spaces design concept", "A distinct fictional landscape website practice: garden design concepts, outdoor living and a safe inquiry flow.",
                   ui.hero("A fictional landscape studio concept", "Outside, thoughtfully.", "An editorial concept for outdoor spaces shaped around the everyday experience of home. Quiet, grounded and deeply specific to place.",
                           "Discover the approach", "/#approach", picture, "editorial")
                   + ui.service_rows(services, "Room to live outdoors.", "editorial")
                   + '<div id="approach"></div>'
                   + ui.process([("Listen", "What do you want the space to make possible?"), ("Observe", "Study movement, site and existing features."), ("Shape", "Discuss an approach that fits the place and the priorities.")], "A garden starts with a conversation.")
                   + ui.estimate_panel(["Outdoor gathering area", "Garden paths and planting", "Site preparation"])
                   + ui.cta("Make space for the everyday.", "A quieter and more editorial visual direction, separate from the industrial field-note example.", "Try the example inquiry", "/#estimate"))}


def build(output, variant):
    output = Path(output).resolve()
    if output == ROOT or ROOT in output.parents:
        # Only ignored generated output may be built inside the toolkit.
        if "dist" not in output.relative_to(ROOT).parts:
            raise ValueError("Use an isolated external directory or ignored dist output")
    output.mkdir(parents=True, exist_ok=True)
    brand, nav, pages = (FIELD_BRAND, FIELD_NAV, field_pages()) if variant == "field" else (GARDEN_BRAND, GARDEN_NAV, garden_pages())
    assets = output / "assets"
    assets.mkdir(exist_ok=True)
    for name in ("base.css", variant + ".css", "estimate.js", variant + "-plan.svg"):
        shutil.copyfile(ROOT / "components" / name, assets / name)
    background, ink, glyph = ("#293326", "#efb849", "R/G") if variant == "field" else ("#f8f4eb", "#243f32", "C")
    (assets / "mark.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><rect width="64" height="64" rx="4" fill="{background}"/><text x="32" y="40" text-anchor="middle" fill="{ink}" font-family="sans-serif" font-size="20" font-weight="bold">{glyph}</text></svg>', encoding="utf-8")
    for route, (title, description, body) in pages.items():
        path = output / route.lstrip("/") / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(ui.page(brand, nav, route, title, description, body, variant), encoding="utf-8")
    (output / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    return {route: {"route": route, "title": title, "description": description} for route, (title, description, _) in pages.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--variant", choices=("field", "garden"), default="field")
    args = parser.parse_args()
    print(f"Built {len(build(args.output, args.variant))} fictional {args.variant} pages locally. No deployment.")
