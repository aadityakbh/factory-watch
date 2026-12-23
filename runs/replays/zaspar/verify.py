"""Read only. Check the compact index and, on request, all supplied raw logs."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from check_launch_zip import EXPECTED_DECISIONS, EXPECTED_START, check, require

BASE = Path(__file__).resolve().parent


def rows(rel):
    with (BASE / rel).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def read(rel):
    return json.loads((BASE / rel).read_bytes())


def index():
    s = read("continuous/from-start.json")
    a = read("continuous/ascent.jsonl")
    last = read("continuous/last-action.json")
    audit = read("continuous/decision-audit.json")
    require(
        s["start_sha"] == EXPECTED_START and s["state"] == "completed", "original start"
    )
    require(
        s["parts"] == 100 and s["launches"] == last["launch"]["rockets"] == 1,
        "launch counter",
    )
    require(
        last["action"] == "launch-rocket" and last["event"] == "done", "last action"
    )
    require(
        a["finished"]
        and last["launch"]["finished"]
        and a["launch_tick"]
        == last["launch"]["launch_tick"]
        == 18295630
        < last["raw_tick"]
        == 18295718,
        "victory timing",
    )
    cuts = rows("continuous/checkpoints.csv")
    require(len(cuts) == audit["confirmed_segments"] == 224, "checkpoints")
    require(
        audit["decision_sha256"] == EXPECTED_DECISIONS
        and audit["state"] == "identical",
        "audit",
    )
    pos, tick = 0, 751
    for r in cuts:
        require(
            int(r["First action (zero based)"]) == pos and int(r["Start tick"]) == tick,
            "order",
        )
        pos, tick = int(r["Last action"]) + 1, int(r["End tick"]) + 1
    require(pos == s["action"] + 1 == 115465 and tick == 18295719, "complete route")
    six, later = rows("endings/watch.csv"), rows("endings/follow-up.csv")
    require(
        [int(r["Launch counter"]) for r in six] == [0, 0, 1, 1, 1, 1], "six endings"
    )
    require(
        len(later) == 20 and sum(r["Outcome"] == "Launch" for r in later) == 17,
        "follow-up",
    )
    tests = rows("openings/tests.csv")
    totals = read("openings/summary.json")
    require(sum(r["Outcome"] == "Stopped" for r in tests) == totals["cut"], "cut count")
    require(
        sum(r["Outcome"] == "Finished assigned actions" for r in tests)
        == totals["actions_finished"]
        == totals["measured"] - totals["cut"],
        "trial count",
    )
    print(
        "Index consistent. One full practice win. Four of six endings and 17 of 20 follow-ups launched."
    )
    print(
        "Partial replays and checkpoint launches do not count as additional full wins."
    )


def detailed(folder):
    files = read("archives.json")
    for name, expected in files.items():
        f = folder / name
        require(
            f.is_file(), "Missing archive " + name + ". Use the full evidence bundle."
        )
        dig = hashlib.sha256()
        with f.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1048576), b""):
                dig.update(chunk)
        require(dig.hexdigest() == expected, "archive digest " + name)
    check(folder / "Continuous rocket evidence.zip")
    with (
        ZipFile(folder / "Six endings.zip") as z,
        ZipFile(folder / "Final part trials.zip") as follow,
    ):
        require(
            z.read("watch.csv") == (BASE / "endings/watch.csv").read_bytes(),
            "watch index",
        )
        require(
            json.loads(z.read("checkpoint.json"))["save_sha256"]
            == json.loads(follow.read("starting checkpoint.json"))["checkpoint"],
            "same start",
        )
        for r in rows("endings/watch.csv"):
            prefix = "panel-" + r["Panel"] + "/"
            flow = json.loads(z.read(prefix + "flows.jsonl").splitlines()[-1])
            won = r["Outcome"] == "Launch"
            require(
                flow["launched"] == int(won)
                and flow["rocket_parts"] == int(r["Parts"]),
                prefix,
            )
            if won:
                a = json.loads(z.read(prefix + "ascent.jsonl"))
                require(
                    a["finished"] and a["launch_tick"] == int(r["Victory tick"]), prefix
                )
            else:
                require(
                    prefix + "ascent.jsonl" not in z.namelist(), "unexpected ascent"
                )
        require(
            follow.read("Final part trials.csv")
            == (BASE / "endings/follow-up.csv").read_bytes(),
            "later trials",
        )
        for f in [
            "decision.txt",
            "flows.jsonl",
            "route.jsonl",
            "ascent.jsonl",
            "losses.jsonl",
        ]:
            require(
                z.read("panel-4/" + f) == follow.read("original/" + f), "control " + f
            )
        for name, sha in json.loads(follow.read("checksums.json")).items():
            require(
                hashlib.sha256(follow.read(name)).hexdigest() == sha,
                "follow-up " + name,
            )
    with ZipFile(folder / "Fast replay audit.zip") as z:
        require(
            z.read("Checkpoint turnover.csv")
            == (BASE / "openings/tests.csv").read_bytes(),
            "trial ledger",
        )
        for line in z.read("SHA256SUMS.txt").decode().splitlines():
            sha, name = line.split("  ", 1)
            require(hashlib.sha256(z.read(name)).hexdigest() == sha, "opening " + name)
        for r in rows("openings/replays.csv"):
            key = r["Replay"] + "/"
            verdict = json.loads(z.read(key + "matches.json"))
            require(
                verdict["result"]["checkpoint"] is None
                and verdict["result"]["state"] == "passed",
                key,
            )
            require(
                hashlib.sha256(z.read(key + "decision.txt")).hexdigest()
                == r["Decisions SHA256"],
                key,
            )
    print(
        "Full audit passed. Verified all four archive digests, checkpoint results and opening logs."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--full", action="store_true", help="also read the four raw log archives"
    )
    p.add_argument("--archives", type=Path, default=BASE / "archives")
    args = p.parse_args()
    index()
    if args.full:
        detailed(args.archives)
