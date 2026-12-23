"""Check the evidence archive independently. Uses the Python standard library only."""

import csv
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

EXPECTED_START = "e0226f6a26cfce41daeb373fc10d72c6f82eeee2a80e3c52dc226384a8e5cf19"
EXPECTED_DECISIONS = "3bcc88d83358893da2506ea40c35c31261aab2d2dd3b7fba90014e786b8c1957"


def require(test, reason):
    if not test:
        raise ValueError(reason)


def check(zpath):
    with zipfile.ZipFile(zpath) as z:

        def js(p):
            return json.loads(z.read(p))

        expected = js("checksums.json")
        require(
            len(set(z.namelist())) == len(z.namelist()) == len(expected) + 1
            and set(z.namelist()) == set(expected) | {"checksums.json"},
            "archive index",
        )
        for name, h in expected.items():
            if name == "game/decision.txt":
                continue
            with z.open(name) as f:
                dig = hashlib.sha256()
                while b := f.read(1048576):
                    dig.update(b)
                require(h == dig.hexdigest(), "checksum " + name)
        s = js("from-start.json")
        audit = js("decision-audit.json")
        require(
            s["state"] == "completed"
            and s["start_sha"] == EXPECTED_START
            and s["parts"] == 100
            and s["launches"] == 1,
            "completed original start",
        )
        require(
            audit["id"] == s["id"]
            and audit["state"] == "identical"
            and audit["confirmed_segments"] == 224,
            "decision audit",
        )
        seg = list(
            csv.reader(io.StringIO(z.read("Rocket replay checkpoints.csv").decode()))
        )[1:]
        dig = hashlib.sha256()
        tick = 750
        offset = 0
        idx = 0
        with z.open("game/decision.txt") as f:
            for row in seg:
                start_i, end_i, start, end, count, limit = map(int, row[:6])
                require(
                    start_i == idx
                    and start == tick + 1
                    and end - start + 1 == count
                    and limit > offset,
                    "segment bounds",
                )
                b = f.read(limit - offset)
                require(
                    len(b) == limit - offset and b.count(b"\n") == count, "segment size"
                )
                dig.update(b)
                require(dig.hexdigest() == row[7], "checkpoint digest " + str(start_i))
                offset = limit
                tick = end
                idx = end_i + 1
            require(f.read(1) == b"" and len(seg) == 224, "complete segments")
        require(
            dig.hexdigest()
            == audit["decision_sha256"]
            == expected["game/decision.txt"]
            == EXPECTED_DECISIONS,
            "full digest",
        )
        require(
            tick == s["raw_tick"] == audit["matched_through"] == 18295718
            and s["verified_prefix_ticks"] == tick - 750,
            "final tick",
        )
        require(
            idx == 115465 and idx == s["action"] + 1 == s["last"] + 1, "action count"
        )
        plan = json.loads(
            z.read("actor/route.lua").split(b"[=[", 1)[1].rsplit(b"]=]", 1)[0]
        )["moves"]
        require(len(plan) == idx, "plan length")
        paid = {}
        prev = 750
        n = 0
        won = 0
        with z.open("game/route.jsonl") as f:
            for line in f:
                a = json.loads(line)
                i = a["step"]
                op = plan[i]
                r = op["request"]
                require(
                    a["raw_tick"] >= prev
                    and i == n
                    and op["step"] == i
                    and a["action"] == op["action"],
                    "order " + str(i),
                )
                prev = a["raw_tick"]
                if a["event"] == "done":
                    n += 1
                    last = a
                    if (
                        a["action"] == "insert"
                        and op.get("observed", {}).get("entity") == "rocket-silo"
                    ):
                        item = r["item"]
                        paid[item] = paid.get(item, 0) + a["moved"]
                    if a["action"] == "launch-rocket":
                        won += 1
                else:
                    require(a["event"] in ("wait", "resize"), "action outcome")
        require(
            n == idx
            and won == 1
            and last["action"] == "launch-rocket"
            and last["raw_tick"] == tick,
            "single launch",
        )
        require(
            paid
            == {
                "processing-unit": 1000,
                "rocket-fuel": 1000,
                "low-density-structure": 1000,
            },
            "rocket ingredients",
        )
        asc = js("game/ascent.jsonl")
        with z.open("game/flows.jsonl") as f:
            for line in f:
                pass
            flow = json.loads(line)
        launch = last["launch"]
        require(
            flow["rocket_parts"] == 100
            and flow["silo"]
            and flow["launched"] == 1
            and flow["step"] == last["step"] == asc["step"],
            "production",
        )
        require(
            asc["finished"] is True
            and launch["finished"] is True
            and asc["silo"] == launch["silo"]
            and launch["rockets"] == 1,
            "native victory",
        )
        require(
            asc["launch_tick"] == launch["launch_tick"] == 18295630
            and asc["order_tick"] < asc["launch_tick"] < tick,
            "launch timing",
        )
        log = z.read("engine-excerpt.txt")
        require(
            log.count(b"ROUTE_BEGIN") == 1
            and b"Test passed at tick" in log
            and b"ROUTE_END" in log
            and b"RESTORE" not in log,
            "engine output",
        )
        print(
            f"{n:,} actions, {tick - 750:,} tick decisions, {len(seg)} segments, 100 parts, one launch. Evidence consistent."
        )


if __name__ == "__main__":
    check(
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).with_name("Continuous rocket evidence.zip")
    )
