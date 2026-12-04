#!/usr/bin/env python3
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
OWNED_SKILLS = {
    "reverse-engineer-business-website", "redesign-website", "website-agency", "find-website-prospects",
    "score-website-opportunity", "build-website-demo", "prepare-website-proposal", "onboard-website-client",
    "launch-client-website", "maintain-client-website", "website-operations", "inspect-client-infrastructure",
    "migrate-managed-website", "deploy-managed-website", "configure-managed-forms", "operate-managed-website",
    "manage-client-portfolio", "agency-continuous-improvement", "project-transformation-showcase", "business-discovery-and-website-research"
}


def ensure_separate_imports(sources):
    imported = [skill for src in sources for skill in src["skills"]]
    overlap = OWNED_SKILLS.intersection(imported)
    if overlap or len(imported) != len(set(imported)):
        raise ValueError(f"Conflicting skill import; agency-owned intersection: {sorted(overlap)}")
    return imported


def main():
    sources = json.loads((ROOT / "sources.json").read_text())["sources"]
    try:
        expected = sorted(OWNED_SKILLS) + ensure_separate_imports(sources)
    except ValueError as exc:
        print(exc)
        return 1
    missing, invalid = [], []
    for name in expected:
        path = ROOT / ".agents" / "skills" / name / "SKILL.md"
        if not path.is_file():
            missing.append(name)
        elif not path.read_text(encoding="utf-8").lstrip().startswith("---"):
            invalid.append(name)
    print(f"Present: {len(expected)-len(missing)}/{len(expected)}; missing: {missing}; invalid front matter: {invalid}")
    return int(bool(missing or invalid))


if __name__ == "__main__":
    sys.exit(main())
