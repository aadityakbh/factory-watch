"""Reconstruct the twelve-lab comparison from completed orders and minute readings."""

from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path

DIGEST = "ea8caecaca4219f217ace29f93f3b8336520b89b9b808a9c5945d1d11f302f91"
RED, GREEN = "automation-science-pack", "logistic-science-pack"


def require(test, reason):
    if not test:
        raise ValueError(reason)


def deposits(orders, minute, item):
    """Count completed transfers after the save, grouped by lab site."""
    amounts = Counter()
    for _, tick, action, request, moved, entity in orders:
        if tick < minute * 3600 and action == "insert" and request["item"] == item:
            require(entity == "lab" and moved > 0, "Unexpected lab delivery")
            site = request["entity"]
            amounts[site["x"], site["y"]] += moved
    return amounts


def read_evidence():
    raw = gzip.decompress(Path(__file__).with_name("twelve.json.gz").read_bytes())
    require(sha256(raw).hexdigest() == DIGEST, "Twelve-lab evidence changed")
    data = json.loads(raw)
    steel = {}
    for n, row in enumerate(data["jehor_steel"], 1):
        require((row["player"], row["item"], row["flow"]) == ("JeHor", "steel-plate", "produced")
                and int(row["start_min"]) == 2 * n - 2 and int(row["end_min"]) == 2 * n,
                "Wrong steel reference interval")
        steel[2 * n] = steel.get(2 * n - 2, 0) + int(row["count"])
        require(steel[2 * n] == int(row["cumulative"]), "Steel reference total differs")

    return data["attempts"], steel


def show_samples(attempts, reference, steel, opening):
    print("\nTwelve labs on the same saved opening. Each pair shows practice / JeHor.")
    print("Plan     Min   Red used  Green used  Steel made  Iron made    Labs working")
    for label, study in attempts.items():
        meta, result, orders = study["metadata"], study["result"], study["orders"]
        require(meta["name"] == "jr-watch-" + label and result["state"] == "passed"
                and result["checkpoint"] == opening["result"]["checkpoint"] == meta["parent"]
                and meta["checkpoint"] == opening["checkpoint"]["checkpoint"]
                and meta["origin"] == opening["metadata"]["origin"] and not meta["record_eligible"]
                and result["measured"] == study["supply"][-1], "Different checkpoint or result")
        require([o[0] for o in orders] == list(range(784, result["step"] + 1))
                and orders[-1][1] == result["last_tick"], "Unexpected action sequence")
        feeds = Counter()
        for _, _, action, request, moved, entity in orders:
            if action == "insert" and request["item"] == "iron-plate" and entity == "stone-furnace":
                site = request["entity"]
                feeds[site["x"], site["y"]] += moved
        require(len(feeds) == 10 and set(feeds.values()) == {60}, "Changed steel supply")
        samples = zip(study["supply"], study["gates"], study["statuses"], strict=True)
        for n, (s, g, states) in enumerate(samples, 20):
            delivered = sum(deposits(orders, n, GREEN).values())
            require(s["tick"] == g["tick"] == states["tick"] == n * 3600
                    and s["red"] == g["redUsed"] and g["greenUsed"] <= delivered <= g["green"]
                    and s["mining"] == states["electric-mining-drill"].get("working", 0),
                    f"{label} has inconsistent readings at minute {n}")
            if n not in (26, 28, 30):
                continue
            labs = states["lab"]
            require(sum(labs.values()) == 12, f"{label} lab count changed")
            other = reference[str(n)]
            values = [(s["red"], other["redUsed"]), (g["greenUsed"], other["greenUsed"]),
                      (g["steelMade"], steel[n]), (s["iron"], other["iron"])]
            pairs = [f"{x}/{y}" for x, y in values]
            print(f"{label:<8} {n:>3}   {pairs[0]:<10}{pairs[1]:<12}{pairs[2]:<12}"
                  f"{pairs[3]:<13}{labs.get('working', 0)}/12")


def requests(plan, start, stop=None):
    """Compare orders independently of their recorded completion clocks."""
    return [(action, request) for step, _, action, request, _, _ in plan
            if step >= start and (stop is None or step < stop)]


def compare(reference, opening):
    attempts, steel = read_evidence()
    show_samples(attempts, reference, steel, opening)
    split, align, third = [attempts[k]["orders"] for k in ("split28", "align", "third")]

    require(requests(split, 784, 1817) == requests(align, 784, 1817)
            and requests(split, 1823) == requests(align, 1829), "Unexpected control changes")
    east = {(x, y) for x in (9, 12, 15) for y in (21, 25)}
    before, after = [deposits(plan, 28, RED) for plan in (split, align)]
    greens = deposits(align, 28, GREEN)
    require(greens == deposits(split, 28, GREEN) and len(greens) == 12 and sum(greens.values()) == 192
            and sum(before.values()) == sum(after.values()) == 366
            and all(after[k] - before[k] == (1 if k in east else -1) for k in greens)
            and all((before[k], after[k], greens[k]) == (16, 17, 17) for k in east),
            "Redistribution of six red packs differs")
    require(requests(align, 784, 1543) == requests(third, 784, 1543)
            and requests(align, 1543, 1544) != requests(third, 1543, 1544),
            "Unexpected extension branch point")

    def science(label, minute):
        return attempts[label]["gates"][minute - 20]

    control, changed = science("split28", 28), science("align", 28)
    require(all(changed[k] - control[k] == 6 for k in ("greenUsed", "redUsed"))
            and control["green"] == changed["green"] == changed["greenUsed"] == 192,
            "Observed gain from redistribution differs")
    delivered = sum(deposits(third, 30, GREEN).values())
    final = science("third", 30)
    require(delivered == final["green"] == 288 and delivered - final["greenUsed"] == 48,
            "Third batch supply or use differs")
    print("Six eastern labs went from 16 to 17 red packs each. Green deliveries stayed at 192.")
    gain = final["greenUsed"] - science("third", 28)["greenUsed"]
    target = reference["30"]["greenUsed"] - reference["28"]["greenUsed"]
    print(f"From 28 to 30 min the third plan used {gain} more green packs. JeHor used {target}.")
    print(f"Third batch at 30 min had {delivered} green delivered, {final['greenUsed']} used, "
          f"{delivered - final['greenUsed']} unused. No continuous twelve-lab replay verified.")
