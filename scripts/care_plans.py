"""Versioned care terms. Existing agreements retain their original plan version."""

import json
from pathlib import Path

CATALOG = json.loads((Path(__file__).resolve().parents[1] / "workflows/care-plans.json").read_text())
CURRENT_VERSION = CATALOG["version"]
CURRENT_PLANS = CATALOG["plans"]
LEGACY_PLANS = {
    "essential": {"name": "Essential Care (legacy)", "monthly_price_usd": 49, "included_minutes": 0,
                  "acknowledgment_business_days": 2},
    "professional": {"name": "Professional Care (legacy)", "monthly_price_usd": 99, "included_minutes": 60,
                     "acknowledgment_business_days": 1},
    "none": CURRENT_PLANS["none"],
}


def terms(plan, version=1):
    definitions = {1: LEGACY_PLANS, CURRENT_VERSION: CURRENT_PLANS}
    if type(version) is not int or version not in definitions:
        raise ValueError("Unknown care plan agreement version")
    if not isinstance(plan, str) or plan not in definitions[version]:
        raise ValueError("Care plan does not belong to the recorded agreement version")
    return definitions[version][plan].copy()
