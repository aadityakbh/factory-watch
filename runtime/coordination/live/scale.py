"""Run a coordinated wave from a verified idea. Use the shared pressure budget."""

import argparse
import hashlib
import json
import time
from pathlib import Path

from copper import NAMES, SAVE, change, check_chain, measure, read
from practice import connect
from relay import Link, atomic


def run(a):
    root = a.controls.resolve()
    q = connect(a.sprint, root)
    cp = a.combine.resolve() / "experiments/checkpoint-3ltyo4la"
    if (
        not __debug__
        or hashlib.sha256((cp / "start.zip").read_bytes()).hexdigest() != SAVE
    ):
        raise ValueError("wrong save")
    source = json.loads(a.report.read_text())
    if not source["validation"]["keptOutput"]:
        raise ValueError("untested idea")
    label = "relay" + str(time.time_ns())[-7:]
    folder = root / "chains" / label
    folder.mkdir(parents=True)
    print("SESSION", folder, flush=True)
    templates = {
        k: read(cp.parent / f"checkpoint-{suffix}/plan.jsonl")
        for k, suffix in NAMES.items()
    }
    idea = source["idea"]["plan"]
    new = change(templates["both"], idea)
    if new != read(root / "experiments" / source["validation"]["id"] / "plan.jsonl"):
        raise ValueError("not the measured idea")
    other = "ironFuel" if idea["ironFuel"] == 8 else "copperFuel"
    cases = {
        "scout": new[:1900],
        "chain": new,
        "less": change(new, dict(idea, **{other: 7})),
        "full": templates["both"],
        "power": templates["power"],
        "iron": templates["iron"],
    }
    data = {label + "-" + k: p for k, p in cases.items()}
    q.validate(data, cp)
    atomic(
        folder / "source.json",
        dict(parent=a.report.parent.name, idea=idea, run=source["validation"]["id"]),
    )
    with Link(folder, label + "-scout", label + "-chain", data, 1879, 1899) as link:
        results = q.group(
            data, minutes=a.minutes, cap=6, cp=cp, prune=False, live_inputs=link
        )
    atomic(folder / "runs.json", results)
    paths = {k: root / "experiments" / results[label + "-" + k]["id"] for k in cases}
    report = {
        "source": source["validation"]["id"],
        "ids": {k: p.name for k, p in paths.items()},
        "errors": link.errors,
    }
    report["results"] = {
        k: measure(d)
        for k, d in paths.items()
        if results[label + "-" + k]["state"] == "passed"
    }
    atomic(folder / "report.json", report)
    report["proof"] = check_chain(paths["scout"], paths["chain"])
    atomic(folder / "report.json", report)
    print(report)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("sprint", "combine", "controls", "report"):
        cli.add_argument(k, type=Path)
    cli.add_argument("--minutes", type=int, choices=(36, 42, 48, 60), default=42)
    run(cli.parse_args())
