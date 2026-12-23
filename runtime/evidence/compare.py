"""Independently join route requests to successful game jobs for the second Zaspar drill."""

import argparse
import json
from datetime import datetime
from pathlib import Path


def audit(folder):
    folder = Path(folder)
    with (folder / "workspace/links.jsonl").open() as f:
        links = {
            r["job_id"]: r["inputs"][0]
            for r in map(json.loads, f)
            if r["stage"] == "finished" and r.get("inputs") in ([397], [418])
        }
    rows = []
    with (folder / "jobs.jsonl").open() as f:
        for j in map(json.loads, f):
            if j.get("phase") != "finished" or j["job_id"] not in links:
                continue
            n = links[j["job_id"]]
            out = j["results"][0]
            if n == 397:
                if (
                    not out.get("ok")
                    or out.get("recipe") != "burner-mining-drill"
                    or out.get("queued") != 1
                ):
                    continue
            elif out.get("ok") and (
                out.get("actual_center") != {"x": 29, "y": -72}
                or out.get("name") != "burner-mining-drill"
            ):
                raise ValueError("Wrong build target")
            rows.append(
                {
                    "input": n,
                    "action": j["action"],
                    "at": j["completed_at"],
                    "ok": out.get("ok") is True,
                    "error": out.get("error"),
                }
            )
            if n == 418 and out.get("ok"):
                break
    return rows


def interval(rows):
    def seconds(r):
        return datetime.fromisoformat(r["at"].replace("Z", "+00:00")).timestamp()

    start = next(
        (r for r in rows if r["input"] == 397 and r["ok"] and r["action"] == "craft"),
        None,
    )
    end = next(
        (r for r in rows if r["input"] == 418 and r["ok"] and r["action"] == "build"),
        None,
    )
    if not start or not end or seconds(start) >= seconds(end):
        raise ValueError("No complete ordered pair")
    return round(seconds(end) - seconds(start), 3)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runs", nargs="*", type=Path)
    opt = p.parse_args()
    data = (
        {f.name: audit(f) for f in opt.runs}
        if opt.runs
        else json.loads(Path(__file__).with_name("second-drill.json").read_text())
    )
    for name, items in data.items():
        print(
            name, interval(items), "wall seconds from craft acceptance to placed drill"
        )
