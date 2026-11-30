#!/usr/bin/env python3
"""Hydrate pinned, selected text/code skill directories from GitHub without executing upstream code."""
import argparse, io, json, pathlib, shutil, tarfile, tempfile, urllib.request, subprocess
try:
    from .check_skills import ensure_separate_imports
except ImportError:
    from check_skills import ensure_separate_imports
ROOT = pathlib.Path(__file__).resolve().parents[1]
def safe_relative(name):
    p = pathlib.PurePosixPath(name)
    return bool(p.parts) and not p.is_absolute() and ".." not in p.parts
def sparse_import(src):
    """Fetch only selected directories at an immutable revision; never run upstream hooks."""
    with tempfile.TemporaryDirectory() as tmp:
        stage=pathlib.Path(tmp)
        def git(*args):
            subprocess.run(["git","-c","core.hooksPath=/dev/null",*args],cwd=stage,check=True)
        git("init","-q")
        git("remote","add","origin",f"https://github.com/{src['repo']}.git")
        git("sparse-checkout","init","--cone")
        git("sparse-checkout","set",*[src["root"]+"/"+n for n in src["skills"]])
        git("fetch","--depth=1","--filter=blob:none","origin",src["ref"])
        git("checkout","--detach","FETCH_HEAD")
        actual=subprocess.check_output(["git","rev-parse","HEAD"],cwd=stage,text=True).strip()
        if actual!=src["ref"]: raise ValueError("Unexpected revision")
        for skill in src["skills"]:
            p=stage/src["root"]/skill
            if not (p/"SKILL.md").is_file(): raise ValueError(f"Missing {skill}")
            if src.get("mode")=="individual-license" and not any(p.glob("LICENSE*")): raise ValueError(f"No individual license: {skill}")
            if any(f.is_symlink() for f in p.rglob("*")): raise ValueError(f"Symlink in {skill}")
        for skill in src["skills"]:
            p=stage/src["root"]/skill
            target=ROOT/".agents"/"skills"/skill
            if target.exists(): shutil.rmtree(target)
            shutil.copytree(p,target)
        notices=ROOT/"licenses"/src["repo"].replace("/","__")
        notices.mkdir(parents=True,exist_ok=True)
        for name in ("LICENSE","LICENSE.txt","NOTICE","NOTICE.md","SOURCES.md"):
            p=stage/name
            if p.is_file() and not p.is_symlink(): shutil.copy2(p,notices/name)
    print(f"Imported {len(src['skills'])} pinned skills from {src['repo']}")
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", action="append", help="owner/repo to import; repeatable")
    args = ap.parse_args()
    sources = json.loads((ROOT/"sources.json").read_text())["sources"]
    ensure_separate_imports(sources)
    for src in sources:
        repo, ref = src["repo"], src["ref"]
        if args.source and repo not in args.source: continue
        if src.get("transport")=="sparse":
            sparse_import(src)
            continue
        url = f"https://codeload.github.com/{repo}/tar.gz/{ref}"
        print(f"Fetching {repo}@{ref}")
        with urllib.request.urlopen(url, timeout=90) as response:
            data = response.read(100_000_001)
        if len(data)>100_000_000: raise ValueError("Archive too large")
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar, tempfile.TemporaryDirectory() as tmp:
            stage = pathlib.Path(tmp)
            for m in tar:
                parts = pathlib.PurePosixPath(m.name).parts
                if not safe_relative(m.name) or len(parts)<2 or not m.isfile(): continue
                rel = "/".join(parts[1:])
                name = pathlib.PurePosixPath(rel).name
                if rel in ("LICENSE","LICENSE.txt","NOTICE","SOURCES.md"):
                    dest = stage/"notices"/name
                elif src.get("mode")=="builder":
                    if not (rel=="SKILL.md" or rel.startswith(("references/","assets/presets/","assets/templates/","scripts/audit_static_site.py","examples/"))): continue
                    dest = stage/"skills"/"business-website"/rel
                else:
                    prefix = src["root"]+"/"
                    if not rel.startswith(prefix): continue
                    rest = rel[len(prefix):]
                    if rest.split("/")[0] not in src["skills"]: continue
                    dest = stage/"skills"/rest
                # No executable installation hooks; copied scripts are for review only.
                if m.size>10_000_000: raise ValueError(f"File too large: {rel}")
                dest.parent.mkdir(parents=True,exist_ok=True)
                with tar.extractfile(m) as f, dest.open("wb") as out: shutil.copyfileobj(f,out)
            for skill in src["skills"]:
                p=stage/"skills"/skill
                if not (p/"SKILL.md").is_file(): raise ValueError(f"Missing {repo}/{skill}")
                if src.get("mode")=="individual-license" and not any(p.glob("LICENSE*")): raise ValueError(f"No individual license: {skill}")
                target=ROOT/".agents"/"skills"/skill
                if target.exists(): shutil.rmtree(target)
                shutil.copytree(p,target)
            notices=stage/"notices"
            if notices.exists(): shutil.copytree(notices,ROOT/"licenses"/repo.replace("/","__"),dirs_exist_ok=True)
        print(f"Imported {len(src['skills'])} skills")
if __name__=="__main__": main()
