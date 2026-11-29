#!/usr/bin/env python3
"""Render private, offline owner dashboard or a plain-language draft report."""
import argparse
import html
import sys
from ops import read, portfolio, report, select


def dashboard(registry):
    data = portfolio(registry)
    e = lambda value: html.escape(str(value if value is not None else "Unavailable"))
    rows = []
    for c in data["clients"]:
        details = c["operations"]
        row = [c["client"], c["domain"], c["plan"], c["status"], c["repository"], c["kind"],
               details.get("monitoring"), details.get("last_deployment"), details.get("form_health"),
               details.get("backup_status"), details.get("domain_renewal"), details.get("report_status"),
               details.get("included_update_minutes_remaining"), details.get("open_incidents"),
               details.get("outstanding_tasks"), details.get("monthly_infrastructure_cost_usd")]
        rows.append("<tr>" + "".join("<td>" + e(x) + "</td>" for x in row) + "</tr>")
    cols = ["Client", "Website", "Plan", "Status", "Source", "Hosting", "Monitoring", "Release", "Forms", "Backup",
            "Renewal", "Report", "Minutes left", "Incidents", "Tasks", "Cost/mo"]
    return ("<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width'>"
            "<title>Private agency operations</title><style>body{font:16px system-ui;margin:2rem;background:#f1f5f3;color:#17382c}"
            "table{border-collapse:collapse;background:white}th,td{padding:.65rem;border:1px solid #aab8af;text-align:left;vertical-align:top}"
            "th{background:#17382c;color:white}.wrap{overflow:auto}header{margin-bottom:2rem}</style>"
            f"<header><h1>Agency operations</h1><p>Private inventory · {data['active']} active clients · "
            f"${data['monthly_revenue_usd']}/month contracted plan revenue (not actual receipts)</p>"
            "<p>Registry snapshot; verify current evidence. Do not publish this file.</p></header><div class='wrap'><table><thead><tr>"
            + "".join("<th scope='col'>" + x + "</th>" for x in cols) + "</tr></thead><tbody>"
            + "".join(rows) + "</tbody></table></div></html>")


def markdown(data, synthetic=False):
    avail = data["sampled_availability_percent"]
    return f"""# Website care report — {data['client']}

{'**SYNTHETIC PRACTICE DATA — not a real customer report.**' if synthetic else '**Draft for agency review; do not send automatically.**'}

**Reporting period:** {data['period_utc']} (UTC monitoring calculation)

**Care plan:** {data['plan'].title()}

## Website health

- Sampled availability: {'Unavailable' if avail is None else str(avail) + '%'}
- Monitoring coverage: {data['monitor_coverage_percent']}% ({data['sampled_slots']} of {data['expected_full_month_slots']} expected 15-minute intervals)
- Current incident: {'Open — needs attention' if data['incident_open'] else 'No open incident in supplied state'}
- Estimate request delivery: {data['form_delivery']}
- Measured page performance: {data['performance']}
- Traffic and search performance: unavailable unless authorized evidence is added.

## Work and next steps

- Minor-content allowance: {data['minor_update_minutes']['included']} minutes; {data['minor_update_minutes']['used']} used; {data['minor_update_minutes']['remaining']} remaining; {data['minor_update_minutes']['overage']} beyond allowance.
- Maintenance: {data['maintenance']}. Attach actual technical checks, releases, incidents, backup inventory, TLS/domain status, SEO observations and approved changes before finalizing.
- Recommendations: confirm any monitoring gaps and unverified form delivery; agree proposed work with the client.

{data['note']}
"""


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry", required=True)
    commands = p.add_subparsers(dest="mode", required=True)
    commands.add_parser("dashboard")
    r = commands.add_parser("report")
    for arg in ("client", "state", "entries", "month"):
        r.add_argument(arg)
    r.add_argument("--synthetic", action="store_true")
    a = p.parse_args()
    registry = read(a.registry)
    if a.mode == "dashboard":
        print(dashboard(registry))
    else:
        print(markdown(report(select(registry, a.client), read(a.state), read(a.entries), a.month), a.synthetic))
