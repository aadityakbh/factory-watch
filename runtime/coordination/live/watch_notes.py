"""Publish compact, measured conclusions for the Watch control-experiment log."""

import argparse
import json
from pathlib import Path

import feedback
from relay import atomic


def notes(root, repo):
    report = feedback.report(root, repo)
    records = {
        r["name"]: r
        for r in map(
            json.loads, (root / "supply-history.jsonl").read_bytes().splitlines()
        )
    }
    notes = {}

    def add(name, title, why, lesson, baseline=None):
        r = records[name]
        if r.get("infrastructure"):
            return
        path = root / "experiments" / r["id"] / "supply-result.json"
        if json.loads(path.read_bytes()) != {k: v for k, v in r.items() if k != "name"}:
            raise ValueError("History and saved outcome disagree")
        entry = dict(title=title, why=why, next=lesson)
        if baseline:
            entry["baseline"] = baseline
        if r["state"] == "cut":
            entry["decision"] = "archive"
        notes[name] = entry

    first = report["initial"]["wave"]
    relay = report["relay"]["wave"]
    add(
        first + "-both",
        "Follow the new copper line with fuel for iron",
        "Apply 21 actions from the same save, then deliver eight coal to each iron machine.",
        "All 38 deliveries landed. The scout finished before this test started. Next, repeat with both running.",
    )
    add(
        first + "-lean",
        "Spend six less coal on copper",
        "Use seven coal per furnace and leave the iron line alone.",
        "Both routes matched at minute 30. Check again when the furnaces run dry.",
    )
    add(
        relay + "-chain",
        "Share copper actions while both runs are live",
        "Can the receiver follow 21 verified moves and still supply the iron line?",
        "All 21 moves and 38 deliveries landed. At minute 31 each copper furnace ran out three plates short. Keep eight coal for a longer run.",
        relay + "-full",
    )
    add(
        relay + "-full",
        "Fuel each copper furnace with eight coal",
        "Keep 38 iron deliveries fixed. Compare copper at minutes 30 and 42.",
        "Both routes had 2,675 copper at minute 30. Eight coal gave 2,766 at minute 42, a gain of 18.",
        relay + "-chain",
    )
    for name, r in records.items():
        if name.startswith("extend21000-"):
            add(
                name,
                "Keep the labs supplied past minute 140",
                "Repeat the last delivery loop with different amounts of steel and copper.",
                "All six attempts waited for iron at an empty ore feed. That furnace had 22 plates. Try the chest beside it.",
            )
        if name.startswith("resupply7247878000-"):
            add(
                name,
                "Change one iron pickup after minute 138",
                "Compare carrying the existing supply, taking 22 plates or using the chest.",
                "The 95-plate chest pickup covered the next iron order. A drill then had 35 of 40 coal. Try coal storage before the next trip.",
            )
        if (
            name.startswith("stock9999000-")
            and r["state"] == "cut"
            and r["reason"].startswith("short:coal:")
        ):
            detail = r["reason"].split(":")[-1]
            add(
                name,
                "Keep coal in the drills",
                "Share two 240-coal pickups from storage and fuel the five steam stops.",
                f"The next coal pickup had {detail}. Compare the route that skips steam deliveries at the same game time.",
            )
    return notes


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("repo", type=Path)
    args = ap.parse_args()
    file = args.root / "strategy-notes.json"
    prior = json.loads(file.read_bytes()) if file.exists() else {}
    data = notes(args.root, args.repo)
    atomic(file, {**prior, **data})
    print(len(data), "verified notes")
