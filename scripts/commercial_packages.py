"""Commercial scope shared by the agency planner, builder and sales artifacts."""

import json
import re
from pathlib import Path

CATALOG = json.loads((Path(__file__).resolve().parents[1] / "workflows/commercial-packages.json").read_text())
PACKAGE_IDS = tuple(CATALOG["packages"])


def specification(package_id):
    if not isinstance(package_id, str) or package_id not in PACKAGE_IDS:
        raise ValueError("Select Starter, Professional or Signature")
    package = CATALOG["packages"][package_id]
    parent = specification(package["inherits"]) if package.get("inherits") else {"features": [], "conditional_features": {}}
    return {
        **CATALOG["common"], **package, "id": package_id, "currency": CATALOG["currency"],
        "introductory_policy": CATALOG["introductory_policy"],
        "features": list(dict.fromkeys(parent["features"] + package["features"])),
        "conditional_features": parent["conditional_features"] | package["conditional_features"],
    }


def from_request(request):
    """Read an explicit commercial reference, leaving task intent to the planner."""
    matches = set(re.findall(
        r"(?<![\w-])(starter|professional|signature)\s+(?:web\s*site|package|plan)\b",
        request.casefold(),
    ))
    upgrade = re.search(r"\bupgrade\b.*?\bto\s+(?:our\s+)?(starter|professional|signature)\b", request.casefold())
    if upgrade:
        return upgrade[1]
    if len(matches) > 1:
        raise ValueError("Request names multiple packages. Resolve the opted-in scope before selecting one.")
    return next(iter(matches), None)


def page_limit_issue(package_id, routes):
    package = specification(package_id)
    # Query strings and fragments are excluded by the planner. A trailing slash
    # does not create an additional substantive page.
    count = len({path.rstrip("/") for path in routes})
    if count > package["max_pages"]:
        return f'{package["name"]} allows {package["max_pages"]} substantive page(s). Selected scope has {count}. {package["escalation"]}'
    return None
