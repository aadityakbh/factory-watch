"""Retrieve matched, public action receipts for the first blue research on practice 4dd7cda8.

Run offline on a copy of the public run directory. Outputs a compact checkpoint
with original receipt IDs and sample indices, never a launch verdict.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "game/runner"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "agent"))
from science_row import BLUE, layout
from sustain import _center, _xy


def need(ok, why):
    if not ok:
        raise ValueError(why)


def inspect(folder):
    meta = json.loads((folder / "run.json").read_bytes())
    need(
        meta["id"] == "2026-12-21_21-01-52_PST-4dd7cda8",
        "expected the original eight-lab attempt",
    )
    measures = []
    with open(folder / "telemetry.jsonl") as stream:
        for no, line in enumerate(stream, 1):
            row = json.loads(line)
            need(
                row["speed"] == 1
                and row["cheat_mode"] is False
                and row["paused"] is False,
                "unexpected sampled rules",
            )
            if not measures and row["consumption"].get(BLUE, 0) == 0:
                continue
            since = measures[-1]["game_ticks"] if measures else 0
            need(row["game_ticks"] > since, "sample order")
            measures.append(dict(row, line=no))
            if row["research"].get("advanced-oil-processing"):
                break
    start, finish = measures[0], measures[-1]
    need(
        finish["research"].get("advanced-oil-processing")
        and not start["research"].get("advanced-oil-processing"),
        "missing unlock",
    )
    need(all(r["production"]["lab"] == 8 for r in measures), "lab count changed")
    need(
        finish["production"]["science"] - start["production"]["science"] == 75,
        "unexpected research gain",
    )
    need(
        all(r["research"].get("advanced-material-processing") for r in measures),
        "unexpected technology",
    )
    cols = layout((-12, -25), 8)
    sites = {
        (e["name"], _xy(e["anchor"]), e["direction"]): e
        for n, col in enumerate(cols)
        for e in (col if n >= 3 else col[2:])
    }
    seen = defaultdict(list)
    hits = set()
    receipts = []
    with open(folder / "jobs.jsonl") as stream:
        for no, line in enumerate(stream, 1):
            job = json.loads(line)
            if job["at"] > finish["observed_at"]:
                break
            if job["phase"] != "finished" or job["status"] != "completed":
                continue
            if job["action"] == "build" and job["at"] <= start["observed_at"]:
                accepted = []
                for slot, r in enumerate(job["results"]):
                    if not r.get("ok"):
                        continue
                    k = (r["name"], _xy(r["requested_anchor"]), r["direction"])
                    if (
                        k in sites
                        and r["actual_center"] == _center(sites[k])
                        and r["placed_with_item"] == k[0]
                    ):
                        hits.add(k)
                        accepted.append((slot, k))
                if accepted:
                    receipts.append(dict(line=no, id=job["job_id"], build=accepted))
            if job["action"] == "insert" and job["payload"].get("item") == BLUE:
                (r,) = job["results"]
                need(
                    r["ok"]
                    and r["entity"] == "lab"
                    and r["removed"] == r["inserted"] == job["payload"]["count"],
                    "check blue transfer",
                )
                xy = _xy(job["payload"]["entity"])
                seen[xy].append(r["inserted"])
                receipts.append(
                    dict(line=no, id=job["job_id"], delivered=r["inserted"], to=xy)
                )
    need(len(hits) == len(sites) == 50, "placement check")
    need(
        seen == {_xy(col[4]["anchor"]): [4, 2, 4, 4] for col in cols},
        "delivery mismatch",
    )

    def frame(r):
        return {
            **{
                k: r[k]
                for k in ("line", "game_ticks", "practice_wall_seconds", "observed_at")
            },
            "science": r["production"]["science"],
            "blue_used": r["consumption"][BLUE],
            "advanced_oil": bool(r["research"].get("advanced-oil-processing")),
        }

    return dict(
        attempt=meta["id"],
        practice_only=True,
        interval="First blue consumption sample to first Advanced Oil Processing unlock sample",
        start=frame(start),
        end=frame(finish),
        game_seconds=(finish["game_ticks"] - start["game_ticks"]) / 60,
        wall_seconds=round(
            finish["practice_wall_seconds"] - start["practice_wall_seconds"], 3
        ),
        measured_science_gain=75,
        matched_sites=len(hits),
        blue_delivered=sum(map(sum, seen.values())),
        per_lab_deliveries=[dict(anchor=k, loads=v) for k, v in sorted(seen.items())],
        receipts=receipts,
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Archived 4dd7cda8 run directory")
    args = parser.parse_args()
    if not (args.folder / "run.json").is_file():
        parser.error("Expected the original eight-lab run folder containing run.json")
    print(json.dumps(inspect(args.folder), indent=2))
