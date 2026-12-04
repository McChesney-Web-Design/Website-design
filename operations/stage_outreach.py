#!/usr/bin/env python3
"""Validate a private, ready-for-review draft artifact against exact customer-share proof."""

import argparse
import re
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from operations import ops
from operations.customer_share import recorded_share
from scripts import project_workflow as project

EMAIL = re.compile(r"[^\s@,<>]+@[^\s@,<>]+\.[^\s@,<>]+\Z")
PNG = b"\x89PNG\r\n\x1a\n"


class DraftLinks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.active_anchor = None
        self.text_links = set()
        self.images = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag in {"form", "input", "script", "iframe", "object", "link"} or any(
                key.startswith("on") for key in values):
            raise ValueError("Unsupported active markup in outreach draft")
        if tag == "a":
            self.active_anchor = values.get("href", "")
            if not project.https_url(self.active_anchor) and not self.active_anchor.startswith("mailto:"):
                raise ValueError("Review unsupported draft links")
        if tag == "img":
            self.images.append((self.active_anchor, values.get("src", ""), values.get("alt", "")))

    def handle_data(self, value):
        if self.active_anchor and value.strip():
            self.text_links.add(self.active_anchor)

    def handle_endtag(self, tag):
        if tag == "a":
            self.active_anchor = None


def check(workspace, state, draft_path, review):
    issues = project.issue_list(state)
    if issues:
        raise ValueError("; ".join(issues))
    if state["scope"].get("outreach_requested") is not True:
        raise ValueError("Record the explicit request to prepare outreach")
    release = recorded_share(workspace, state)
    if not release:
        raise ValueError("Current signed-out customer-share evidence is required")
    if any(review.get(key) != release[key] for key in ("commit", "url", "deployment_id")):
        raise ValueError("Draft review does not match the exact signed-out release")
    if not review.get("review_reference") or any(review.get(key) is not True for key in
            ("recipient_verified", "claims_reviewed", "sender_and_opt_out_reviewed")):
        raise ValueError("Review recipient, personalized claims, sender details and opt-out")
    fact = next((row for row in state["facts"] if row.get("id") == review.get("recipient_fact")), {})
    if fact.get("status") != "verified" or fact.get("field") not in {"email", "contact.email"} or not fact.get("source_ids"):
        raise ValueError("A source-linked, verified recipient fact is required")
    kind = review.get("message_kind", "initial")
    if kind not in {"initial", "follow-up"}:
        raise ValueError("Select initial outreach or follow-up")
    if kind == "follow-up":
        conversation = next((row for row in state["facts"] if row.get("id") == review.get("conversation_fact")), {})
        if (conversation.get("field") != "outreach.conversation" or conversation.get("status") != "verified"
                or not conversation.get("source_ids") or not conversation.get("value")):
            raise ValueError("Follow-up requires a verified record of the actual prior conversation")
    draft_file = project.within(workspace, draft_path)
    row = ops.read(draft_file)
    if set(row) != {"to", "subject", "body", "html_body"} or any(
            not isinstance(value, str) or not value.strip() for value in row.values()):
        raise ValueError("Expected one draft artifact with to, subject, plain text and HTML")
    if not EMAIL.fullmatch(row["to"]) or row["to"].casefold() != str(fact.get("value", "")).casefold():
        raise ValueError("Draft recipient differs from the verified recipient")
    if any(char in row["subject"] for char in "\r\n") or re.search(
            r"\[(?:INSERT|Owner's Name|specific detail)", row["body"] + row["html_body"], re.I):
        raise ValueError("Draft contains an invalid header or unresolved personalization")
    urls = DraftLinks()
    urls.feed(row["html_body"])
    if release["url"] not in urls.text_links or release["url"] not in row["body"]:
        raise ValueError("Both HTML and plain text must include the exact verified preview link")
    result = {"commit": release["commit"], "url": release["url"], "status": "prepared for handoff",
              "draft_artifact": draft_path, "draft_sha256": project.hash_file(draft_file),
              "recipient_and_claims_reviewed": True, "review_reference": review["review_reference"],
              "banner_mode": "plain-link", "message_kind": kind, "reviewed_at": datetime.now(timezone.utc).isoformat()}
    if not urls.images:
        if review.get("plain_link_fallback") is not True:
            raise ValueError("Explicitly select the plain-link fallback when the banner cannot be verified")
    else:
        if len(urls.images) != 1:
            raise ValueError("Expected only the single approved clickable banner")
        href, src, alt = urls.images[0]
        banner = review.get("banner", {})
        image_origin = urlsplit(src)
        if (href != release["url"] or not alt.strip() or not project.https_url(src)
                or image_origin.netloc != urlsplit(release["url"]).netloc or image_origin.query or image_origin.fragment
                or not image_origin.path.lower().endswith(".png") or banner.get("https_url") != src):
            raise ValueError("Banner must link to the exact site and use the approved stable PNG with alt text")
        image = project.within(workspace, banner["local_artifact"])
        digest = project.hash_file(image)
        with image.open("rb") as content:
            if content.read(8) != PNG:
                raise ValueError("Banner artifact is not a PNG")
        if (banner.get("returned_http_status") != 200 or banner.get("content_type") != "image/png"
                or banner.get("signed_out") is not True or banner.get("observed_sha256") != digest
                or not banner.get("observation_reference")):
            raise ValueError("Verify anonymously served banner MIME and exact bytes before using it")
        result.update(banner_mode="verified-banner", banner_artifact=banner["local_artifact"], banner_sha256=digest)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--draft", required=True, help="Private workspace-relative canonical renderer output")
    parser.add_argument("--review", required=True, help="Private workspace-relative review JSON")
    parser.add_argument("--record", action="store_true", help="Attach local handoff proof to project state")
    args = parser.parse_args()
    try:
        workspace = project.private_workspace(args.workspace)
        state = project.read(workspace)
        result = check(workspace, state, args.draft, ops.read(project.within(workspace, args.review)))
        if args.record:
            previous = state.get("customer_outreach", {})
            if previous.get("gmail_url") and previous.get("draft_sha256") != result["draft_sha256"]:
                raise ValueError("An existing Gmail draft needs reconciliation before changing local handoff proof")
            if previous.get("draft_sha256") == result["draft_sha256"]:
                result.update({key: previous[key] for key in ("gmail_url", "gmail_render_verified") if key in previous})
            state["customer_outreach"] = result
            project.save(workspace, state)
        print(ops.digest(result), result["status"], result["banner_mode"])
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"Outreach handoff blocked: {error}\n")


if __name__ == "__main__":
    main()
