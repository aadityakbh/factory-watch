"""Check the portable JeHor checkpoint observations. No game, network or packages."""

from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
import runpy
from pathlib import Path


HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parents[2] / "runtime/watch/desktop/jehor-scale.json"
RECEIPT = "44545f4e543bb866075e56d459e13eb62c3b04037d778dfca8661ff5ab965860"
GREEN, RED = "logistic-science-pack", "automation-science-pack"
BELT, ARM = "transport-belt", "inserter"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked(path, expected):
    data = path.read_bytes()
    if path.suffix == ".gz":
        data = gzip.decompress(data)
    require(sha256(data).hexdigest() == expected, f"Checksum mismatch for {path.name}")
    return data


def check_run(receipt):
    meta, run, cut = (receipt[k] for k in ("metadata", "result", "checkpoint"))
    require(meta["name"] == "jr-watch-reserve" and run["id"] == "checkpoint-559ugbng"
            and run["state"] == "passed" and run["protected"] and run["minute"] == 26
            and not meta["record_eligible"], "Wrong practice attempt")
    require(meta["parent"] == run["checkpoint"] == "checkpoint-k9gwyynk"
            and meta["checkpoint"] == cut["checkpoint"]
            and meta["origin"] == meta["save"] == cut["source"] == cut["start_sha"]
            and meta["after_tick"] == cut["raw_tick"] == 39629
            and meta["after_step"] == cut["after_step"] == 783, "Wrong save lineage")
    require(meta["route_source"] == receipt["files"]["plan.jsonl.gz"]
            and run["decision"] == receipt["decisions"][run["id"]]["sha256"],
            "Plan or decision digest differs")
    return run


def transfers(plan, events, machines):
    # Requested amounts and planning annotations can differ from actual transfers.
    pickups, inputs, labs = Counter(), defaultdict(Counter), defaultdict(Counter)
    recipes = set()
    for i, (order, event) in enumerate(zip(plan, events, strict=True)):
        action, request = order["action"], order["request"]
        require(order["step"] == event["step"] == event["source_step"] == i
                and event["action"] == action and event["tick"] + 751 == event["raw_tick"],
                f"Plan mismatch at step {i}")
        if action == "set-recipe" and request.get("recipe") == GREEN:
            recipes.add((request["x"], request["y"]))
        if action not in ("extract", "insert") or request["item"] not in (ARM, BELT, RED, GREEN):
            continue
        xy = request["entity"]
        site = xy["x"], xy["y"]
        item, n = request["item"], event["moved"]
        if action == "extract":
            pickups[item] += n
            if item == GREEN:
                inputs[site][GREEN] += n
        elif item in (ARM, BELT):
            inputs[site][item] += n
        else:
            labs[site][item] += n
    require((pickups[ARM], pickups[BELT]) == (103, 120), "Unexpected chest withdrawals")
    lab_sites = {(m["x"] - 0.5, m["y"] - 0.5) for m in machines if m["name"] == "lab"}
    require(len(inputs) == 8 and inputs.keys() == recipes
            and all(v == {ARM: 12, BELT: 12, GREEN: 12} for v in inputs.values()),
            "Green assembler input or output mismatch")
    require(len(labs) == 6 and labs.keys() == lab_sites
            and all(v[GREEN] == 16 and v[RED] >= 16 for v in labs.values()),
            "Missing paired lab deliveries")
    print(f"Collected {pickups[ARM]} inserters and {pickups[BELT]} belts. "
          f"{len(inputs)} assemblers supplied {pickups[GREEN]} green packs to {len(labs)} labs.")


def main():
    receipt = json.loads(checked(HERE / "receipt.json", RECEIPT))
    run = check_run(receipt)
    ref = json.loads(checked(REFERENCE, receipt["reference_sha256"]))
    data = {name: checked(HERE / name, digest) for name, digest in receipt["files"].items()}

    def rows(name):
        return list(map(json.loads, data[name].splitlines()))

    prefix = b"".join(data["plan.jsonl.gz"].splitlines(keepends=True)[:784])
    require(sha256(prefix).hexdigest() == receipt["parent_prefix_sha256"], "Opening changed")
    actions = rows("prefix-route.jsonl.gz") + rows("route.jsonl.gz")
    done = [a for a in actions if a["event"] == "done"]
    ticks = [a["raw_tick"] for a in done]
    require(len(done) == run["step"] + 1 == 1597 and ticks == sorted(set(ticks))
            and ticks[783:785] == [39629, 39630] and ticks[-1] == run["last_tick"],
            "Missing actions or wrong save boundary")
    supply, machines, gates = rows("supply.jsonl"), rows("machines.jsonl.gz"), rows("gates.jsonl")
    require(len(supply) == len(machines) == 26 and len(gates) == 7
            and supply[-1] == run["measured"], "Incomplete minute observations")
    transfers(rows("plan.jsonl.gz"), done, machines[-1]["machines"])
    print("Each pair shows practice / JeHor. Dashes indicate missing samples.")
    print("Game minute   Red used     Green used   Iron made    Gears made   Drills made")
    states = {}
    for minute, (s, m) in enumerate(zip(supply, machines), 1):
        tick = minute * 3600
        require(s["tick"] == m["tick"] == tick and s["step"] == sum(t < tick for t in ticks),
                f"Order count or clock differs at minute {minute}")
        states[minute] = Counter((x["name"], x["status"]) for x in m["machines"])
        if minute >= 11:
            require(states[minute]["electric-mining-drill", "working"] == s["mining"],
                    f"Mining mismatch at minute {minute}")
        green = "—"
        if minute >= 20:
            g = gates[minute - 20]
            require(g["tick"] == tick and g["redUsed"] == s["red"] and g["greenUsed"] <= g["green"],
                    f"Science mismatch at minute {minute}")
            green = g["greenUsed"]
        if minute % 2 == 0:
            other = ref[str(minute)]
            pairs = [f"{s['red']}/{other['redUsed']}", f"{green}/{other['greenUsed']}"]
            pairs.extend(f"{s[k]}/{other[k]}" for k in ("iron", "gears", "drills"))
            line = " ".join(f"{p:<12}" for p in pairs).rstrip()
            print(f"{minute:>11}   {line}")
    alerts = data["power-gap.txt"].splitlines()
    print(f"At 21 min, {states[21]['lab','low_power']} labs reported low power. "
          f"At 24 min, {supply[23]['mining']} of {supply[23]['installed']} drills were mining.")
    final, state, s = gates[-1], states[26], supply[-1]
    require(final["green"] == 96 and final["greenUsed"] == 84, "Unexpected green pack totals")
    blocked = state["electric-mining-drill", "waiting_for_space_in_destination"]
    print(f"At 26 min, {final['green']} green packs made, {final['greenUsed']} used. "
          f"{state['lab','working']} labs working. Engine research {s['progress']:.2%}.")
    print(f"{s['powered']}/{s['installed']} drills had energy, {s['mining']} mining, "
          f"{blocked} blocked. {state['stone-furnace','full_output']} full furnace outputs.")
    print(f"{len(alerts)} one-second power warnings. Checked {len(done):,} completed orders "
          "across a save boundary. No continuous replay or launch verified.")

    runpy.run_path(str(HERE / "twelve.py"))["compare"](ref, receipt)


if __name__ == "__main__":
    try:
        main()
    except (OSError, EOFError, ValueError, KeyError, TypeError, IndexError) as exc:
        raise SystemExit(f"Check failed. {exc}") from exc
