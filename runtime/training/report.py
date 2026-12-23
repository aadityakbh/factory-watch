"""Build a local, standalone view of the opening experiment."""

import json
import sys
from pathlib import Path
from opening import HERE, ITEMS, compare, evaluate


def build():
    rows = json.loads((HERE / "bags.json").read_text())["observed"]
    bags = [dict(zip(ITEMS, r)) for r in rows]
    report = []
    for margin in (0, 5, 15, 30):
        result = evaluate(margin)
        samples = []
        for b in bags:
            # Count completed items and research at each deadline with a 72-tick arm delay.
            trial = compare(b, allowance=margin)
            data = []
            for delay in (0, 1, 5, 15, 30):
                times = []
                for trip in (30, 45, 60, 90):
                    c = compare(b, trip=trip, delay=delay, allowance=margin)
                    times.append(
                        [
                            c[k]["at_return"][i]
                            for k in ("previous", "first")
                            for i in ("drills", "logistics")
                        ]
                    )
                data.append(times)
            p = trial["order"]
            samples.append(
                [p["queue_first"], p["red_per_machine"], p["hand_seconds"], data]
            )
        report.append([result["delay_seconds"], samples])
    page = HERE.joinpath("view.html").read_text()
    return page.replace(
        "/*DATA*/null",
        json.dumps(dict(rows=rows, report=report), separators=(",", ":")),
    )


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(build())
