#!/usr/bin/env python3
"""Offline research package scaffolding and structural checks; not evidence verification."""
import argparse, csv, hashlib, json, shutil, sys, zipfile
from pathlib import Path
from urllib.parse import urlparse

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SCHEMA = json.loads((ASSETS / "package-schema.json").read_text())
STAGES = ["identity", "platforms", "reviews", "visuals", "competitors", "seo", "copy", "reuse", "sales", "qa"]
STATUSES = {"verified", "publicly claimed by the business", "reasonably inferred", "unverified", "requires owner confirmation", "unavailable"}
MEDIA = {".jpg", ".jpeg", ".png", ".webp", ".svg", ".gif", ".avif", ".heic", ".mp4", ".pdf"}

def required(mode):
    md = SCHEMA["markdown"] if mode == "full" else {p: SCHEMA["markdown"][p] for p in SCHEMA["preliminary"]}
    cs = SCHEMA["csv"] if mode == "full" else {p: SCHEMA["csv"][p] for p in ("SOURCE-MANIFEST.csv", "CLAIMS.csv", "02-online-presence/platform-profiles.csv", "05-photography/photo-manifest.csv")}
    return md, cs

def init(root, mode):
    if root.exists():
        raise ValueError("Workspace already exists; resume rather than overwrite.")
    root.mkdir(parents=True)
    md, cs = required(mode)
    for path, desc in md.items():
        f = root / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("# " + f.stem.replace("-", " ").title() + "\n\nTODO: " + desc + "\n", encoding="utf-8")
    for path, header in cs.items():
        f = root / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(header + "\n", encoding="utf-8")
    for path in SCHEMA["asset_dirs"]:
        (root / path).mkdir(parents=True, exist_ok=True)
    if mode == "full":
        shutil.copyfile(ASSETS / "BUILD-PROMPT.md", root / "11-development-handoff/BUILD-PROMPT.md")
    (root / "PROGRESS.json").write_text(json.dumps({"mode": mode, "stages": {s: {"status": "pending", "notes": ""} for s in STAGES}}, indent=2) + "\n")

def check(root):
    errors = []
    if not root.is_dir():
        return ["Missing workspace"]
    if any(p.is_symlink() for p in root.rglob("*")):
        return ["Symlinks forbidden"]
    try:
        state = json.loads((root / "PROGRESS.json").read_text())
        mode = state["mode"]
        if mode not in ("full", "preliminary"):
            return ["Invalid mode"]
        if set(state["stages"]) != set(STAGES):
            errors.append("Invalid stage keys")
        for stage, row in state["stages"].items():
            if row["status"] not in ("complete", "limited", "blocked", "not-applicable") or not row["notes"].strip():
                errors.append("Unresolved stage: " + stage)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return ["Invalid progress: " + str(exc)]
    md, cs = required(mode)
    for path in md:
        f = root / path
        if not f.is_file() or "TODO:" in f.read_text(encoding="utf-8") or not f.read_text(encoding="utf-8").strip():
            errors.append("Unfilled: " + path)
    if mode == "full":
        f = root / "11-development-handoff/BUILD-PROMPT.md"
        if not f.is_file() or f.read_text() == (ASSETS / "BUILD-PROMPT.md").read_text():
            errors.append("Company-specific BUILD-PROMPT missing")
    data = {}
    for path, header in cs.items():
        try:
            with (root / path).open(newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames != header.split(","):
                    errors.append("Header mismatch: " + path)
                rows = list(reader)
                if any(None in row or any(v is None for v in row.values()) for row in rows):
                    errors.append("Malformed row: " + path)
                data[path] = rows
        except OSError:
            errors.append("Missing: " + path)
    sources = {}
    for row in data.get("SOURCE-MANIFEST.csv", []):
        sid = row.get("source_id")
        if not sid or sid in sources or not row.get("accessed_on") or not row.get("access_status"):
            errors.append("Invalid or duplicate source: " + str(sid))
        parsed = urlparse(row.get("url") or "")
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            errors.append("Invalid source URL: " + str(sid))
        sources[sid] = row
    if not sources:
        errors.append("No source records")
    claims = set()
    for row in data.get("CLAIMS.csv", []):
        cid = row.get("claim_id")
        ids = [s.strip() for s in (row.get("source_ids") or "").split(";") if s.strip()]
        if not cid or cid in claims or row.get("status") not in STATUSES or not row.get("claim") or not row.get("reason"):
            errors.append("Invalid claim: " + str(cid))
        claims.add(cid)
        if any(s not in sources for s in ids) or (row.get("status") in ("verified", "publicly claimed by the business", "reasonably inferred") and not ids):
            errors.append("Missing claim evidence: " + str(cid))
    if not claims:
        errors.append("No claim records")
    allowed_media = set()
    for path, rows in data.items():
        if path in ("SOURCE-MANIFEST.csv", "CLAIMS.csv"):
            continue
        seen = set()
        for row in rows:
            sid = row.get("source_id")
            if (sid and sid not in sources) or (("review_id" in row or "asset_id" in row) and not sid):
                errors.append("Unknown source in " + path)
            key = row.get("asset_id") or row.get("review_id")
            if ("asset_id" in row or "review_id" in row) and (not key or key in seen):
                errors.append("Missing/duplicate row ID in " + path)
            seen.add(key)
            local = row.get("local_path")
            if local:
                f = root / local
                if Path(local).is_absolute() or not f.resolve().is_relative_to(root.resolve()) or not f.is_file() or row.get("rights_status") != "cleared" or not row.get("rights_evidence"):
                    errors.append("Unsafe/unapproved asset: " + local)
                    continue
                if hashlib.sha256(f.read_bytes()).hexdigest() != row.get("sha256"):
                    errors.append("Hash mismatch: " + local)
                allowed_media.add(f.resolve())
    for f in root.rglob("*"):
        if f.is_file() and f.suffix.lower() not in {".md", ".csv", ".json"} and f.resolve() not in allowed_media:
            errors.append("Unmanifested binary/other file: " + str(f.relative_to(root)))
        if f.is_file() and (f.name.startswith(".") or any(p.startswith(".") for p in f.relative_to(root).parts)):
            errors.append("Hidden file not allowed: " + str(f.relative_to(root)))
    return errors

def pack(root):
    errors = check(root)
    if errors:
        raise ValueError("; ".join(errors))
    dest = root.with_suffix(".zip") if not root.suffix else root.parent / (root.name + ".zip")
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob("*")):
            if f.is_file():
                z.write(f, str(Path(root.name) / f.relative_to(root)))
            elif f.is_dir() and not any(f.iterdir()):
                z.write(f, str(Path(root.name) / f.relative_to(root)) + "/")
    with zipfile.ZipFile(dest) as z:
        if z.testzip() is not None:
            raise ValueError("ZIP integrity failure")
        count = sum(not entry.is_dir() for entry in z.infolist())
    return dest, count

def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["init", "check", "zip"])
    p.add_argument("workspace", type=Path)
    p.add_argument("--mode", choices=["full", "preliminary"], default="full")
    args = p.parse_args()
    try:
        if args.action == "init":
            init(args.workspace, args.mode)
        elif args.action == "check":
            errors = check(args.workspace)
            print("\n".join(errors) if errors else "Structural checks passed; human evidence QA still required.")
            return bool(errors)
        else:
            print(pack(args.workspace))
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
