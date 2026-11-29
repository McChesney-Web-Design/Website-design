#!/usr/bin/env python3
"""Optional private, explicitly scheduled batch checker. No outbound alerts by itself."""
import argparse
import concurrent.futures
import json
from pathlib import Path
from ops import check, validate, read, write, monitor_record


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry", required=True)
    p.add_argument("--state-dir", required=True)
    p.add_argument("--execute", action="store_true", help="perform ordinary HTTPS checks of authorized active clients")
    a = p.parse_args()
    clients = [c for c in validate(read(a.registry)) if c["status"] == "active" and c["plan"] != "none"]
    if not a.execute:
        print(json.dumps({"mode":"dry-run","clients":[c["id"] for c in clients],"checks":sum(len(c["paths"]) for c in clients)}))
        return
    folder = Path(a.state_dir)
    folder.mkdir(parents=True, exist_ok=True)
    # Use a single private scheduler, never concurrent/overlapping batches.
    lock = folder / ".batch-lock"
    lock.mkdir()
    try:
        results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            for client, sample in zip(clients, executor.map(check, clients)):
                dest = folder / (client["id"] + ".json")
                state = monitor_record(client, read(dest) if dest.exists() else {}, sample)
                write(dest, state)
                results.append({"client":client["id"],"ok":sample["ok"],"event":state["event"],"checks":sample["checks"]})
        write(folder / "last-checks.json", results)
        print(json.dumps({"results":results},indent=2))
    finally:
        lock.rmdir()


if __name__ == "__main__":
    main()
