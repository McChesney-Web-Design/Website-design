#!/usr/bin/env python3
"""Offline, fail-closed consistency check for observed release evidence."""
import argparse
import json
import re
from pathlib import Path

SHA = re.compile(r"[0-9a-f]{40}")
TARGET = ("repository", "branch", "worker", "url")


def errors(data, phase):
    if not isinstance(data, dict):
        return ["observation must be an object"]
    problems = []
    expected, observed = data.get("expected"), data.get("observed")
    if not isinstance(expected, dict) or not isinstance(observed, dict):
        problems.append("missing target observations")
    else:
        for key in TARGET:
            val = expected.get(key)
            if not isinstance(val, str) or not val.strip() or val != observed.get(key):
                problems.append("target mismatch: " + key)
    def check_sha(key):
        val = data.get(key)
        if not isinstance(val, str) or not SHA.fullmatch(val):
            problems.append("missing or invalid " + key)
    def require(key):
        if data.get(key) is not True:
            problems.append("not verified: " + key)
    for key in ("baseline_sha", "remote_head_sha", "candidate_sha", "tested_sha"):
        check_sha(key)
    if data.get("baseline_sha") != data.get("remote_head_sha"):
        problems.append("deployment branch moved; reconcile and retest")
    if data.get("candidate_sha") != data.get("tested_sha"):
        problems.append("candidate QA is stale")
    for key in ("approval_granted", "preservation_passed", "qa_passed", "ancestry_verified"):
        require(key)
    if phase == "post":
        for key in ("intended_release_sha", "active_sha"):
            check_sha(key)
        if data.get("intended_release_sha") != data.get("active_sha"):
            problems.append("active deployment differs from intended release")
        if data.get("intended_release_sha") != data.get("tested_sha"):
            problems.append("active release not bound to tested commit")
        if not isinstance(data.get("active_version"), str) or not data["active_version"].strip():
            problems.append("missing active version")
        if data.get("build_status") != "ready":
            problems.append("build is not ready")
        if data.get("active_traffic_percent") != 100:
            problems.append("release not receiving all traffic")
        for key in ("live_qa_passed", "access_passed", "indexing_passed"):
            require(key)
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["pre", "post"])
    parser.add_argument("observation", type=Path)
    args = parser.parse_args()
    try:
        issues = errors(json.loads(args.observation.read_text()), args.phase)
    except (OSError, ValueError) as exc:
        issues = [str(exc)]
    print(json.dumps({"status": "blocked" if issues else "pass", "errors": issues}))
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
