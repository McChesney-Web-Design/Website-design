"""Offline check that approved business media is actually in the build.

The check validates evidence and file references, not ownership or a licence.
The builder is responsible for verifying both and for GitHub/browser readback.
"""
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit


ROLES = ("company-logo", "company-photo")
PUBLIC_RIGHTS = {"owner-approved", "licensed", "original"}
GAPS = {"not-found", "permission-needed", "unavailable"}
IMAGE_SUFFIXES = {".avif", ".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}


def required(state):
    return state["project"]["purpose"] != "fictional" and state["task"] in {"new", "redesign", "demo"}


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def local(root, relative):
    if not nonempty(relative) or Path(relative).is_absolute() or "\\" in relative or ".." in Path(relative).parts:
        return None
    path = (root / relative).resolve()
    return path if path.is_relative_to(root) else None


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()
        self.picture = None
        self.picture_has_img = False

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "picture":
            self.picture = set()
            self.picture_has_img = False
        if tag == "img":
            self.urls.add(attrs.get("src") or "")
            self.picture_has_img = self.picture is not None
        if tag == "img" or (tag == "source" and self.picture is not None):
            target = self.urls if tag == "img" else self.picture
            # The contract uses URL-encoded local file paths, not data URLs.
            srcset = attrs.get("srcset") or ""
            if "data:" not in srcset:
                for candidate in srcset.split(","):
                    tokens = candidate.split()
                    if tokens:
                        target.add(tokens[0])

    def handle_endtag(self, tag):
        if tag == "picture":
            if self.picture is not None and self.picture_has_img:
                self.urls.update(self.picture)
            self.picture = None


def referenced(path, out, image):
    parser = References()
    parser.feed(path.read_text(encoding="utf-8"))
    for value in parser.urls:
        try:
            u = urlsplit(value)
        except ValueError:
            continue
        if u.scheme or u.netloc or not u.path:
            continue
        relative = unquote(u.path)
        resolved = ((out / relative.lstrip("/")) if relative.startswith("/") else (path.parent / relative)).resolve()
        if resolved == image:
            return True
    return False


PUBLIC_PREVIEW_BASIS = "agency-owner-public-preview"


def standing_public_preview(state):
    """Return project-bound approval evidence, never inferred from a ZIP or site."""
    project = state.get("project", {})
    scope = state.get("scope", {})
    request = scope.get("agency_owner_build_request")
    if (project.get("purpose") == "fictional" or not nonempty(project.get("id"))
            or scope.get("customer_share_requested") is not True
            or any(scope.get(flag) is True for flag in ("preview_opt_out", "public_preview_opt_out", "internal_only"))
            or not isinstance(request, dict) or request.get("project_id") != project["id"]
            or request.get("public_preview_approved") is not True or not nonempty(request.get("evidence"))):
        return None
    return request["evidence"]


def company_authorized(asset, state, *, public, customer_preview=False):
    project_id = state["project"].get("id")
    permission = asset.get("company_permission")
    if not nonempty(project_id) or not isinstance(permission, dict):
        return False
    scope = permission.get("scope")
    allowed_scopes = ("public",) if public or asset.get("use_scope") == "public" else ("protected", "public")
    if (permission.get("project_id") != project_id or scope not in allowed_scopes
            or not nonempty(permission.get("evidence"))):
        return False
    if permission.get("basis") == PUBLIC_PREVIEW_BASIS:
        evidence = standing_public_preview(state)
        return (bool(evidence) and permission.get("evidence") == evidence
                and (not public or customer_preview) and scope == "public"
                and asset.get("use_scope") == "public"
                and asset.get("source_control") == "company-owned"
                and nonempty(asset.get("origin_evidence")))
    if permission.get("basis") == "agency-owner-standing":
        request = state.get("scope", {}).get("agency_owner_build_request")
        return (not public and scope == "protected" and asset.get("use_scope") == "protected"
                and isinstance(request, dict) and request.get("project_id") == project_id
                and nonempty(request.get("evidence"))
                and asset.get("source_control") == "company-owned"
                and nonempty(asset.get("origin_evidence")))
    return permission.get("basis") in (None, "explicit-company")


def authorized(asset, *, public):
    if not all(nonempty(asset.get(key)) for key in ("reference", "rights_evidence")):
        return False
    if asset.get("rights") in PUBLIC_RIGHTS and asset.get("use_scope") == "public":
        return True
    # Public asset rights and permission to retain/use a protected copy
    # are separate. A visible photo URL alone is not either.
    return (not public and asset.get("use_scope") == "protected"
            and asset.get("rights") in PUBLIC_RIGHTS | {"unknown"})


def issues(state, workspace, *, public=False, customer_preview=False):
    brand = state.get("brand", {})
    if not required(state) and not (public and state["project"]["purpose"] != "fictional") and "source_assets" not in brand:
        return []
    report = brand.get("source_assets")
    if not isinstance(report, dict):
        return ["Source assets: record the company logo and photo audit before completing this build."]
    out = local(workspace.resolve(), state["implementation"].get("output_dir"))
    if out is None or out == workspace.resolve() or not out.is_dir():
        return ["Source assets: configure the actual served build directory first."]
    problems = []
    checked_paths = {}
    for role in ROLES:
        rows = [a for a in state["assets"] if a.get("brand_role") == role]
        usable = [a for a in rows if a.get("authenticity") == "company" and authorized(a, public=False)
                  and company_authorized(a, state, public=False)]
        used = [a for a in rows if a.get("used") is True]
        check = report.get(role)
        if not isinstance(check, dict) or not isinstance(check.get("checked"), list) or not check["checked"] or not all(map(nonempty, check["checked"])):
            problems.append(f"Source assets: {role} needs a documented search.")
            continue
        status = check.get("status")
        if isinstance(status, str) and status in GAPS:
            if usable or used:
                problems.append(f"Source assets: {role} cannot be marked missing while approved or deployed media exists.")
            if not nonempty(check.get("reason")) or not nonempty(check.get("unblock")):
                problems.append(f"Source assets: {role} needs an exact blocker and request to unblock.")
            if public:
                problems.append(f"Source assets: {role} is {status}; ordinary customer-share and launch are blocked.")
            continue
        if status != "included" or not used:
            problems.append(f"Source assets: {role} needs at least one authentic asset in the build or a documented blocker.")
            continue
        for asset in usable:
            if asset.get("used") is not True and not nonempty(asset.get("exclusion_reason")):
                problems.append(f"Source assets: approved {asset.get('id', role)} is unused and needs an exclusion reason.")
        for asset in used:
            name = asset.get("id", role)
            if (asset.get("authenticity") != "company" or asset.get("kind") in {"illustration", "generated"}
                    or not authorized(asset, public=public)):
                problems.append(f"Source assets: {name} lacks authentic media or rights for this audience.")
                continue
            if not company_authorized(asset, state, public=public, customer_preview=customer_preview):
                problems.append(f"Source assets: {name} needs documented permission from this company for this project and audience.")
                continue
            image = local(out, asset.get("render_path"))
            if image is None or image.suffix.lower() not in IMAGE_SUFFIXES or not image.is_file():
                problems.append(f"Source assets: {name} is not uploaded in the served build directory.")
                continue
            if image in checked_paths and checked_paths[image] != role:
                problems.append(f"Source assets: {name} cannot stand in for both the logo and a company photo.")
                continue
            checked_paths[image] = role
            expected = asset.get("render_sha256")
            if (not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected)
                    or expected != sha256(image.read_bytes()).hexdigest()):
                problems.append(f"Source assets: {name} does not match the recorded optimized bytes.")
            placements = asset.get("render_pages")
            if not isinstance(placements, list) or not placements:
                problems.append(f"Source assets: {name} is missing its intended page placement.")
                continue
            for page in placements:
                html = local(out, page)
                if (not html or html.suffix.lower() != ".html" or not html.is_file()
                        or not referenced(html, out, image)):
                    problems.append(f"Source assets: {name} is not referenced by the rendered image markup on {page}.")
    return problems
