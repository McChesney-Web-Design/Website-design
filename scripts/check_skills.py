#!/usr/bin/env python3
import json, pathlib, sys
root=pathlib.Path(__file__).resolve().parents[1]
expected=["reverse-engineer-business-website","redesign-website","website-agency","find-website-prospects","score-website-opportunity","build-website-demo","prepare-website-proposal","onboard-website-client","launch-client-website","maintain-client-website"]
for src in json.loads((root/"sources.json").read_text())["sources"]: expected.extend(src["skills"])
missing=[]; invalid=[]
for name in expected:
    path=root/".agents"/"skills"/name/"SKILL.md"
    if not path.is_file(): missing.append(name)
    elif not path.read_text(encoding="utf-8").lstrip().startswith("---"): invalid.append(name)
print(f"Present: {len(expected)-len(missing)}/{len(expected)}; missing: {missing}; invalid front matter: {invalid}")
sys.exit(bool(missing or invalid))
