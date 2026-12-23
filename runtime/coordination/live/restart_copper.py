"""Use the spare time on the verified 178-minute route to restart copper supply."""

import argparse
import hashlib
import time
from copy import deepcopy
from pathlib import Path

from extend import CP, SAVE
from practice import connect
from receipts import entries, read
from relay import Link, atomic

PLAN = "fe6d9ee73f54559372d2224f740b594f7dea1ee79b5c0f817285784eda2fbf4d"
FIRST = 10901
LAST = 10904


def branches(plan):
    moves = plan + deepcopy([plan[i] for i in (8671, 8669, 8667, 8665)])
    for i, r in enumerate(moves[FIRST:], FIRST):
        if (
            r["action"] != "extract"
            or r["request"]["item"] != "copper-plate"
            or r["request"]["count"] != 96
        ):
            raise ValueError("Unexpected copper source")
        r["step"] = i
    yield "scout", moves
    for label, fuel, craft in (
        ("seven", 7, False),
        ("eight", 8, False),
        ("circuits", 8, True),
    ):
        after = deepcopy([plan[i] for i in (8672, 8670, 8668, 8666)])
        for r in after:
            r["request"]["count"] = fuel
        if craft:
            order = deepcopy(plan[8456])
            order["request"]["count"] = 20
            after.append(order)
        after.extend(deepcopy(plan[8494:8496]))
        for i, r in enumerate(after, LAST + 1):
            r["step"] = i
        yield label, moves + after


def run(args):
    root = args.controls.resolve()
    q = connect(args.sprint, root)
    experiments = args.search.resolve() / "experiments"
    cp = experiments / CP
    proof = experiments / "checkpoint-6onluasw"
    base = proof / "plan.jsonl"
    if (
        hashlib.sha256((cp / "start.zip").read_bytes()).hexdigest() != SAVE
        or hashlib.sha256(base.read_bytes()).hexdigest() != PLAN
    ):
        raise ValueError("Different source or checkpoint")
    evidence = read(proof / "matches.json")
    result = evidence["result"]
    if (
        result["state"] != "passed"
        or result["minute"] != 178
        or result["checkpoint"] is not None
        or evidence["snapshot"] != SAVE
    ):
        raise ValueError("Unverified control")
    last = list(entries(proof / "profile/script-output/route.jsonl"))[-1]
    if last["inventory"]["copper-plate"] != 7 or last["raw_tick"] != 636686:
        raise ValueError("Unexpected opportunity")
    tag = "wire" + str(time.time_ns())[-7:]
    folder = root / "chains" / tag
    folder.mkdir(parents=True)
    print("SESSION", tag, flush=True)
    data = {tag + "-" + label: p for label, p in branches(list(entries(base)))}
    q.validate(data, cp)
    leader, *followers = data
    atomic(
        folder / "hypothesis.json",
        dict(
            parent=proof.name,
            trigger="7 copper plates in hand",
            first=FIRST,
            last=LAST,
            plans=list(data),
        ),
    )
    with Link(folder, leader, followers, data, FIRST, LAST) as link:
        result = q.group(data, minutes=178, cp=cp, cap=4, prune=False, live_inputs=link)
    atomic(folder / "runs.json", result)
    print("ERRORS", link.errors)
    for label, r in result.items():
        print(label, r["state"], r["reason"], r["last_tick"], r["step"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for k in ("sprint", "search", "controls"):
        ap.add_argument(k, type=Path)
    run(ap.parse_args())
