"""Local end-to-end practice: build, immutable backup, changed content, failed QA, restore."""
from pathlib import Path
import datetime as dt
import json
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "operations"))
import ops
import static_qa

practice = Path(__file__).parent
client = ops.select(ops.read(ROOT / "templates/operations/client-registry.example.json"), "fictional-practice")
with tempfile.TemporaryDirectory() as temporary:
    temp = Path(temporary)
    repo = temp / "private-local-repo"
    repo.mkdir()
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()
    git("init","-q","--initial-branch=main")
    git("config","user.name","Fictional Practice")
    git("config","user.email","practice@example.com")
    git("remote","add","origin","https://github.com/example-owner/fictional-practice.git")
    (repo / ".gitignore").write_text("dist/\n")
    source = repo / "site"
    shutil.copytree(practice / "site", source)
    git("add","."); git("commit","-qm","Initial synthetic release")
    first_commit = git("rev-parse","HEAD")
    build = repo / "dist"
    shutil.copytree(source, build)
    assert not static_qa.check(build)
    plan = ops.deploy_plan(client,repo,build,first_commit)
    destination = temp / "known-good"
    ops.backup(build, destination, plan)
    git("switch","-qc","practice-hours")
    homepage = source / "index.html"
    homepage.write_text(homepage.read_text().replace("9 am–5 pm","8 am–4 pm"))
    git("add","site"); git("commit","-qm","Approved fictional hours update")
    update_commit = git("rev-parse","HEAD")
    shutil.copytree(source,build,dirs_exist_ok=True)
    assert not static_qa.check(build)
    assert ops.digest(ops.tree_manifest(build)) != plan["build_sha256"]
    update_plan = ops.deploy_plan(client,repo,build,update_commit)
    assert update_plan["commit"] != plan["commit"]
    homepage.write_text(homepage.read_text().replace('href="/contact/"','href="/broken/"'))
    shutil.copytree(source,build,dirs_exist_ok=True)
    assert static_qa.check(build)
    ops.verify_backup(destination, ops.target(client))
    restored = temp / "restored"
    shutil.copytree(destination / "files", restored)
    assert not static_qa.check(restored)
    assert ops.digest(ops.tree_manifest(restored)) == plan["build_sha256"]
    state = {}
    events = []
    for i, ok in enumerate([True, False, False, False, True]):
        state = ops.monitor_record(client,state,{"client":client["id"],"at":f"2026-11-01T0{i}:00:00+00:00","ok":ok})
        if state["event"]:
            events.append(state["event"])
    assert events == ["incident-open","incident-recovered"]
    report = ops.report(client,state,[{"client":client["id"],"category":"minor-content","date":"2026-11-01","minutes":15}],"2026-11")
    dns = ops.dns_plan(client,ops.read(practice / "dns-before.json"),ops.read(practice / "dns-after.json"))
    print(json.dumps({"fictional":True,"local_git_repository":True,"exact_commit_plan":True,"local_build":True,"updated_hours":True,"failed_build_blocked":True,
                      "restoration_hash_matches":True,"mock_events":events,"dns_records_preserved":dns["unchanged_records"],
                      "report":report,"live_deployment":False},indent=2))
