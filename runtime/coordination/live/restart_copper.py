"""Use the spare time on the verified 178-minute route to restart copper supply."""

import argparse
import hashlib
import time
from copy import deepcopy
from itertools import islice, zip_longest
from pathlib import Path

from extend import SAVE as PARENT_SAVE
from practice import connect
from receipts import entries, read
from relay import Link, atomic

PLAN = "fe6d9ee73f54559372d2224f740b594f7dea1ee79b5c0f817285784eda2fbf4d"
CP = "checkpoint-gewf6t40"
SAVE = "b130f6f6f58fecc69a4c269cd633f0d805a448cf5768e55b4e8389f2bb926f84"
PICKUP = 10901
# A restored game has no in-memory receipt. Do one pickup locally so both
# engineers can compare their first settled observation before sharing orders.
FIRST = PICKUP + 1
LAST = 10904


def branches(plan):
    moves = plan + deepcopy([plan[i] for i in (8671, 8669, 8667, 8665)])
    for i, r in enumerate(moves[PICKUP:], PICKUP):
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


def verified_start(experiments):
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
        or evidence["snapshot"] != PARENT_SAVE
    ):
        raise ValueError("Unverified control")
    last = list(entries(proof / "profile/script-output/route.jsonl"))[-1]
    if last["inventory"]["copper-plate"] != 7 or last["raw_tick"] != 636686:
        raise ValueError("Unexpected opportunity")
    meta = read(cp / "checkpoint.json")
    if (
        meta["parent"] != evidence["chain"][-1]
        or meta["start_sha"] != PARENT_SAVE
        or meta["checkpoint"] != SAVE
        or meta["after_step"] != PICKUP - 1
        or meta["raw_tick"] != last["raw_tick"]
        or meta["identical_ticks"] != 138951
    ):
        raise ValueError("Different late save")
    expected = meta["identical_ticks"]
    clock = last["tick"]
    with (
        (cp / "profile/script-output/decision.txt").open("rb") as restored,
        (proof / "profile/script-output/decision.txt").open("rb") as full,
    ):
        count = 0
        for source, actual in zip_longest(
            islice(full, clock - expected + 1, clock + 1), restored
        ):
            if source != actual:
                raise ValueError("Decision mismatch")
            count += 1
        if count != expected:
            raise ValueError("Missing tick evidence")
    if list(entries(cp / "profile/script-output/route.jsonl"))[-1] != last:
        raise ValueError("Checkpoint state mismatch")
    return cp, proof, base


def run(args):
    root = args.controls.resolve()
    q = connect(args.sprint, root)
    cp, proof, base = verified_start(args.search.resolve() / "experiments")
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
            checkpoint=cp.name,
            localPickup=PICKUP,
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
