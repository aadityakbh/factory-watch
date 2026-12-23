"""Use the last run's coal failure to test a new shared pair of chest pickups."""

import argparse
import copy
import hashlib
import json
import time
from pathlib import Path

from copper import read
from extend import CP, SAVE
from practice import connect
from relay import Link, atomic

FIRST = 9328
LAST = 9329


def cases(plan):
    if (
        len(plan) != 10659
        or plan[FIRST]["request"]["count"] != 23
        or plan[9379]["request"]["count"] != 40
    ):
        raise ValueError("Expected the measured four-cycle chest95 plan")
    # Replace 230 coal from ten burner drills + 250 from storage with 480
    # from the two stores. Leave the drills alone for the next pickup.
    shared = copy.deepcopy(plan[:FIRST] + plan[9338:9340])
    for index in (FIRST, LAST):
        r = shared[index]
        if (
            r["observed"]["entity"] != "iron-chest"
            or r["request"]["item"] != "coal"
            or r["action"] != "extract"
            or r["request"]["count"] != 125
        ):
            raise ValueError("Expected coal storage")
        r["step"] = index
        r["request"]["count"] = 240
    yield "scout", shared
    for label, per_drill, steel, copper in [
        ("stock", 40, True, True),
        ("reserve", 25, False, True),
        ("carry", 25, False, False),
    ]:
        rows = shared.copy()
        for original in plan[9340:]:
            idx = original["step"]
            # After step 9344 every new loop has 438 orders (one old pair
            # replaced by the single 95-plate chest withdrawal).
            if idx >= 9345:
                k = (idx - 9345) % 438
                if not steel and 6 <= k < 26:
                    continue
                if not copper and 180 <= k < 204:
                    continue
            row = copy.deepcopy(original)
            req = row["request"]
            if row["action"] == "extract" and req["item"] == "coal":
                if row["observed"]["entity"] == "burner-mining-drill":
                    if req["count"] == 23:
                        continue
                    req["count"] = per_drill
                elif row["observed"]["entity"] == "iron-chest":
                    req["count"] = (
                        240 if req["count"] == 125 else 500 + (40 - per_drill) * 5
                    )
            row["step"] = len(rows)
            rows.append(row)
        yield label, rows


def run(args):
    root = args.controls.resolve()
    q = connect(args.sprint, root)
    cp = args.search.resolve() / "experiments" / CP
    if hashlib.sha256((cp / "start.zip").read_bytes()).hexdigest() != SAVE:
        raise ValueError("Checkpoint changed")
    prior = json.loads(args.prior.read_bytes())
    candidates = [
        r
        for k, r in prior.items()
        if k.endswith("-chest95")
        and r["reason"] == "short:coal:35/40"
        and r["step"] == 9379
        and r["checkpoint"] == CP
    ]
    if len(candidates) != 1:
        raise ValueError("No observed request failure")
    source = root / "experiments" / candidates[0]["id"]
    if json.loads((source / "supply-result.json").read_bytes()) != candidates[0]:
        raise ValueError("Unconfirmed source")
    tag = "stock" + str(time.time_ns())[-7:]
    folder = root / "chains" / tag
    folder.mkdir(parents=True)
    print("SESSION", tag, flush=True)
    data = {tag + "-" + label: p for label, p in cases(read(source / "plan.jsonl"))}
    q.validate(data, cp)
    lead, *followers = data
    atomic(
        folder / "hypothesis.json",
        dict(
            parent=source.name,
            trigger=candidates[0]["reason"],
            first=FIRST,
            last=LAST,
            plans=list(data),
        ),
    )
    with Link(folder, lead, followers, data, FIRST, LAST) as link:
        result = q.group(data, minutes=178, cp=cp, cap=4, prune=False, live_inputs=link)
    atomic(folder / "runs.json", result)
    print("ERRORS", link.errors)
    for label, r in result.items():
        print(label, r["state"], r["reason"], r["last_tick"], r["step"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for k in ("sprint", "search", "controls", "prior"):
        ap.add_argument(k, type=Path)
    run(ap.parse_args())
