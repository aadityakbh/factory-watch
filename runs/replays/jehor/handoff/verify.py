"""Recheck the 34-minute handoff from the two files in this directory."""

import gzip
from hashlib import sha256
import json
from pathlib import Path

DATA = Path(__file__).with_name("evidence.json.gz")
DIGEST = "7b911f2aa5e881896d74075a88cd93519570b7659ac39c00afed9b2f6ad7ba67"
PREFIX = 2068


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(text):
    return sha256(text.encode()).hexdigest()


def check_trial(case, opening, cut):
    meta, result = case["metadata"], case["result"]
    require(meta["checkpoint"] == cut["checkpoint"] and meta["origin"] == cut["source"]
            and meta["parent"] == result["checkpoint"] == "checkpoint-ncxakpgz"
            and result["state"] == "passed" and not meta["record_eligible"], "Different save")
    require(digest(opening + case["tail"]) == meta["route_source"], "Different opening or plan")
    for name in ("supply", "gates"):
        require(digest(case[name]) == case[name + "_sha256"], f"Changed {name}")
    orders = list(map(json.loads, case["tail"].splitlines()))
    for n, (row, event) in enumerate(zip(orders, case["events"], strict=True), PREFIX):
        require(n == row["step"] == event[0] and row["action"] == event[2], "Action mismatch")
    require(case["events"][-1][:2] == [result["step"], result["last_tick"]], "Wrong last action")
    supply = json.loads(case["supply"].splitlines()[-1])
    gates = json.loads(case["gates"].splitlines()[-1])
    require(supply == result["measured"] and supply["tick"] == gates["tick"] == 122400
            and supply["installed"] == 13 and supply["mining"] == 12, "Wrong cutoff")
    bag = case["inventory"]
    print(f"{meta['name']:<20} {result['last_tick']:>6} {supply['copper']:>8} "
          f"{bag['copper-plate']:>7} {bag['coal']:>6} {gates['steelMade']:>6} "
          f"{gates['greenUsed']:>6} {supply['iron']:>6}")
    return [{k: v for k, v in row.items() if k != "step"} for row in orders]


def verify(data):
    cases, full = data["cases"], data["full"]
    opening, source = data["opening"], data["source"]
    require(len(opening.splitlines()) == source["proof"]["commands"] == PREFIX
            and digest(opening) == source["metadata"]["route_source"], "Wrong shared plan")
    print("At minute 34       Last tick  Cu made   Cu bag   Coal  Steel  Green   Iron")
    orders = {k: check_trial(case, opening, data["checkpoint"]) for k, case in cases.items()}
    # Compare all request fields, including movement targets. Only step numbers may shift.
    insert = 2114 - PREFIX
    block = orders["metals"][insert:insert + 20]
    require(orders["gears"] == orders["metals"][:insert] + orders["metals"][insert + 20:],
            "The control changed outside the copper trip")
    for key, step in (("metals", 2114), ("west34", 2091), ("hot34", 2165)):
        i = step - PREFIX
        require(orders[key][i:i + 20] == block, f"Different copper orders in {key}")
        moved = [event[3] for event in cases[key]["events"][i:i + 20]]
        require(moved[:10] == [9] * 10 and sum(moved[10:]) == 464, "Transfer amounts differ")
    require(all(row["action"] == "insert" and row["request"]["item"] == "coal"
                and row["observed"]["entity"] == "burner-mining-drill" for row in block[:10])
            and all(row["action"] == "extract" and row["request"]["item"] == "copper-plate"
                    for row in block[10:]), "Wrong transfer type")
    gears, metals = cases["gears"], cases["metals"]
    require([e[1:] for e in gears["events"][insert:]] ==
            [e[1:] for e in metals["events"][insert + 20:]], "Different completion ticks")
    for trial, step in ((gears, 2114), (metals, 2134)):
        require(any(i == step and why == "source_empty:inserter" for i, _, why in trial["waits"]),
                "Missing inserter wait")
    a, b = gears["inventory"], metals["inventory"]
    require(a["coal"] - b["coal"] == 90 and b["copper-plate"] - a["copper-plate"] == 464,
            "Inventory difference changed")
    require(gears["gates"] == metals["gates"], "Research readings differ")
    plates = [row["copper"] for row in map(json.loads, metals["supply"].splitlines())]
    extra = plates[-1] - gears["result"]["measured"]["copper"]
    require(metals["events"][insert + 19][1] < 33 * 3600 and extra == 194,
            "Changed copper pickup time or output")
    stored = 464 - (plates[-2] - plates[-3])
    require(stored == 420, "Different lower bound for previously produced copper")
    for key, amount in (("west34", 15), ("hot34", 20)):
        inputs = [event[3] for row, event in zip(orders[key], cases[key]["events"], strict=True)
                  if row["action"] == "insert" and row["request"]["item"] == "iron-plate"
                  and row["observed"].get("entity") == "stone-furnace"]
        require(inputs == [amount] * 10, "Changed steel budget")
    proof = full["proof"]
    require(proof["suffix"] == metals["result"]["id"] and not full["result"]["checkpoint"]
            and proof["id"] == full["result"]["id"] and proof["commands"] == 2155
            and full["metadata"]["route_source"] == metals["metadata"]["route_source"]
            and full["result"]["measured"] == metals["result"]["measured"]
            and full["result"]["last_tick"] == metals["result"]["last_tick"] == 120800,
            "Original replay differs")
    for name in ("supply", "gates"):
        filename = name + ".jsonl"
        require(digest(data[filename] + metals[name]) == proof["files"][filename]["sha256"],
                f"Replay mismatch in {filename}")
    require(full["gate"] == json.loads(metals["gates"].splitlines()[-1])
            and full["gate"]["greenUsed"] == 466, "Replay science differs")
    require(proof["files"]["decision.txt"]["sha256"] == full["result"]["decision"]
            and proof["files"]["decision.txt"]["full"] == 121649, "Decision receipt differs")
    print(f"From-start proof {proof['id']} matched {proof['commands']:,} orders, "
          f"final tick {full['result']['last_tick']:,} and {full['gate']['greenUsed']} green used.")
    print("Matched 20 copper orders across three plans. The control and metals routes "
          "finished their last 21 orders at identical ticks.")
    print(f"Of the 464 plates collected, at least {stored} existed by minute 32. "
          f"Net extra copper production at minute 34 was {extra}.")
    print("Rebuilt both minute logs against the metals replay. Other logs have digests only.")


if __name__ == "__main__":
    try:
        raw = gzip.decompress(DATA.read_bytes())
        require(sha256(raw).hexdigest() == DIGEST, "Evidence checksum differs")
        verify(json.loads(raw))
    except (OSError, EOFError, ValueError, KeyError, TypeError, IndexError) as exc:
        raise SystemExit(f"Check failed. {exc}") from exc
