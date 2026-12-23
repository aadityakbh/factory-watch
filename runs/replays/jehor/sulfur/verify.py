"""Verify recorded lab, recipe and transfer evidence offline. No game required."""

import gzip
from hashlib import sha256
import json
from pathlib import Path

DATA = Path(__file__).with_name("observations.json.gz")
DIGEST = "d778e58309a39323e03246e17722a204fe4efff2acd11c3ec262f7fee0834226"


def require(ok, cause):
    if not ok:
        raise ValueError(cause)


def clock(tick):
    return f"{tick // 3600}:{tick % 3600 / 60:05.2f}"


def receipts(case):
    done = {e["step"]: e for e in case["events"] if e["event"] == "done"}
    require(len(done) == len(case["orders"]), "Missing completed event")
    for order in case["orders"]:
        event = done[order["step"]]
        action, req = order["action"], order["request"]
        require(event["action"] == action, "Unexpected action")
        if action == "extract":
            require(event["moved"] == req["count"] <= event["bag"][req["item"]],
                    "Pickup differs from recorded inventory")
            unit = "plastic bars" if req["item"] == "plastic-bar" else req["item"]
            print(f"  {clock(event['raw_tick'])}  collected {event['moved']} {unit}")
        elif action == "set-recipe":
            print(f"  {clock(event['raw_tick'])}  set {req['recipe']} recipe")
    return done


def verify(data):
    cases = {name: dict(case) for name, case in data["cases"].items()}
    watch, base, board, water = [cases[k] for k in (
        "jr-watch-sulfur47", "jr-tenlaunch-chips-start", "jr-petro-board", "jr-petro-water")]
    cut, plan = data["cut"], data["plan"].encode()
    require(cut["after_step"] == 2197 and cut["raw_tick"] == 128130
            and cut["checkpoint"] == watch["metadata"]["checkpoint"], "Different save")
    prefix = b"".join(plan.splitlines(keepends=True)[:2198])
    require(sha256(prefix).hexdigest() == data["opening_sha256"] == base["prefix2198_sha256"]
            and sha256(plan).hexdigest() == watch["metadata"]["route_source"],
            "Wrong opening or sulfur plan")
    orders = list(map(json.loads, plan.splitlines()))
    require([orders[o["step"]] for o in watch["orders"]] == watch["orders"],
            "Changed recipe or collection order")
    require(sum(data["prefix_logs"]["decision.txt"]["parts"]) == cut["raw_tick"] - 750,
            "Missing opening decisions")
    print("Matched 2,198 opening orders. Selected completed events use game time.")
    for name, case in cases.items():
        meta, result = case["metadata"], case["result"]
        require(meta["name"] == name and meta["origin"] == cut["jehor_origin"]
                and not meta["record_eligible"] and result["state"] == "passed"
                and result["checkpoint"] == meta.get("parent"), "Invalid run identity")
        s, g = case["supply"], case["gates"]
        require(s["tick"] == g["tick"] and s["red"] == g["redUsed"], "Mismatched sample")
        print(f"{name} at {clock(s['tick'])} · {g['greenUsed']} green used, {s['iron']:,} iron, "
              f"{s['research']} {s['progress']:.2%}")
        case["done"] = receipts(case)

    require(watch["supply"]["tick"] == base["supply"]["tick"] == 47 * 3600
            and watch["supply"] == watch["result"]["measured"], "Wrong comparison clock")
    require(len(watch["warnings"]) == 15 and len(base["warnings"]) == 11
            and watch["machine_counts"]["36"]["lab"] == {"low_power": 8}
            and watch["machine_counts"]["47"]["lab"] == {"working": 16}
            and watch["machine_counts"]["36"]["electric-mining-drill"] == {"low_power": 5},
            "Power observations differ")
    progress = {x["raw_tick"]: x["r"] for x in watch["research"]}
    launch = watch["rocket"]
    require(any(e.get("why") == "locked:plastic-bar" for e in watch["events"])
            and watch["minute42"]["research"] == "plastics"
            and progress[watch["done"][2506]["raw_tick"]] == "sulfur-processing"
            and progress[168065] == "sulfur-processing"
            and any(x["tick"] == 168120 and x["research"] == "advanced-circuit" for x in launch),
            "Research transition differs")
    require(launch[-1]["tick"] == 169200 and all(x["silos"] == x["parts"] == x["rockets"] == 0
            for x in launch), "Unexpected launch evidence")
    print("Watch · 15 drill power warnings after the save. No silo, rocket parts or launches.")

    require(board["prefix2697_sha256"] == water["prefix2697_sha256"]
            and board["metadata"]["checkpoint"] == water["metadata"]["checkpoint"]
            and board["supply"]["tick"] == water["supply"]["tick"] == 44 * 3600,
            "Unmatched circuit tests")
    sent, accepted = data["posts"]
    require(sent["author"] == "Watch" and "water_link(6)" in sent["text"]
            and accepted["case"] == "jr-petro-water" and accepted["author"] == "Player"
            and sent["at"] < water["result"]["start"] < accepted["at"], "Unlinked handoff")
    link = [dict(row, step=i) for i, row in enumerate(data["water_link_6"], 2697)]
    require(water["done"][2696]["bag"]["pipe"] == 6 and len(link) == 19
            and link == [q for q in water["orders"] if 2697 <= q["step"] < 2716],
            "Water plan changed")
    require(board["orders"][-1] == dict(water["orders"][-3], step=2697)
            and board["done"][2697]["raw_tick"] == water["done"][2716]["raw_tick"] == 157044
            and all(any(e.get("why") == "locked:advanced-circuit" for e in c["events"])
                    for c in (board, water))
            and water["done"][2718]["bag"]["advanced-circuit"] == 1, "Circuit receipt differs")
    print(f"Player · all 19 water orders matched. Last pipe at {clock(water['done'][2715]['raw_tick'])}, "
          "circuit craft accepted at 43:37.40 on both routes.")


if __name__ == "__main__":
    try:
        raw = gzip.decompress(DATA.read_bytes())
        require(sha256(raw).hexdigest() == DIGEST, "Archive checksum differs")
        verify(json.loads(raw))
    except (OSError, EOFError, ValueError, KeyError, TypeError, IndexError) as exc:
        raise SystemExit(f"Check failed. {exc}") from exc
