"""Save one practice lane and shut down only its own manager. Preview by default."""

import argparse
import hashlib
import http.client
import json
import re
import zipfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lane", choices=[f"test{i}" for i in range(101, 107)])
    parser.add_argument("run_id")
    parser.add_argument("--save-and-stop", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch("[a-zA-Z0-9_-]+", args.run_id):
        raise SystemExit("Unexpected run ID")
    root = Path(__file__).resolve().parent
    lane = root / "lanes" / args.lane
    dest = lane / "runs" / args.run_id
    if dest.resolve() != dest or list((lane / "runs").iterdir()) != [dest]:
        raise SystemExit("Expected one local run with this ID")

    def check(run):
        if (
            run["id"] != args.run_id
            or run["benchmark"]["id"] != "rocket-" + args.lane
            or not run.get("practice_sha256")
        ):
            raise SystemExit("Run identity mismatch")
        return run["state"]

    state = check(json.loads((dest / "run.json").read_bytes()))
    print(args.lane, args.run_id, state)
    if not args.save_and_stop:
        return

    def request(path, post=False):
        conn = http.client.HTTPConnection(
            "127.0.0.1", 38450 + 10 * int(args.lane[4:]), timeout=150
        )
        try:
            conn.request(
                "POST" if post else "GET",
                path,
                b"{}" if post else None,
                {
                    "X-Race-Operator": (lane / "operator").read_text().strip(),
                    "Content-Type": "application/json",
                },
            )
            reply = conn.getresponse()
            if reply.status not in (200, 202):
                raise SystemExit("Manager rejected request. Inspect local evidence.")
            return json.loads(reply.read())
        finally:
            conn.close()

    runs = request("/api/runs")["runs"]
    if len(runs) != 1 or check(runs[0]) != state:
        raise SystemExit("Manager status changed")
    if state in ("preparing", "launching", "saving"):
        raise SystemExit("Wait for loading or saving to finish")
    if state == "running":
        request("/api/runs/" + args.run_id + "/stop", True)
    final = json.loads((dest / "run.json").read_bytes())
    if check(final) not in {
        "stopped",
        "completed",
        "failed",
        "timed_out",
        "interrupted",
    }:
        raise SystemExit("Waiting for a terminal state. Manager kept open.")
    fingerprint = final["checkpoint"]["sha256"]
    for file in (
        dest / "final.zip",
        dest / "segments" / f"{len(final['segments']):03d}" / "checkpoint.zip",
    ):
        if hashlib.sha256(file.read_bytes()).hexdigest() != fingerprint:
            raise SystemExit("Checkpoint mismatch")
        with zipfile.ZipFile(file) as z:
            if not z.namelist() or z.testzip():
                raise SystemExit("Invalid ZIP")
    if request("/api/server/status").get("running") is not False:
        raise SystemExit("Game still active")
    if request("/api/manager/stop", True).get("shutting_down") is not True:
        raise SystemExit("No shutdown confirmation")
    print("Verified final save", fingerprint, "and requested manager shutdown.")


if __name__ == "__main__":
    main()
