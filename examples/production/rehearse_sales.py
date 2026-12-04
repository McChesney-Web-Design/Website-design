"""Render and verify sales artifacts for an exact fictional loopback build."""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from operations.stage_outreach import DraftLinks, check as check_outreach
from scripts import project_completion, project_workflow as project, sales_kit

ROOT = Path(__file__).resolve().parents[2]
RENDERER = ".agents/skills/website-reveal-outreach/scripts/reveal.py"
TEMPLATE = "docs/sales/master-prospect-outreach-email.md"
VIEWPORTS = {(1440, 900): "desktop", (390, 844): "mobile"}
FIXTURE_GATES = ("recipient_verified", "demo_share_approved", "signed_out_demo_verified", "assets_cleared",
                 "claims_reviewed", "commercial_email_reviewed", "banner_image_verified")


def write(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def preview_plan(preview, temp):
    snapshot = Path(temp) / "provider-fixture.json"
    simulated = dict(github_namespace="fictional-agency", github_free=True, github_zero_spend_verified=True,
                     workers_free=True, access_free=True, cloudflare_zero_spend_verified=True,
                     agency_namespace_authorized=True, inventory_complete=True, repos=[], workers=[],
                     workers_count=1, build_minutes_remaining=50, access_seats_remaining=10)
    write(snapshot, simulated)
    command = [sys.executable, str(ROOT / "operations/provision.py"), "--preview-identity", preview,
               "--snapshot", str(snapshot)]
    plan = json.loads(subprocess.run(command, check=True, capture_output=True, text=True, timeout=20).stdout)
    if (plan["mode"] != "dry-run" or not plan["private"] or plan["worker_action"] != "create-closed-placeholder"
            or plan["workers_dev"] or plan["preview_urls"] or plan["routes"] or plan["content_deploy"]):
        raise ValueError("Preview dry-run must leave the Worker closed and content undeployed")
    write(snapshot, {**simulated, "cloudflare_zero_spend_verified": False})
    blocked = subprocess.run(command, capture_output=True, text=True, timeout=20)
    if blocked.returncode != 2 or "Provisioning blocked or unverified" not in blocked.stderr:
        raise ValueError("Preview dry-run must stop without verified zero spend")
    return {**plan, "provider_inputs_simulated": True, "zero_spend_block_exercised": True}


def run(workspace, library, build, browser, anonymous):
    state = project.read(workspace)
    identity = state["project"]
    if identity["purpose"] != "fictional" or state["scope"].get("preview_opt_out") is not True:
        raise ValueError("Sales rehearsal requires a fictional project that opted out of hosted preview")
    if (build["target"] != "offline-review" or build["project_id"] != identity["id"] or build["package"] != state["scope"]["package"]
            or build["artifact_sha256"] != project.hash_artifact(workspace, build["artifact"])):
        raise ValueError("Sales rehearsal must use the exact reviewed build")
    if not browser.get("passed") or anonymous.get("mode") != "fictional-loopback" or not anonymous.get("verified"):
        raise ValueError("Sales rehearsal requires passing local browser checks and captures")
    if anonymous["homepage_sha256"] != project.hash_file(project.within(workspace, build["artifact"] + "/index.html")):
        raise ValueError("Browser proof belongs to a different homepage")
    captures = {}
    for row in anonymous["screenshots"]:
        view = VIEWPORTS[(row["width"], row["height"])]
        file = project.within(workspace, "share-fixture/" + row["file"])
        if view in captures or file.parent != workspace / "share-fixture" or project.hash_file(file) != row["sha256"]:
            raise ValueError("Use the exact hashed desktop and mobile captures")
        captures[view] = {"file": file, "viewport": f'{row["width"]}x{row["height"]}', "sha256": row["sha256"]}
    if set(captures) != set(VIEWPORTS.values()):
        raise ValueError("Both desktop and mobile captures are required")

    out = workspace / "sales-rehearsal"
    out.mkdir()
    preview = f'https://{identity["id"]}.invalid/'
    image_url = preview + "banner-email.png"
    release = build["artifact_sha256"]
    company = "Fictional rehearsal · " + identity["name"]
    evidence = json.loads((ROOT / "templates/sales-evidence.json").read_text(encoding="utf-8"))
    evidence.update(business=company, project_kind="new", original_url="", preview_url=preview,
                    release=release, package=build["package"], reviewed_on=state["sources"][0]["reviewed_on"],
                    contact="Agency rehearsal", approvals=["Fictional local brief. Publishing and contact are disabled."],
                    readiness={"internal": "pass", "presentation": "blocked", "agreement": "blocked", "launch": "blocked"})
    evidence["captures"] = [{**row, "file": row["file"].relative_to(workspace).as_posix(),
                             "release": release, "preview_url": preview} for row in captures.values()]
    packet = workspace / "sales-rehearsal-input.json"
    write(packet, evidence)
    sales_kit.render(packet, out / "packet")

    renderer = project.within(library, RENDERER)
    template = project.within(library, TEMPLATE)
    config = {"company": company, "preview_url": preview, "capture_kind": "exact-local-build",
              **{key: str(row["file"]) for key, row in captures.items()}}
    draft_dir = out / "simulated-email"
    with TemporaryDirectory(dir=out) as temp:
        input_file = Path(temp) / "renderer.json"
        write(input_file, config)
        subprocess.run([sys.executable, str(renderer), "render", str(input_file), str(out / "banner")],
                       check=True, timeout=40)
        command = [sys.executable, str(renderer), "email", str(input_file), str(draft_dir), "--template", str(template)]
        denied = subprocess.run(command, capture_output=True, text=True, timeout=40)
        if denied.returncode == 0 or "Email blocked: missing review/verification gate" not in denied.stderr or draft_dir.exists():
            raise ValueError("Local captures must be refused as real email evidence")
        # Exercise formatting with synthetic positive flags. Never retain these flags
        # or supply them to the actual project, outreach stage or provider.
        write(input_file, {**config, **dict.fromkeys(FIXTURE_GATES, True), "capture_kind": "verified-live",
                           "banner_image_url": image_url, "recipient": "rehearsal@example.invalid",
                           "greeting": "Hello fictional rehearsal team,", "specific_detail": "your fictional project exercise",
                           "sender_mailing_address": "Fictional rehearsal address", "opt_out": "Fictional email fixture.",
                           "subject": "[FICTIONAL REHEARSAL] Website preview"})
        subprocess.run(command, check=True, timeout=40)
        write(out / "preview-dry-run.json", preview_plan(preview, temp))

    banner = json.loads((out / "banner/banner-manifest.json").read_text(encoding="utf-8"))
    if (banner["capture_kind"] != "exact-local-build" or banner["target_url"] != preview or not banner["alt"]
            or any(banner["screenshots"][view]["sha256"] != row["sha256"] for view, row in captures.items())
            or any(banner["outputs"][name]["sha256"] != project.hash_file(out / "banner" / name)
                   for name in ("banner.png", "banner-email.png"))):
        raise ValueError("Banner output does not match the reviewed captures and target")
    draft = draft_dir / "gmail-draft.json"
    rendered = json.loads(draft.read_text(encoding="utf-8"))
    links = DraftLinks()
    links.feed(rendered["html_body"])
    if (rendered["to"] != "rehearsal@example.invalid" or preview not in rendered["body"] or preview not in links.text_links
            or len(links.images) != 1 or links.images[0][:2] != (preview, image_url) or not links.images[0][2]):
        raise ValueError("Fixture draft lacks the clickable banner, alternative text or plain link")
    browser_check = subprocess.run(["node", str(ROOT / "examples/production/verify-sales-browser.mjs"), str(out), preview],
                                   check=True, stdout=subprocess.PIPE, text=True, timeout=40)
    screenshots = json.loads(browser_check.stdout)
    requested = {**state, "scope": {**state["scope"], "outreach_requested": True}}
    try:
        check_outreach(workspace, requested, draft.relative_to(workspace).as_posix(), {})
    except ValueError as error:
        if "Current signed-out customer-share evidence is required" not in str(error):
            raise
    else:
        raise ValueError("Fictional email must be blocked by the real outreach gate")
    owner = project_completion.report(workspace, requested)
    if owner["customer_share_url"] is not None or owner["sales_ready"] or owner["outreach"]["status"] != "blocked":
        raise ValueError("Owner report must preserve the live release and draft blocks")
    write(out / "owner-report.json", owner)
    (out / "owner-report.md").write_text(project_completion.markdown(owner), encoding="utf-8")
    evidence_paths = ("packet/manifest.json", "banner/banner-manifest.json", "simulated-email/gmail-draft.json",
                      "preview-dry-run.json", "owner-report.json", "owner-report.md", *screenshots)
    return {"mode": "fictional-offline", "build_sha256": release,
            "artifacts": {name: project.hash_file(out / name) for name in evidence_paths},
            "live_outreach_blocked": True, "customer_share_url": None}
