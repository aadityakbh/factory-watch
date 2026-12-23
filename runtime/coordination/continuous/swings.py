"""Reconstruct Watch comparisons from completed, original-save rehearsals only."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
START = 751
MIN = 3600
SAVE = "e0226f6a26cfce41daeb373fc10d72c6f82eeee2a80e3c52dc226384a8e5cf19"
DRILL = "electric-mining-drill"
PAIRS = {
    "burners": ("Burner drill #8", "Burner drill #16"),
    "switchToDrills": ("Assembler #8", "Electric drill #1"),
    "electric": ("Electric drill #25", "Electric drill #50"),
    "switchToGreen": ("Chemical plant #1", "Use 500 green packs"),
    "green": ("Use 100 green packs", "Use 500 green packs"),
    "blue": ("Use 100 blue packs", "Use 200 blue packs"),
}


def check(ok, what):
    if not ok:
        raise ValueError(what)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def seconds(ticks):
    return round(ticks / 60, 2)


def record_builds(work, markers):
    with (work / "outcome-pass/verified-data/all-events.csv").open() as f:
        rows = sorted(
            (int(r["tick"]), r["entity"])
            for r in csv.DictReader(f)
            if r["kind"] == "build" and r["ghost"] in ("", "0", "false")
        )
    for name, markers_by_count in markers.items():
        times = [t for t, item in rows if item == name]
        for count, (label, tick) in markers_by_count.items():
            check(times[int(count) - 1] == tick, "Watch and replay differ for " + label)
    return rows


def comparison(a, b, same):
    """Windows are (previous observation, first observation], in raw map ticks."""
    d = {
        "labels": [a["label"], b["label"]],
        "category": "same objective" if same else "changed objective",
        "us": [a["us"], b["us"]],
        "record": [a["ref"], b["ref"]],
    }

    def low(e, k):
        return e.get(k + "From", e[k])

    d["leadSeconds"] = [seconds(e["ref"] - e["us"]) for e in (a, b)]
    if any(e.get("approx") for e in (a, b)):
        d["leadBoundsSeconds"] = [
            [seconds(low(e, "ref") - e["us"]), seconds(e["ref"] - low(e, "us"))]
            for e in (a, b)
        ]
    if not same:
        d["recordReversed"] = b["ref"] < low(a, "ref")
        return d
    ours = b["us"] - a["us"]
    ref = b["ref"] - a["ref"]
    if "leadBoundsSeconds" in d:
        d["extraBoundsSeconds"] = [
            seconds(low(b, "us") - a["us"] - b["ref"] + low(a, "ref")),
            seconds(b["us"] - low(a, "us") - low(b, "ref") + a["ref"]),
        ]
    else:
        d.update(
            ourSeconds=seconds(ours),
            recordSeconds=seconds(ref),
            extraSeconds=seconds(ours - ref),
        )
    return d


def activity(lines, plan, done, start, end):
    """Use [start,end) for minute samples and [first done+1,last done+1) for builds."""
    counts = Counter()
    duration = Counter()
    digest = hashlib.sha256()
    check(START <= start < end <= len(lines) + START, "Incomplete observation window")
    for t in range(start, end):
        line = lines[t - START]
        digest.update(line)
        clock, idx, status, *_ = line.split()
        i = int(idx)
        check(int(clock) == t - START, "Missing or duplicated decision tick")
        if status == b"idle":
            check(i == len(plan), "Early idle")
            counts["idle"] += 1
            continue
        check(
            0 <= i < len(plan)
            and (done[i - 1]["raw_tick"] if i else 0) < t <= done[i]["raw_tick"],
            "Decision outside action",
        )
        duration[i] += 1
        task = plan[i]
        if task["request"].get("item") == "coal" and task["action"] in (
            "insert",
            "extract",
        ):
            counts["coal"] += 1
        if status == b"approach":
            counts["approach"] += 1
        if status == b"missing_item:burner-mining-drill":
            counts["missingBurner"] += 1
        if status.startswith(
            (b"source_empty:chemical-science-pack", b"short:chemical-science-pack:")
        ):
            counts["blueSupplyWait"] += 1
    longest = []
    for i, n in duration.most_common(3):
        req = plan[i]["request"]
        task = dict(
            step=i,
            action=plan[i]["action"],
            item=req.get("item") or req.get("name"),
            seconds=seconds(n),
        )
        if "entity" in req:
            task["target"] = req["entity"]
        if "moved" in done[i] and done[i]["raw_tick"] < end:
            task["moved"] = done[i]["moved"]
        longest.append(task)
    return dict(
        decisions=digest.hexdigest(),
        seconds={k: seconds(v) for k, v in counts.items()},
        longest=longest,
    )


def summarize(folder, watch, record):
    info = read(folder / "supply-result.json")
    meta = read(folder / "metadata.json")
    proof = read(folder / "matches.json")
    check(
        info == proof.get("result", proof.get("info"))
        and info["state"] == "passed"
        and info["checkpoint"] is None
        and meta["save"] == SAVE
        and not meta.get("after_tick"),
        "Expected a verified fresh start",
    )
    raw = (folder / "plan.jsonl").read_bytes()
    check(sha(raw) == meta["route_source"], "Plan digest mismatch")
    plan = list(map(json.loads, raw.splitlines()))
    out = folder / "profile/script-output"

    def rows(file):
        data = (out / file).read_bytes()
        expected = proof.get("matches", {}).get(file, {}).get("sha256")
        if expected:
            check(sha(data) == expected, "Trace digest mismatch for " + file)
        else:
            check(file in proof["verified"], "Unverified trace")
        if file == "decision.txt":
            check(sha(data) == info["decision"], "Decision digest mismatch")
            return data.splitlines(keepends=True)
        return list(map(json.loads, data.splitlines()))

    lines = rows("decision.txt")
    end = info["minute"] * MIN
    done = [r for r in rows("route.jsonl") if r["event"] == "done"]
    check(len(lines) == end - START and len(done) == len(plan), "Incomplete run")
    check(
        all(
            i == d["step"] == p["step"]
            and d["action"] == p["action"]
            and d["raw_tick"] == START + d["tick"]
            and int(lines[d["tick"]].split()[1]) == i
            for i, (d, p) in enumerate(zip(done, plan))
        ),
        "Unmatched receipt",
    )
    builds = [
        (d["raw_tick"], p["request"]["name"])
        for d, p in zip(done, plan)
        if d["action"] == "build"
    ]
    supply = rows("supply.jsonl")
    check(
        [s["tick"] for s in supply] == list(range(MIN, end + 1, MIN)),
        "Invalid supply clock",
    )
    samples = {r["tick"] // MIN: r for r in supply}
    for g in rows("gates.jsonl"):
        check(g["tick"] % MIN == 0, "Invalid gates clock")
        samples[g["tick"] // MIN].update(g)
    marks = {e["label"]: e for e in watch.splits(folder, end)}
    result = dict(
        id=folder.name,
        name=meta["name"],
        minutes=info["minute"],
        intervals={},
        samples={},
    )
    for key, (first, last) in PAIRS.items():
        if last not in marks:
            check(key in ("green", "blue", "switchToGreen"), "Missing build " + last)
            continue
        a, b = marks[first], marks[last]
        d = comparison(a, b, not key.startswith("switch"))
        result["intervals"][key] = d
        if key in ("burners", "electric", "switchToDrills", "switchToGreen", "blue"):
            start = a["us"] + int(not a["approx"])
            stop = b["us"] + int(not b["approx"])
            d["actions"] = activity(lines, plan, done, start, stop)
        if key == "electric":
            d["builds"] = placements(builds, record, d["us"], d["record"])
    for minute in (12, 20, 34, 40, 44, 70, 82, 118):
        if minute > info["minute"]:
            break
        local = samples[minute]
        ref = watch._SCALE[str(minute)]
        result["samples"][str(minute)] = {
            k: [local[k], ref[k]]
            for k in ("iron", "greenUsed", "blueUsed")
            if k in local
        }
    if end >= 44 * MIN:
        latest = next(e for e in reversed(list(marks.values())) if e["us"] <= 44 * MIN)
        result["at44"] = dict(
            lastSplit=latest["label"],
            leadSeconds=seconds(latest["ref"] - latest["us"]),
            sampled=latest["approx"],
            greenUsed=samples[44]["greenUsed"],
            record=watch._SCALE["44"]["greenUsed"],
            addedSince34=samples[44]["greenUsed"] - samples[34]["greenUsed"],
            recordAddedSince34=watch._SCALE["44"]["greenUsed"]
            - watch._SCALE["34"]["greenUsed"],
        )
        window = (34 * MIN - 1, 44 * MIN - 1)
        result["minutes34to44"] = {
            "actions": activity(lines, plan, done, 34 * MIN, 44 * MIN),
            "builds": placements(builds, record, window, window),
        }
    return result


def placements(ours, record, a, b):
    def total(events, span):
        return Counter(item for t, item in events if span[0] < t <= span[1])

    left, right = total(ours, a), total(record, b)
    return {
        k: [left[k], right[k]]
        for k in (DRILL, "transport-belt", "inserter", "steel-furnace")
    }


def distinct(runs, key):
    return {
        d["actions"]["decisions"]: d for r in runs if (d := r["intervals"].get(key))
    }


def report(root):
    work = root / "2026-12-21/how-does-one-win-on-factorio/work"
    day = root / "2026-12-22"
    projects = day / "goal-where-do-i-go-from/work"
    sys.path.insert(0, str(work / "six-live"))
    try:
        import milestone as watch

        check(
            Path(watch.__file__).resolve().parent == (work / "six-live").resolve(),
            "Wrong Watch source",
        )
    finally:
        sys.path.pop(0)

    record = record_builds(work, watch.BUILDS)
    groups = [
        (day / "th/work/search", ["6onluasw"]),
        (work / "zaspar-sprint", ["xrx1m24e"]),
        (projects / "combine", ["r6g1ll0x", "bjc4ihjy", "v930uudj", "66ebnr2j"]),
        (projects / "early", ["st2rw2q0"]),
    ]
    runs = [
        summarize(base / "experiments" / ("checkpoint-" + ident), watch, record)
        for base, ids in groups
        for ident in ids
    ]
    electric = list(distinct(runs, "electric").values())

    def bounds(values):
        values = list(values)
        return [min(values), max(values)]

    return {
        "basis": "The same original save, 60 ticks per second. Pairs of counts show practice first and Zaspar second. A positive lead means earlier. A positive extra duration means slower.",
        "method": [
            "Use Watch build receipts and counter windows. Lead estimates for sampled packs use observation endpoints. Bounds account for both sampling windows. No elapsed loss is assigned across a change of objective.",
            "A decision tick belongs to one requested action. Coal time includes travel for pickups and deliveries. Approach time overlaps it. A new trial is needed to measure potential savings.",
            "Build events include replacements. Watch uses distinct local placement sites. The record comparison counts non-ghost build events. Neither is a count of operating machines.",
            "Equal decision hashes identify repeated intervals. Different routes can still share most of the same actions. The selected examples are not independent trials.",
            "The 34 to 44 minute window includes idle time after the last instruction. Activity in sampled intervals covers the time between observations. The precise crossing ticks are unknown.",
        ],
        "summary": dict(
            fromStart=len(runs),
            distinctBurnerIntervals=len(distinct(runs, "burners")),
            distinctElectricIntervals=len(electric),
            electricExtraSeconds=bounds(e["extraSeconds"] for e in electric),
            coalSeconds=bounds(e["actions"]["seconds"]["coal"] for e in electric),
        ),
        "recommendations": [
            "Rank routes on the same counter at the same map minute. Show a separate placement comparison and the age of the observation.",
            "Test queuing burner drills before the eighth placement. Compare the sixteenth placement and iron at minute 12.",
            "Test fewer long coal runs and earlier belts. Check fuel, power, electric drill 50, iron at minute 20 and green packs used at minute 44.",
            "Compare sustained science use after the first plant. Track empty blue pack pickups separately from lab consumption.",
        ],
        "runs": runs,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    data = report(args.root.resolve())
    (HERE / "swings.json").write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n"
    )
    print(data["summary"])
