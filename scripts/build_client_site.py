#!/usr/bin/env python3
"""Assemble an offline review site from scoped routes and a private evidence ledger."""

import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from components import page_plan_parts, site_parts as ui, starter_parts
from scripts import commercial_packages, project_workflow as project, site_inventory

ROOT = project.ROOT
ROUTE = re.compile(r"/(?:[a-z0-9]+(?:-[a-z0-9]+)*/)*\Z")
COLOR = re.compile(r"#[a-fA-F0-9]{6}\Z")
PRIVATE_TOKEN = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:ghp_|github_pat_|sk_live_)[A-Za-z0-9_]{8,}")
MEDIA_TYPES = {".jpg", ".jpeg", ".png", ".webp", ".avif"}
VIDEO_TYPES = {".mp4", ".webm"}
MAX_ASSET = 8 * 1024 * 1024
PROJECT_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,95}\Z")
SECTION_TYPES = {"services", "copy", "testimonials", "faq", "gallery", "comparison", "inquiry"}
CONTACT_EMAIL = re.compile(r"[A-Za-z0-9._+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\Z")
CONTACT_PHONE = re.compile(r"\+[1-9][0-9]{6,14}\Z")



def requires_starter_experience(state, package, target):
    """Require the modern experience for new real review builds, not old paid candidates."""
    return (package["id"] == "starter" and target == "offline-review"
            and state["project"]["purpose"] != "fictional"
            and state["task"] in {"new", "redesign", "demo"})


def verified_social_fact_ids(configured, facts):
    """Use explicit choices or discover unique profile facts already reviewed."""
    if configured is not None and not isinstance(configured, dict):
        raise ValueError("Social mappings must be keyed by platform")
    selected = dict(configured or {})
    for platform in ("facebook", "instagram", "google"):
        candidates = {f["value"].rstrip("/"): fid for fid, f in facts.items()
                      if f.get("field") == f"social.{platform}" and f.get("status") == "verified"
                      and isinstance(f.get("value"), str) and f["value"].strip()}
        if platform not in selected and len(candidates) == 1:
            selected[platform] = next(iter(candidates.values()))
    return selected


def apply_social_art(link_group, icon_entries):
    """Replace only the decorative interior of already-reviewed native anchors."""
    for destination, image_src in icon_entries:
        key = re.escape(ui.e(destination))
        marker = r'(<a class="mwd-social-link" href="' + key + r'"[^>]*>).*?(</a>)'
        icon = f'<img class="assembly-social-brand-icon" src="{ui.e(image_src)}" width="30" height="30" alt="">'
        link_group = re.sub(marker, lambda m: m[1] + icon + m[2], link_group, count=1, flags=re.DOTALL)
    return link_group


def follow_strip(link_group, position, only_google=False):
    """Use the reviewed component's native links and the existing reveal engine."""
    if not link_group:
        return ""
    title = "Find us on Google" if only_google else "Follow us"
    trigger = "load" if position == "header" else "scroll"
    replay = ''
    if position == "footer":
        replay = ' data-replay="true"'
        link_group = link_group.replace('data-trigger="scroll"', 'data-trigger="scroll" data-replay="true"', 1)
    return (f'<div class="assembly-follow assembly-follow-{position}">'
            f'<p class="assembly-follow-label mwd-reveal" data-effect="up" data-split="whole" data-trigger="{trigger}"{replay}>'
            f'{title}</p>{link_group}</div>')


class SiteBuild:
    def __init__(self, workspace, config, target="offline-review"):
        self.workspace = workspace
        self.config = config
        self.state = project.read(workspace)
        errors = project.issue_list(self.state)
        if errors:
            raise ValueError("; ".join(errors))
        self.package = commercial_packages.specification(self.state["scope"].get("package"))
        self.identity = self.state["project"]
        if target not in {"offline-review", "paid-candidate"}:
            raise ValueError("Unsupported assembly target")
        self.target = target
        if not PROJECT_ID.fullmatch(self.identity["id"]):
            raise ValueError("Use a stable, lowercase project identifier")
        self.facts = {fact["id"]: fact for fact in self.state["facts"]}
        self.evidence_assets = {asset["id"]: asset for asset in self.state["assets"]}
        self.assets = {}
        self.feature_notes = []
        self.skin = config.get("design", "field")
        if self.skin not in {"field", "garden"}:
            raise ValueError("Choose the field or garden layout")
        self.accent = config.get("accent", "")
        if self.accent and not COLOR.fullmatch(self.accent):
            raise ValueError("Accent must be a six-digit hex color")
        self.pages = config["pages"]
        coverage = [" ".join(self.fact(row["coverage_fact"], "service_area").split()).casefold()
                    for row in self.pages if row.get("kind") == "service-area"]
        if len(set(coverage)) != len(coverage):
            raise ValueError("Use one distinct evidenced service area per localized page")
        self.routes = [row["path"] for row in self.pages]
        if any(not isinstance(route, str) or not ROUTE.fullmatch(route) for route in self.routes):
            raise ValueError("Pages require a canonical route such as / or /services/")
        if len(self.routes) != len(set(self.routes)) or "/" not in self.routes:
            raise ValueError("Page routes must be unique and include the homepage")
        if set(self.routes) != set(self.state["scope"]["routes"]):
            raise ValueError("Build routes must match the selected routes in the project scope")
        issue = commercial_packages.page_limit_issue(self.package["id"], self.routes)
        if issue:
            raise ValueError(issue)
        self.seo = {row["route"]: row for row in self.state["seo"]["pages"]}
        if set(self.routes) - self.seo.keys():
            raise ValueError("Every selected page needs a reviewed SEO title and description")
        identity_name = self.fact(config["identity_fact"], "identity")
        if identity_name != self.identity["name"]:
            raise ValueError("Verified identity does not match this project")
        self.brand = {"name": identity_name, "mark": config["mark"], "tagline": self.fact(config["tagline_fact"]),
                      "contact": config["inquiry_route"] + "#estimate", "cta": "Project inquiry"}
        self.logo = self.image(config["logo"]) if config.get("logo") else ""
        if config["inquiry_route"] not in self.routes:
            raise ValueError("Inquiry route is outside the site")
        self.navigation = [(row["path"], row["label"]) for row in self.pages if row.get("nav", True)]
        self.inquiries = [page["path"] for page in self.pages for section in page.get("sections", [])
                          if section["type"] == "inquiry"]
        if self.inquiries != [config["inquiry_route"]]:
            raise ValueError("Include one inquiry section on the configured inquiry route")
        social_ids = verified_social_fact_ids(config.get("social_facts"), self.facts)
        self.profiles = {kind: self.profile(kind, fact_id) for kind, fact_id in social_ids.items()}
        self.vendored = dict()
        self.paid_contact = self.production_contact() if target == "paid-candidate" else None
        starter = config.get("starter_experience")
        if starter is None and requires_starter_experience(self.state, self.package, self.target):
            raise ValueError("A real Starter review needs an evidence-led starter_experience configuration")
        self.starter = self.starter_experience(starter)
        if self.starter and self.starter["journey"] == "urgent-service":
            self.brand.update(cta="Call the team",
                              contact=self.paid_contact[1] if self.paid_contact else "/#estimate")
        elif self.starter:
            self.brand["cta"] = "Request an estimate"
        self.page_plan = page_plan_parts.compile_plan(config.get("page_plan"), self.routes,
                                                     config["inquiry_route"], self.fact, self.starter_original)
        self.page_plan_phone = ""
        if self.page_plan:
            self.starter_original(config.get("logo"), "company-logo")
            self.brand["cta"] = self.page_plan["cta"]
            if self.page_plan["journey"] == "urgent-service":
                self.page_plan_phone = self.fact(config["page_plan"].get("phone_fact"), "phone")
                if not CONTACT_PHONE.fullmatch(self.page_plan_phone):
                    raise ValueError("Urgent page plan needs a verified international-format phone number")
                if self.paid_contact and self.paid_contact[1] != "tel:" + self.page_plan_phone:
                    raise ValueError("Urgent page plan phone must match the approved live contact")
                if self.paid_contact:
                    self.brand["contact"] = self.paid_contact[1]
            self.feature_notes.append("Evidence-led page plan: " + self.page_plan["journey"])
        if self.starter:
            self.navigation = [("/#work", "Our work")]
            if any(section["type"] == "services" for section in self.pages[0].get("sections", [])):
                self.navigation.append(("/#services", "Services"))

    def starter_experience(self, raw):
        if raw is None:
            return None
        if (not isinstance(raw, dict) or self.package["id"] != "starter" or self.routes != ["/"]
                or self.identity["purpose"] == "fictional"):
            raise ValueError("The Starter experience is for a real one-page Starter project")
        journey = raw.get("journey")
        if journey not in {"urgent-service", "planned-project"}:
            raise ValueError("Choose one evidence-led Starter journey")
        coverage = self.fact(raw.get("coverage_fact"), "service_area")
        proof = self.fact(raw.get("proof_fact"))
        if not isinstance(proof, str) or len(proof) > 360:
            raise ValueError("Starter proof needs one concise verified fact")
        self.starter_original(self.config.get("logo"), "company-logo")
        image = self.pages[0].get("image")
        if not isinstance(image, dict):
            raise ValueError("Starter requires a real project photo in the opening composition")
        self.starter_original(image.get("asset"), "company-photo")
        for image_row in (image, raw.get("proof_image")):
            if image_row is not None:
                if not isinstance(image_row, dict):
                    raise ValueError("Starter proof images use the standard figure configuration")
                self.starter_original(image_row.get("asset"), "company-photo")
                if image_row.get("mobile_asset"):
                    self.starter_original(image_row["mobile_asset"], "company-photo")
        phone = ""
        if journey == "urgent-service":
            phone = self.fact(raw.get("phone_fact"), "phone")
            if not CONTACT_PHONE.fullmatch(phone):
                raise ValueError("Urgent Starter needs a verified international-format phone number")
            if self.paid_contact and self.paid_contact[1] != "tel:" + phone:
                raise ValueError("Urgent Starter phone must match the approved live contact")
        self.feature_notes.append("Evidence-led Starter journey: " + journey)
        return {"journey": journey, "coverage": coverage, "proof": proof,
                "proof_image": raw.get("proof_image"), "phone": phone}

    def starter_original(self, asset_id, role):
        asset = self.evidence_assets.get(asset_id, {})
        if (asset.get("brand_role") != role or asset.get("authenticity") != "company"
                or asset.get("kind") in {"illustration", "generated"}
                or asset.get("rights") not in {"owner-approved", "licensed", "original"}
                or not asset.get("reference") or not asset.get("rights_evidence")):
            raise ValueError(f"Starter requires verified authentic {role}; no illustrative substitutes")

    def business_schema(self, route):
        selected = self.config.get("business_schema")
        if not selected or route != "/" or not self.paid_contact:
            return ""
        name = self.fact(selected["name_fact"], "business_name")
        if name != self.identity["name"]:
            raise ValueError("Structured data must match the verified business name")
        kind = self.fact(selected["type_fact"], "seo.business_type")
        if kind not in {"LocalBusiness", "HomeAndConstructionBusiness", "GeneralContractor"}:
            raise ValueError("Use a reviewed supported schema business type")
        canonical = self.seo[route].get("canonical")
        if not canonical or canonical != self.identity.get("production_origin", "").rstrip("/") + "/":
            raise ValueError("Use the approved production homepage in structured data")
        schema = {"@context": "https://schema.org", "@type": kind, "name": name, "url": canonical}
        areas = [self.fact(fact, "service_area") for fact in selected.get("area_facts", [])]
        if areas:
            schema["areaServed"] = list(dict.fromkeys(areas))
        if self.paid_contact[1].startswith("tel:"):
            schema["telephone"] = self.paid_contact[2]
        serialized = json.dumps(schema, ensure_ascii=False).replace("<", "\\u003c")
        return f'<script type="application/ld+json">{serialized}</script>'

    def production_contact(self):
        approval = self.state["approvals"]
        if self.identity["purpose"] != "paid" or any(approval.get(key, {}).get("status") != "approved"
                                                     for key in ("scope", "content")):
            raise ValueError("Paid candidates require an approved paid scope and content")
        fact_id = self.config.get("production_contact_fact")
        contact = approval.get("production_contact", {})
        if not fact_id or contact.get("status") != "approved" or contact.get("fact_id") != fact_id:
            raise ValueError("Record approval for the exact verified production contact fact")
        data = self.facts.get(fact_id, {})
        if contact.get("fact_sha256") != project.digest(data):
            raise ValueError("The approved production contact fact has changed or lacks a verified digest")
        if data.get("field") == "phone":
            number = self.fact(fact_id, "phone")
            if CONTACT_PHONE.fullmatch(number):
                return "Call the team", "tel:" + number, number
        elif data.get("field") == "contact.email":
            address = self.fact(fact_id, "contact.email")
            if CONTACT_EMAIL.fullmatch(address):
                return "Email the team", "mailto:" + address, address
        raise ValueError("Production contact must be one verified phone number in international format or email address")

    def fact(self, fact_id, field=None):
        row = self.facts.get(fact_id, {})
        value = row.get("value")
        if (row.get("status") != "verified" or not isinstance(value, str) or not value.strip()
                or (field and row.get("field") != field)):
            raise ValueError(f"Verified text evidence is missing or mismatched: {fact_id}")
        return value

    def profile(self, kind, fact_id):
        value = self.fact(fact_id, f"social.{kind}")
        parsed = urlsplit(value)
        if not project.https_url(value) or not parsed.path.strip("/") or parsed.path.strip("/") == "search":
            raise ValueError(f"Profile must lead to the source-confirmed business listing: {kind}")
        if kind == "google":
            path = parsed.path.rstrip("/").lower()
            query = parse_qs(parsed.query)
            if path.endswith("/maps/search") and not (query.get("query_place_id") or query.get("place_id")):
                raise ValueError("Google links must point to the exact Business Profile, not general Maps search")
        return value

    def media(self, asset_id, extensions):
        asset = self.evidence_assets.get(asset_id, {})
        if (asset.get("rights") not in {"owner-approved", "licensed", "original", "illustration"}
                or not asset.get("rights_evidence") or not asset.get("reference")):
            raise ValueError(f"Asset lacks provenance and use rights: {asset_id}")
        path = project.within(self.workspace, asset["path"])
        if not path.is_file() or path.suffix.lower() not in extensions or path.stat().st_size > MAX_ASSET:
            raise ValueError(f"Use a supported, locally optimized asset under 8 MiB: {asset_id}")
        digest = project.hash_file(path)
        if asset.get("sha256") != digest:
            raise ValueError(f"Asset digest no longer matches reviewed bytes: {asset_id}")
        name = digest + path.suffix.lower()
        self.assets[asset_id] = {"source": path, "name": name, "sha256": digest}
        return f"/assets/{name}"

    def image(self, asset_id):
        return self.media(asset_id, MEDIA_TYPES)

    def figure(self, row):
        src = self.image(row["asset"])
        alt = row["alt"]
        if not isinstance(alt, str) or not alt.strip():
            raise ValueError("Provide image alt text in the content configuration")
        caption = self.fact(row["caption_fact"]) if row.get("caption_fact") else ""
        width, height = row["size"]
        if any(type(value) is not int or not 0 < value <= 8192 for value in (width, height)):
            raise ValueError("Image dimensions must be positive integers up to 8192")
        rendered = ui.figure(src, alt, caption, width, height)
        if row.get("mobile_asset"):
            mobile = self.image(row["mobile_asset"])
            prior, _, tag_and_rest = rendered.partition("<img ")
            tag, _, rest = tag_and_rest.partition(">")
            rendered = (prior + '<picture><source media="(max-width: 640px)" '
                        f'srcset="{ui.e(mobile)}"><img {tag}></picture>' + rest)
        return rendered

    def component(self, resource_id, version, filename):
        match = [row for row in self.state.get("resource_reuse", {}).get("selected", [])
                 if (row["id"], row["version"]) == (resource_id, version)]
        if not match:
            raise ValueError(f"Vendor the approved {resource_id}@{version} bundle before building")
        # Acquire only the selected runtime file. The project ledger holds verified
        # catalog hashes and is private. Recheck bytes before integrating.
        for item in match[0]["files"]:
            if Path(item["path"]).name == filename:
                bundled = project.within(self.workspace, item["path"])
                if project.hash_file(bundled) != item["sha256"]:
                    raise ValueError(f"Vendored resource changed: {resource_id}/{filename}")
                self.vendored[filename] = bundled
                return bundled
        raise ValueError(f"Expected runtime file in {resource_id}: {filename}")

    def social(self):
        if not self.profiles:
            self.feature_notes.append("No social profiles supplied with verified evidence")
            return "", ""
        # Execute the toolkit-reviewed renderer only if its reviewed catalog digest
        # matches the vendored copy. Never execute arbitrary project Python.
        renderer = self.component("animated-social-links", "1.0.0", "render_social.py")
        reviewed_renderer_sha = "b0115e9a2efd22de81b80f5d6da0520fa9d3f3d224729e2f332bc09283613640"
        renderer_source = renderer.read_bytes()
        if hashlib.sha256(renderer_source).hexdigest() != reviewed_renderer_sha:
            raise ValueError("Social renderer differs from the reviewed version")
        namespace = {"__name__": "agency_social_renderer"}
        exec(compile(renderer_source, str(renderer), "exec"), namespace)
        self.vendored.pop("render_social.py")
        self.component("animated-social-links", "1.0.0", "social.css")
        self.feature_notes.append("Shared animated social groups use one profile mapping")
        icon_map = self.config.get("social_icon_assets") or {}
        if not isinstance(icon_map, dict) or not icon_map.keys() <= self.profiles.keys():
            raise ValueError("Social brand icons must be mapped to verified profile links")
        icon_entries = []
        for platform, asset_id in icon_map.items():
            asset = self.evidence_assets.get(asset_id, {})
            if (asset.get("brand_role") != "social-icon" or asset.get("platform") != platform
                    or asset.get("rights") not in {"owner-approved", "licensed", "original"}):
                raise ValueError(f"{platform}: approved platform art must be recorded in the project ledger")
            icon_entries.append((self.profiles[platform], self.image(asset_id)))
        return tuple(follow_strip(apply_social_art(namespace["render"](self.profiles, placement), icon_entries),
                                  placement, only_google=set(self.profiles) == {"google"})
                     for placement in ("header", "footer"))

    def inquiry(self, section):
        plan = getattr(self, "page_plan", None)
        if plan and self.page_plan_phone:
            return starter_parts.starter_call_panel(self.page_plan_phone, href=self.paid_contact[1] if self.paid_contact else "")
        if self.starter and not plan and self.starter["journey"] == "urgent-service":
            return starter_parts.starter_call_panel(self.starter["phone"], href=self.paid_contact[1] if self.paid_contact else "")
        if self.paid_contact:
            label, address, display = self.paid_contact
            return (f'<section class="assembly-section" id="estimate"><h2>{ui.e(plan["cta"] if plan else "Contact")}</h2>'
                    f'<a class="primary" href="{ui.e(address)}">{ui.e(label)} <span>{ui.e(display)}</span></a></section>')
        choices = [self.fact(fact) for fact in section["options"]]
        if len(choices) < 2:
            raise ValueError("The demonstration inquiry needs at least two reviewed example choices")
        if section.get("style", "simple") == "simple":
            panel = ui.estimate_panel(choices)
            return panel.replace("<h2>Project inquiry</h2>", f'<h2>{ui.e(plan["cta"])}</h2>', 1) if plan else panel
        if section.get("style") != "guided" or "custom_estimate" not in self.package["features"]:
            raise ValueError("Guided inquiry requires Professional or Signature scope")
        self.component("business-interactions", "1.0.0", "business.css")
        self.component("business-interactions", "1.0.0", "business.js")
        self.vendored["preview-estimate.js"] = ROOT / "components" / "preview-estimate.js"
        timings = [self.fact(fact) for fact in section["timeframe_options"]]
        if len(timings) < 2:
            raise ValueError("Provide at least two reviewed timeframe examples")

        def step(label, id_, options):
            values = "".join(f"<option>{ui.e(option)}</option>" for option in options)
            return (f'<fieldset data-estimate-step><legend>{label}</legend><label for="{id_}">{label}</label>'
                    f'<select id="{id_}" required><option value="">Choose an example</option>{values}</select></fieldset>')

        fields = step("Example project type", "guided-type", choices) + step("Example timeframe", "guided-timeframe", timings)
        if section.get("budget_options"):
            fields += step("Example budget range", "guided-budget", [self.fact(fact) for fact in section["budget_options"]])
        self.feature_notes.append("Guided example reuses the verified business interactions component without a form or personal data")
        title = ui.e(plan["cta"] if plan else "Project inquiry")
        return (f'<section class="assembly-section" id="estimate"><h2>{title}</h2>'
                '<p>Try these preset choices. This demonstration does not request personal information or send anything.</p>'
                '<div class="mwd-estimate" data-preview-estimate><progress aria-label="Inquiry example progress"></progress>'
                f'<p role="status" data-estimate-status></p>{fields}'
                '<div hidden data-estimate-control><button type="button" data-estimate-prev>Back</button> '
                '<button type="button" data-estimate-next>Next</button> '
                '<button type="button" data-estimate-submit>Finish example</button></div></div></section>')

    def testimonial(self, item):
        self.fact(item["permission_fact"], "testimonial.rights")
        quote = self.fact(item["quote_fact"], "testimonial")
        byline = self.fact(item["attribution_fact"], "testimonial.attribution")
        if item.get("platform_fact"):
            byline += " · " + self.fact(item["platform_fact"], "testimonial.platform")
        visual = self.figure(item["image"]) if item.get("image") else ""
        return f'<blockquote>{visual}<p>{ui.e(quote)}</p><footer>{ui.e(byline)}</footer></blockquote>'

    def sections(self, row):
        output = []
        for position, section in enumerate(row.get("sections", []), 1):
            kind = section["type"]
            if kind not in SECTION_TYPES:
                raise ValueError(f"Unsupported section: {kind}")
            if kind == "services":
                services = [{"title": self.fact(item["title_fact"]), "description": self.fact(item["description_fact"]),
                             "href": item.get("route")} for item in section["items"]]
                if not services or any(item["href"] and item["href"] not in self.routes for item in services):
                    raise ValueError("Services need reviewed details and valid optional destination routes")
                output.append(ui.service_rows(services))
                continue
            if kind == "inquiry":
                output.append(self.inquiry(section))
                continue
            title = ui.e(section["heading"])
            if kind == "gallery":
                if "gallery" not in self.package["features"]:
                    raise ValueError("Dedicated project gallery requires Professional or Signature scope")
                body = "".join(self.figure(item) for item in section["items"])
            elif kind == "comparison":
                if "before_after" not in self.package["conditional_features"]:
                    raise ValueError("Matched project comparisons require Professional or Signature scope")
                before, after = (self.evidence_assets.get(section[key]["asset"], {}) for key in ("before", "after"))
                if (not before.get("project_id") or before.get("project_id") != after.get("project_id")
                        or before.get("phase") != "before" or after.get("phase") != "after"
                        or before.get("pair_verified") is not True or after.get("pair_verified") is not True
                        or before.get("sha256") == after.get("sha256")):
                    raise ValueError("Before and after require verified phases and the same project ID")
                body = self.figure(section["before"]) + self.figure(section["after"])
                if section.get("interactive") is True:
                    self.component("media-motion", "1.0.0", "media.css")
                    self.component("media-motion", "1.0.0", "media.js")
                    before, after = (section[key] for key in ("before", "after"))
                    if before["size"] != after["size"]:
                        raise ValueError("Interactive comparisons need aligned, same-sized media")
                    cid = f"compare-{position}"
                    layers = "".join(f'<img src="{self.image(item["asset"])}" alt="{ui.e(item["alt"])}">'
                                     for item in (before, after))
                    body = (f'<div class="assembly-compare-interaction"><div class="mwd-compare" id="{cid}">{layers}'
                            '<span class="mwd-before">Before</span><span class="mwd-after">After</span></div>'
                            f'<label>Comparison position <input type="range" class="mwd-compare-range" data-compare="{cid}" '
                            f'min="0" max="100" value="50"></label></div><div class="assembly-compare-fallback">{body}</div>')
                    self.feature_notes.append("Matched comparison uses the verified media-motion slider")
                else:
                    self.feature_notes.append("Matched project shown as a static comparison")
            elif kind == "testimonials":
                body = "".join(self.testimonial(item) for item in section["items"])
            elif kind == "faq":
                body = "".join(f'<details><summary>{ui.e(item["question"])}</summary>'
                               f'<p>{ui.e(self.fact(item["answer_fact"]))}</p></details>' for item in section["items"])
            else:
                body = "".join(f'<p>{ui.e(self.fact(fid))}</p>' for fid in section["facts"])
            if not body:
                raise ValueError(f"Section is empty: {kind}")
            output.append(f'<section class="assembly-section assembly-{kind}"><h2 class="mwd-reveal" data-effect="up" data-trigger="scroll">{title}</h2><div>{body}</div></section>')
        return "".join(output)

    def page(self, row, header_social, footer_social):
        route = row["path"]
        kind = row.get("kind", "standard")
        if kind not in {"standard", "case-study", "service-area"}:
            raise ValueError(f"Unsupported page kind: {kind}")
        if kind != "standard" and self.package["id"] != "signature":
            raise ValueError("Case studies and service area pages require Signature scope")
        visible_facts = {row["summary_fact"]}
        visible_facts.update(fact for section in row.get("sections", []) if section["type"] == "copy" for fact in section["facts"])
        if kind == "service-area":
            self.fact(row["coverage_fact"], "service_area")
            self.fact(row["local_value_fact"], "service_area.local_value")
            if not {row["coverage_fact"], row["local_value_fact"]} <= visible_facts:
                raise ValueError("Show verified local coverage and distinct local information in the page copy")
        if kind == "case-study":
            self.fact(row["project_fact"], "project")
            if row["project_fact"] not in visible_facts:
                raise ValueError("Show the verified project information in the case study")
        hero_media = self.figure(row["image"]) if row.get("image") else ""
        if row.get("video"):
            if "video_hero" not in self.package["conditional_features"] or not row.get("image"):
                raise ValueError("Video needs Professional or Signature scope and a static visual fallback")
            video = self.media(row["video"], VIDEO_TYPES)
            poster = self.image(row["image"]["asset"])
            hero_media += f'<video controls muted playsinline preload="none" poster="{poster}" aria-label="Project video preview"><source src="{video}"></video>'
        head = self.fact(row["headline_fact"])
        hero = ui.hero(self.brand["tagline"], head, self.fact(row["summary_fact"]),
                       self.brand["cta"], self.brand["contact"], hero_media, "editorial" if self.skin == "garden" else "split")
        plan = getattr(self, "page_plan", None)
        plan_route = plan["routes"][route] if plan else None
        if plan_route:
            layout = plan_route["layout"]
            hero = hero.replace('class="hero ', f'class="hero page-plan-hero page-plan-{layout} ', 1)
            hero = hero.replace('</h1>', '</h1><p class="page-plan-coverage">' + ui.e(plan["coverage"]) + '</p>', 1)
        elif self.starter:
            hero = hero.replace('class="hero ', 'class="hero starter-hero ', 1)
            hero = hero.replace('</h1>', '</h1><p class="starter-coverage">'
                                + ui.e(self.starter["coverage"]) + '</p>', 1)
        if not plan and (not self.starter or self.starter["journey"] != "urgent-service"):
            hero = hero.replace("<h1>", '<h1 class="mwd-reveal" data-effect="up" data-trigger="load">', 1)
        primary = ui.nav(self.brand, self.navigation, route, self.skin)
        if self.starter:
            primary = primary.replace('class="site-header"', 'class="site-header starter-header"', 1)
        if self.logo:
            mark = f'<span class="mark" aria-hidden="true">{ui.e(self.brand["mark"])}</span>'
            primary = primary.replace(mark, f'<img class="mark brand-image" src="{self.logo}" alt="">', 1)
        primary = primary.removesuffix("</header>") + header_social + "</header>"
        footer = f'<footer class="assembled-footer"><strong>{ui.e(self.brand["name"])}</strong>{footer_social}'
        if not self.paid_contact:
            footer += '<p>Unofficial website demonstration. The inquiry example does not collect or send information.</p>'
        footer += "</footer>"
        seo = self.seo[route]
        sections = self.sections(row)
        if plan_route:
            if plan_route["proof"]:
                sections = page_plan_parts.proof_section(plan_route["proof"], self.figure) + sections
            if route != self.config["inquiry_route"]:
                destination = plan_route["next_route"]
                if destination == self.config["inquiry_route"]:
                    label, href = self.brand["cta"], self.brand["contact"]
                else:
                    destination_label = next(page["label"] for page in self.pages if page["path"] == destination)
                    label, href = "Continue to " + destination_label, destination
                sections += page_plan_parts.end_section(label, href)
        elif self.starter:
            photo = self.starter["proof_image"]
            sections = starter_parts.starter_proof(self.starter["proof"], self.figure(photo) if photo else "") + sections
        page_skin = self.skin + (" starter-page" if self.starter else "") + (" page-plan-site" if plan_route else "")
        extra_css = "".join(f'<link rel="stylesheet" href="/assets/{name}">' for name in ("social.css", "media.css", "business.css")
                            if name in self.vendored)
        extra_js = "".join(f'<script defer src="/assets/{name}"></script>' for name in ("media.js", "business.js", "preview-estimate.js")
                           if name in self.vendored)
        estimate_script = "" if self.paid_contact else '<script defer src="/assets/estimate.js"></script>'
        return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{ui.e(seo["title"])}</title><meta name="description" content="{ui.e(seo["description"])}">
<meta name="robots" content="noindex,nofollow">{self.business_schema(route)}
<link rel="stylesheet" href="/assets/base.css"><link rel="stylesheet" href="/assets/{self.skin}.css">
<link rel="stylesheet" href="/assets/reveal.css">{extra_css}<link rel="stylesheet" href="/assets/assembly.css">
<script defer src="/assets/reveal.js"></script>{estimate_script}{extra_js}</head>
<body class="{page_skin}">{primary}<main id="main" tabindex="-1">{hero}{sections}</main>{footer}</body></html>'''

    def build(self, output_dir, config_path):
        self.component("headline-drop-bounce", "1.0.0", "reveal.css")
        self.component("headline-drop-bounce", "1.0.0", "reveal.js")
        header_social, footer_social = self.social()
        pages = {row["path"]: self.page(row, header_social, footer_social) for row in self.pages}
        if any(PRIVATE_TOKEN.search(markup) for markup in pages.values()):
            raise ValueError("Sensitive material detected in site content")
        if output_dir.exists():
            raise ValueError("Build into a new output directory. Existing site files are preserved.")
        output_dir.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output_dir.parent) as temp:
            staged = Path(temp) / "site"
            assets = staged / "assets"
            assets.mkdir(parents=True)
            static = ["base.css", self.skin + ".css"]
            if not self.paid_contact:
                static.append("estimate.js")
            for name in static:
                shutil.copyfile(ROOT / "components" / name, assets / name)
            css = (ROOT / "components" / "assembly.css").read_text()
            if getattr(self, "page_plan", None):
                css += "\n" + (ROOT / "components" / "page-plan.css").read_text()
            if self.accent:
                css += f"\nbody {{ --accent: {self.accent}; }}\n"
            (assets / "assembly.css").write_text(css)
            for name, path in self.vendored.items():
                shutil.copyfile(path, assets / name)
            for item in self.assets.values():
                shutil.copyfile(item["source"], assets / item["name"])
                if project.hash_file(assets / item["name"]) != item["sha256"]:
                    raise ValueError("Asset changed during build")
            for route, markup in pages.items():
                path = staged / route.strip("/") / "index.html"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(markup, encoding="utf-8")
            for name, content in site_inventory.seo_files(self.state).items():
                (staged / name).write_text(content, encoding="utf-8")
            manifest = {
                "schema_version": 1, "project_id": self.identity["id"], "package": self.package["id"],
                "target": self.target, "routes": self.routes,
                "content_config": config_path.relative_to(self.workspace).as_posix(),
                "config_sha256": project.hash_file(config_path),
                "artifact": output_dir.relative_to(self.workspace).as_posix(),
                "artifact_sha256": project.hash_artifact(staged.parent, "site"),
                "assets": {key: {"output": value["name"], "sha256": value["sha256"]} for key, value in self.assets.items()},
                "resource_versions": sorted({row["id"] + "@" + row["version"] for row in
                                             self.state.get("resource_reuse", {}).get("selected", [])}),
                "feature_notes": sorted(set(self.feature_notes)),
                "qa_status": "required", "deployment_status": "not-deployed",
            }
            if getattr(self, "page_plan", None):
                canonical_json = json.dumps(self.config["page_plan"], sort_keys=True, separators=(",", ":"))
                manifest["page_plan_sha256"] = hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()
            staged.rename(output_dir)
        return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--config", required=True, help="Private workspace-relative JSON file")
    parser.add_argument("--output", required=True, help="Fresh workspace-relative reviewed output directory")
    parser.add_argument("--target", choices=("offline-review", "paid-candidate"), default="offline-review")
    args = parser.parse_args()
    try:
        workspace = project.private_workspace(args.workspace)
        config_path = project.within(workspace, args.config)
        output_dir = project.within(workspace, args.output)
        if Path(args.output).parts[0] in {".git", ".agency"}:
            raise ValueError("Site output must be separate from Git and private evidence")
        config = json.loads(config_path.read_text(encoding="utf-8"))
        if config.get("schema_version") != 1:
            raise ValueError("Unsupported site config version")
        manifest = SiteBuild(workspace, config, args.target).build(output_dir, config_path)
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(1, f"Assembly blocked: {exc}\n")


if __name__ == "__main__":
    main()
