"""Convert completed two-minute game intervals from the archived Any% run."""
import csv
import json
from pathlib import Path
import sys

KEYS = {("produced","iron-plate"): "iron",
        ("produced","iron-gear-wheel"): "gears",
        ("consumed","automation-science-pack"): "redUsed",
        ("produced","electric-mining-drill"): "drills",
        ("produced","processing-unit"): "processors",
        ("produced","rocket-part"): "parts",
        ("consumed","logistic-science-pack"): "greenUsed",
        ("produced","chemical-science-pack"): "blue",
        ("consumed","chemical-science-pack"): "blueUsed"}


def load(path):
    samples = {}
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            key = KEYS.get((row["flow"],row["item"]))
            if row["player"] != "JeHor" or not key:
                continue
            minute = int(row["end_min"])
            if minute - int(row["start_min"]) != 2 or minute % 2 or not 2 <= minute <= 102:
                raise ValueError("Only full two-minute intervals are comparable")
            target = samples.setdefault(minute,{})
            if key in target:
                raise ValueError("Duplicate reference sample")
            target[key] = int(row["cumulative"])
            if key == "iron":
                target["ironPerMinute"] = int(row["count"]) / 2
    if set(samples) != set(range(2,103,2)) or any(len(row) != len(KEYS) + 1 for row in samples.values()):
        raise ValueError("Incomplete snapshot of JeHor's production")
    return samples


if __name__ == "__main__":
    path = Path(__file__).with_name("jehor-scale.json")
    path.write_text(json.dumps(load(Path(sys.argv[1])),sort_keys=True,indent=2)+"\n")
