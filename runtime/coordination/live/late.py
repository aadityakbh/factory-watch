"""Test extensions of the 140-minute electric-engine route on the same save."""

import copy
import hashlib
import json
import time
from argparse import ArgumentParser
from pathlib import Path

from copper import read
from practice import connect
from relay import atomic

SAVE = "73b8e0861d491e44d32dd165af342c2b35e81387a6d725194a421371d7628a1a"
BASE = "checkpoint-s3vd_egi"
CP = "checkpoint-df9z45xg"


def attempts(start):
    if len(start) != 8907 or start[8468]["request"] != {"item": "pipe", "count": 84}:
        raise ValueError("unexpected opening")
    # At step 8906, the handoff already has 664 steel and 2,617 copper.
    # Test the value of shortening those trips, then try smaller refills.
    options = {
        "repeat": (True, True, 95, 96),
        "skip-steel": (False, True, 95, 96),
        "skip-copper": (True, False, 95, 96),
        "save-both": (False, False, 95, 96),
        "short-load": (False, True, 82, 60),
        "reserve": (False, True, 75, 48),
    }
    for name, (steel, copper, iron_n, copper_n) in options.items():
        proposal = list(start)
        for i in range(5):
            for r in start[8468:]:
                k = r["step"]
                if not steel and 8474 <= k < 8494:
                    continue
                if not copper and 8649 <= k < 8673 and i < 2:
                    continue
                row = copy.deepcopy(r)
                if 8613 <= k < 8637 and r["action"] == "extract":
                    row["request"]["count"] = iron_n
                if 8649 <= k < 8673 and r["action"] == "extract":
                    row["request"]["count"] = copper_n
                row["step"] = len(proposal)
                proposal.append(row)
        yield name, proposal


def launch(args):
    root = args.controls.resolve()
    q = connect(args.sprint, root)
    cp = args.sprint.resolve() / "experiments" / CP
    opening = args.search / "experiments" / BASE
    if (
        not __debug__
        or hashlib.sha256((cp / "start.zip").read_bytes()).hexdigest() != SAVE
    ):
        raise ValueError("save mismatch")
    result = json.loads((opening / "supply-result.json").read_text())
    if (
        result["state"] != "passed"
        or result["checkpoint"] != CP
        or result["minute"] != 140
    ):
        raise ValueError("unverified reference")
    tag = "extend" + str(time.time_ns())[-5:]
    folder = root / "chains" / tag
    folder.mkdir(parents=True)
    print("SESSION", folder, flush=True)
    data = {tag + "-" + n: p for n, p in attempts(read(opening / "plan.jsonl"))}
    q.validate(data, cp)
    atomic(
        folder / "hypothesis.json",
        dict(
            source=BASE,
            plans=list(data),
            startTick=497735,
            minute=178,
            reason="Use carried steel and copper to keep supplying science after the prior route stopped issuing orders.",
        ),
    )
    results = q.group(data, minutes=178, cap=6, cp=cp, prune=False)
    atomic(folder / "runs.json", results)
    for label, r in results.items():
        out = root / "experiments" / r["id"] / "profile/script-output"
        print(label, r["state"], r.get("reason"), r.get("last_tick"), r.get("step"))
        if (out / "gates.jsonl").exists():
            print(read(out / "gates.jsonl")[-1])


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    for k in ("sprint", "search", "controls"):
        ap.add_argument(k, type=Path)
    launch(ap.parse_args())
