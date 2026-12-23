"""Compare five legal resupply options from a matching 138-minute checkpoint."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import refill
from copper import read
from late import BASE
from practice import connect
from relay import atomic

SAVE = "9e92c3db478ee0648f7c0c6670de0e1c628692ec53a3eb35ddfe32aa629721d6"
CP = "checkpoint-e09tvas3"


def run(args):
    root = args.controls.resolve()
    q = connect(args.sprint, root)
    exp = args.search.resolve() / "experiments"
    cp = exp / CP
    meta = json.loads((cp / "checkpoint.json").read_bytes())
    if (
        not __debug__
        or hashlib.sha256((cp / "start.zip").read_bytes()).hexdigest() != SAVE
        or meta["parent"] != BASE
        or meta["after_step"] != 8906
        or meta["raw_tick"] != 497735
        or meta["identical_ticks"] != 71595
    ):
        raise ValueError("Unverified resupply point")
    tag = "resupply" + str(time.time_ns())[-10:]
    folder = root / "chains" / tag
    folder.mkdir(parents=True)
    print("SESSION", tag, flush=True)
    base = read(exp / BASE / "plan.jsonl")
    variants = {tag + "-" + k: v for k, v in refill.attempts(base, cycles=4)}
    q.validate(variants, cp)
    atomic(
        folder / "hypothesis.json",
        dict(
            source=CP,
            tick=497735,
            minute=178,
            plans=list(variants),
            reason="Previous withdrawals from (57, -63) stopped with 22 plates. Compare skipping the stop, taking 22 and using the adjacent chest.",
        ),
    )
    results = q.group(variants, minutes=178, cap=5, cp=cp, prune=False)
    atomic(folder / "runs.json", results)
    for label, r in results.items():
        print(label, r["state"], r["reason"], r["last_tick"], r["step"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for k in ("sprint", "search", "controls"):
        ap.add_argument(k, type=Path)
    run(ap.parse_args())
