"""Coordinated mix24 controls, joint production, and one measured follow-up."""

import argparse
import copy
import hashlib
import json
import time
from pathlib import Path

from ideas import propose
from practice import connect
from relay import Link, atomic

NAMES = {
    "copper": "i01mo7zz",
    "both": "556m2jj4",
    "power": "m8pavwwj",
    "iron": "r8_ybi4q",
}
SAVE = "8bea6af6f3f2645faf32acb9cff43b3311fbaeefce788d78aa891a8a791cd783"
TICK = 108000


def read(path):
    return [json.loads(s) for s in path.read_bytes().splitlines() if s.strip()]


def measure(d):
    out = d / "profile/script-output"
    supply, gates = [
        next(r for r in read(out / f"{name}.jsonl") if r["tick"] == TICK)
        for name in ("supply", "gates")
    ]
    return dict(
        iron=supply["iron"], copper=supply["copper"], greenUsed=gates["greenUsed"]
    )


def check_chain(a, b):
    left, right = [d / "profile/script-output" for d in (a, b)]

    def prefix(d):
        return [r for r in read(d / "route.jsonl") if r["step"] <= 1899]

    scout = prefix(left)
    if not scout or prefix(right) != scout or scout[-1]["step"] != 1899:
        raise ValueError("different recorded history")
    n = scout[-1]["raw_tick"] - 86516

    def decisions(d):
        return (d / "decision.txt").read_bytes().splitlines()[:n]

    leading = decisions(left)
    if len(leading) != n or decisions(right) != leading:
        raise ValueError("different tick decisions")
    events = read(right / "handoffs.jsonl")
    seq = list(range(1879, 1900))
    if [r["phase"] for r in events] != ["accepted", "executed"] * len(seq) + [
        "chained"
    ]:
        raise ValueError("incomplete grants")
    ticks = {r["step"]: r["raw_tick"] for r in scout if r["event"] == "done"}
    for i, step in enumerate(seq):
        accept, done = events[2 * i : 2 * i + 2]
        if (
            accept["step"] != step
            or done["step"] != step
            or accept["received"] > accept["tick"]
            or accept["tick"] != ticks[step - 1]
            or done["tick"] != ticks[step]
        ):
            raise ValueError("wrong grant timing")
    tail = [
        r
        for r in read(right / "route.jsonl")
        if r["step"] > 1899 and r["event"] == "done"
    ]
    if [r["step"] for r in tail] != list(range(1900, 1938)) or any(
        r.get("moved") != 8 for r in tail
    ):
        raise ValueError("missing follow-up deposits")
    return dict(
        shared=len(seq),
        matchedDecisions=n,
        first=ticks[1878],
        last=ticks[1899],
        chained=len(tail),
        completed=tail[-1]["raw_tick"],
    )


def change(base, plan):
    rows = copy.deepcopy(base)
    for r in rows[1879:]:
        if r["action"] != "insert":
            continue
        k = "copperFuel" if r["step"] < 1900 else "ironFuel"
        if r["request"]["item"] != "coal" or plan[k] not in (7, 8):
            raise ValueError("bad fuel idea")
        r["request"]["count"] = plan[k]
    return rows


def run(args):
    root = args.controls.resolve()
    q = connect(args.sprint, root)
    cp = args.combine.resolve() / "experiments/checkpoint-3ltyo4la"
    if (
        not __debug__
        or hashlib.sha256((cp / "start.zip").read_bytes()).hexdigest() != SAVE
    ):
        raise ValueError("wrong save or assertions disabled")
    group = "chain" + str(time.time_ns())[-10:]
    folder = root / "chains" / group
    folder.mkdir(parents=True)
    print("SESSION", folder, flush=True)
    names = {k: group + "-" + k for k in NAMES}
    data = {
        names[k]: read(cp.parent / f"checkpoint-{suffix}/plan.jsonl")
        for k, suffix in NAMES.items()
    }
    q.validate(data, cp)
    with Link(folder, names["copper"], names["both"], data, 1879, 1899) as link:
        result = q.group(
            data, minutes=args.minutes, cap=4, cp=cp, prune=False, live_inputs=link
        )
    paths = {
        k: root / "experiments" / result[label]["id"] for k, label in names.items()
    }
    atomic(folder / "runs.json", result)

    def overlap(a, b):
        return max(
            0.0,
            min(a["start"] + a["seconds"], b["start"] + b["seconds"])
            - max(a["start"], b["start"]),
        )

    intervals = [(r["start"], r["start"] + r["seconds"]) for r in result.values()]
    peak = max(
        sum(start <= t < stop for start, stop in intervals) for t, _ in intervals
    )
    report = dict(
        ids={k: p.name for k, p in paths.items()},
        clock=TICK,
        peak=peak,
        overlap=overlap(result[names["copper"]], result[names["both"]]),
        simultaneous=max(
            0.0,
            min(stop for _, stop in intervals) - max(start for start, _ in intervals),
        ),
        errors=link.errors,
    )
    atomic(folder / "report.json", report)
    print("OVERLAP", report, flush=True)
    counts = {
        k: measure(paths[k]) for k, v in names.items() if result[v]["state"] == "passed"
    }
    report["results"] = counts
    atomic(folder / "report.json", report)
    if not {"copper", "both"} <= counts.keys():
        raise ValueError("Incomplete experiment. No credit.")
    report["proof"] = check_chain(paths["copper"], paths["both"])
    report["idea"] = idea = propose(counts)
    atomic(folder / "report.json", report)
    print("IDEA", idea, flush=True)
    if idea["status"] != "ready":
        return
    candidate = change(data[names["both"]], idea["plan"])
    label = group + "-lean"
    q.validate({label: candidate}, cp)
    atomic(
        folder / "next.json",
        dict(
            source=report["ids"],
            name=label,
            idea=idea,
            planHash=hashlib.sha256(q.encode(candidate)).hexdigest(),
        ),
    )
    r = q.group({label: candidate}, minutes=30, cap=1, cp=cp, prune=False)[label]
    report["validation"] = dict(id=r["id"], state=r["state"])
    if r["state"] == "passed":
        row = measure(root / "experiments" / r["id"])
        changes = {k: row[k] - counts["both"][k] for k in row}
        report["validation"].update(
            measured=row,
            delta=changes,
            keptOutput=all(v >= 0 for v in changes.values()),
        )
    atomic(folder / "report.json", report)
    print("RESULT", report, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("sprint", "combine", "controls"):
        cli.add_argument(k, type=Path)
    cli.add_argument("--minutes", type=int, choices=(30, 36, 42, 60), default=36)
    run(cli.parse_args())
