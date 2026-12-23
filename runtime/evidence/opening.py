"""Compare opening site receipts with the JeHor input plan. Read-only, offline."""

import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

FINGERPRINT = "bc154b2b1ba3e9dd077336ec5655dbda2933b076a8a479b8138b2b3cf6ba2a7d"
DRILL = "burner-mining-drill"


def stamp(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


def lines(path):
    with path.open() as stream:
        for line in stream:
            if line.endswith("\n"):
                yield json.loads(line)


def targets(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != FINGERPRINT:
        raise ValueError("Expected the JeHor practice route")
    wanted = {}
    for x in lines(path):
        if x["input_no"] > 3990:
            break
        if x["action"] != "build" or x.get("build_mode") != "normal":
            continue
        wanted[(x["subject"], x["x"], x["y"])] = x
    if len(wanted) != 59:
        raise ValueError("Wrong build set")
    return wanted


def opening(folder):
    plan = folder / "workspace" / "route.jsonl"
    run = json.loads((folder / "run.json").read_text())
    roster = json.loads((folder.parents[1] / "roster.json").read_text())
    if (
        run["id"] != folder.name
        or roster.get("record_eligible") is not False
        or roster.get("reference") != "jehor"
        or roster.get("baseline_sha256") != run["hashes"]["baseline_save"]
    ):
        raise ValueError("Require a matching practice roster and baseline")
    start = stamp(run["practice_started_at"])
    ten_drills = None
    samples = []
    later = []
    all_rows = []
    for row in lines(folder / "telemetry.jsonl"):
        elapsed = max(row["practice_wall_seconds"], stamp(row["observed_at"]) - start)
        if row["game_ticks"] > 43200 and ten_drills:
            break
        if row["game_ticks"] > 60000:
            break
        if row["speed"] != 1 or row["paused"] or row["cheat_mode"]:
            raise ValueError("Unexpected game settings in sample")
        if row["game_ticks"] <= 21600:
            samples.append((row, elapsed))
        if row["game_ticks"] <= 36000:
            later.append((row, elapsed))
        if row["game_ticks"] <= 43200:
            all_rows.append((row, elapsed))
        if (
            ten_drills is None
            and row["production"].get("electric-mining-drill", 0) >= 10
        ):
            ten_drills = (row, elapsed)
    last, wall = samples[-1]
    if last["game_ticks"] < 21420:
        raise ValueError("No sample within three seconds of six minutes")
    real, real_time = next((r, v) for r, v in reversed(samples) if v <= 360)
    wanted = targets(plan)
    matched = {}
    for j in lines(folder / "jobs.jsonl"):
        if j.get("phase") != "finished" or j.get("action") != "build":
            continue
        if stamp(j["completed_at"]) > stamp(last["observed_at"]):
            continue
        for r in j["results"]:
            if r.get("ok") is not True or not r.get("actual_center"):
                continue
            name = r["name"]
            key = (name, r["actual_center"]["x"], r["actual_center"]["y"])
            t = wanted.get(key)
            if not t or r.get("placed_with_item") != name:
                continue
            if name == DRILL and r.get("direction") != int(t["direction"]):
                continue
            matched.setdefault(
                key,
                dict(
                    input=t["input_no"],
                    entity=name,
                    x=key[1],
                    y=key[2],
                    direction=r.get("direction"),
                    job=j["job_id"],
                    at=j["completed_at"],
                ),
            )

    def totals(r):
        return {
            k: r["production"].get(k, 0)
            for k in (
                "iron-plate",
                "copper-plate",
                "coal",
                "lab",
                DRILL,
                "electric-mining-drill",
                "assembling-machine-1",
                "automation-science-pack",
            )
        }

    def report(t):
        r, e = t
        return dict(
            game_seconds=round(r["game_ticks"] / 60, 2),
            elapsed_seconds=round(e, 3),
            made=totals(r),
            red_used=r["consumption"].get("automation-science-pack", 0),
        )

    ten = {}
    if later[-1][0]["game_ticks"] >= 35820:
        ten["game_ten"] = report(later[-1])
        ten["wall_ten"] = report(next(t for t in reversed(later) if t[1] <= 600))
        first = next((v for v in all_rows if v[0]["research"].get("automation")), None)
        if first:
            ten["automation"] = report(first)
    if all_rows[-1][0]["game_ticks"] >= 43020:
        ten["game_twelve"] = report(all_rows[-1])
        ten["wall_twelve"] = report(next(t for t in reversed(all_rows) if t[1] <= 720))
    if ten_drills:
        ten["ten_drills"] = report(ten_drills)
    return dict(
        **ten,
        id=folder.name,
        baseline=roster["baseline_sha256"],
        role=roster["role"],
        game_seconds=round(last["game_ticks"] / 60, 3),
        at_wall_seconds=round(wall, 3),
        game_six=totals(last),
        real_seconds=round(real_time, 3),
        wall_six=totals(real),
        matched=len(matched),
        required=len(wanted),
        by_type=dict(Counter(k[0] for k in matched)),
        missing=[v["input_no"] for k, v in wanted.items() if k not in matched],
        receipts=sorted(matched.values(), key=lambda r: r["input"]),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="*")
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    if not args.folders and args.write:
        parser.error("supply local practice folders to regenerate")
    data = (
        [opening(p) for p in args.folders]
        if args.folders
        else json.loads(Path(__file__).with_name("opening.json").read_text())
    )
    if len({r["baseline"] for r in data}) != 1:
        raise ValueError("Do not pool maps")
    if args.write:
        args.write.write_text(json.dumps(data, indent=2) + "\n")
    print(
        "Six minutes. Counts of items produced. Placements are historical and do not guarantee ongoing operation."
    )
    for r in data:
        print(
            r["id"][-8:],
            r["matched"],
            "/",
            r["required"],
            "sites. Game iron/copper",
            r["game_six"]["iron-plate"],
            r["game_six"]["copper-plate"],
            "Real iron/copper",
            r["wall_six"]["iron-plate"],
            r["wall_six"]["copper-plate"],
        )
