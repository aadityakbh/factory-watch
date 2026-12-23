"""Target the duplicated boiler-chest walk between drills 25 and 50."""

import argparse
from copy import deepcopy
import hashlib
import json
from itertools import islice
from pathlib import Path
import sys

SOURCE = "checkpoint-6onluasw"
PLAN = "fe6d9ee73f54559372d2224f740b594f7dea1ee79b5c0f817285784eda2fbf4d"
SAVE = "81956036d3f6ca08520ef53ba819360bab03123bda3e0b15169fa4300c40d888"
CHECKPOINT = "checkpoint-pafbzfzf"
OUTPUT = Path(__file__).with_name("coal-result.json")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lines(path):
    with path.open("rb") as f:
        return [json.loads(x) for x in f if x.endswith(b"\n")]


def make(base, first_wire, stone_first=False):
    """Defer the first two deposits until the next visit to their exact chests."""
    rows = deepcopy(base[:1988])
    for early, later, y in ((1123, 1168, 37), (1124, 1167, 41)):
        a, b = (rows[i]["request"] for i in (early, later))
        require(
            a == dict(entity=dict(x=-26, y=y), item="coal", count=33)
            and b == dict(a, count=41),
            "unexpected boiler deliveries",
        )
        b["count"] += a["count"]
    # Earlier visits find less cable in the machines than at tick 53451.
    for i in (1139, 1141):
        require(rows[i]["request"]["item"] == "copper-cable", "wrong wire target")
        rows[i]["request"]["count"] = first_wire
    if stone_first:
        require(
            all(a["request"]["item"] == "stone" for a in rows[1145:1147]),
            "unexpected quarry",
        )
        rows = rows[:1130] + rows[1145:1147] + rows[1130:1145] + rows[1147:]
    del rows[1123:1125]
    return [dict(r, step=i) for i, r in enumerate(rows)]


def capped(base):
    """Second pass. Use the actual 150 and 152 cable pickups, leaving room in the machines."""
    plan = make(base, 150)
    # Indices refer to the source plan, before removing the pair of early deposits.
    for i, n in (
        (1137, 75),
        (1138, 75),
        (1140, 88),
        (1142, 88),
        (1330, 90),
        (1331, 90),
    ):
        cmd = plan[i - 2]
        require(
            cmd["action"] == "insert"
            and cmd["request"]["item"] in ("iron-plate", "copper-plate"),
            "wrong refill",
        )
        cmd["request"]["count"] = n
    return plan


def measured(folder, plan):
    out = folder / "profile/script-output"
    events = lines(out / "route.jsonl")
    done = {r["step"]: r for r in events if r["event"] == "done"}
    drills = [
        a["step"]
        for a in plan
        if a["action"] == "build" and a["request"]["name"] == "electric-mining-drill"
    ]
    ticks = {str(n): done.get(drills[n - 1], {}).get("raw_tick") for n in (25, 50)}
    result = dict(id=folder.name, drillTicks=ticks, minutes={})
    # Sum first wait to completion per step. This includes any transfer time.
    spans = {}
    for event in events:
        i = event["step"]
        if event["event"] == "wait" and 1122 < i < drills[49] and i in done:
            why = event["why"].split(":")
            if why[0] in {"short", "transfer_blocked", "full"}:
                spans.setdefault(i, (why[1], done[i]["raw_tick"] - event["raw_tick"]))
    result["waitToDoneTicks"] = {
        item: sum(n for k, n in spans.values() if k == item)
        for item in ("coal", "iron-plate", "copper-plate")
    }
    deposits = []
    for i in range(1123, 1169):
        a = plan[i]
        req = a["request"]
        target = req.get("entity", {})
        if (
            a["action"] == "insert"
            and req.get("item") == "coal"
            and target.get("x") == -26
            and target["y"] in (37, 41)
            and i in done
        ):
            deposits.append(
                dict(
                    step=i,
                    y=target["y"],
                    moved=done[i]["moved"],
                    tick=done[i]["raw_tick"],
                )
            )
    result["deposits"] = deposits
    for minute in (20, 22, 24):
        t = minute * 3600

        def sample(name):
            path = out / (name + ".jsonl")
            if path.is_file():
                return next((q for q in lines(path) if q["tick"] == t), None)

        s, g = sample("supply"), sample("gates")
        if s and g:
            result["minutes"][str(minute)] = dict(
                {
                    k: s[k]
                    for k in (
                        "iron",
                        "powered",
                        "mining",
                        "installed",
                        "copper",
                        "circuits",
                    )
                },
                greenUsed=g["greenUsed"],
            )
    gap = out / "power-gap.txt"
    result["powerGapSamples"] = (
        sum(
            51456 <= int(line.split()[0]) <= 86400
            for line in gap.read_text().splitlines()
        )
        if gap.exists()
        else 0
    )
    return result


def assess(control, trial):
    if trial.get("state") != "passed" or not trial["drillTicks"]["50"]:
        return
    require(
        trial["drillTicks"]["25"] == control["drillTicks"]["25"], "drill 25 changed"
    )
    trial["savedTicks"] = control["drillTicks"]["50"] - trial["drillTicks"]["50"]
    trial["delta"] = {
        minute: {k: trial["minutes"][minute][k] - v for k, v in current.items()}
        for minute, current in control["minutes"].items()
    }
    trial["noRegression"] = trial["powerGapSamples"] <= control[
        "powerGapSamples"
    ] and all(v >= 0 for x in trial["delta"].values() for v in x.values())


def verify_prefix(src, folder):
    # All runs descend from the same 12-minute checkpoint. The first change
    # follows step 1122. Compare every intervening move and tick directly.
    def prefix(d, first_tick):
        out = d / "profile/script-output"
        events = [e for e in lines(out / "route.jsonl") if 887 < e["step"] <= 1122]
        with (out / "decision.txt").open("rb") as stream:
            decisions = b"".join(islice(stream, 43259 - first_tick, 51465 - first_tick))
        require(decisions.count(b"\n") == 8206 and len(events) == 237, "short prefix")
        return events, decisions

    require(prefix(src, 751) == prefix(folder, 43259), "changed opening")


def verify_all(src, root, base, control):
    existing = json.loads(OUTPUT.read_bytes())
    all_plans = {
        "coal50-direct132": make(base, 132),
        "coal50-stone156": make(base, 156, True),
        "coal50-capped150": capped(base),
    }
    rebuilt = dict(
        control=control,
        variants={},
        checkpoint=CHECKPOINT,
        promotion=False,
        sharedThroughStep=1122,
        sharedThroughTick=51464,
        matchedDecisionTicks=8206,
        matchedActionEvents=237,
    )
    for label, plan in all_plans.items():
        folder = root / "experiments" / existing["variants"][label]["id"]
        meta = json.loads((folder / "metadata.json").read_bytes())
        receipt = json.loads((folder / "supply-result.json").read_bytes())
        require(
            meta["name"] == label
            and meta["checkpoint"] == SAVE
            and meta["after_tick"] == 43258
            and receipt["id"] == folder.name
            and receipt["state"] == "passed"
            and sha(folder / "profile/script-output/decision.txt")
            == receipt["decision"]
            and lines(folder / "plan.jsonl") == plan,
            "changed experiment",
        )
        verify_prefix(src, folder)
        row = dict(
            state=receipt["state"],
            reason=receipt.get("reason", ""),
            **measured(folder, plan),
        )
        assess(control, row)
        rebuilt["variants"][label] = row
    return rebuilt


def run(args):
    sys.path.insert(0, str(args.sprint))
    import supply_run as q
    import save_probe
    import resume_blue

    require(resume_blue.HERE == args.sprint, "controller source mismatch")
    import team_frontier

    root = args.controls
    q.HERE = save_probe.HERE = root
    team_frontier.POOL = root / "shared-search"
    src = args.search / "experiments" / SOURCE
    cp = args.sprint / "experiments" / CHECKPOINT
    proof = json.loads((src / "matches.json").read_bytes())
    require(
        __debug__
        and sha(cp / "start.zip") == SAVE
        and CHECKPOINT in proof["chain"]
        and sha(src / "plan.jsonl") == proof["plan_sha256"] == PLAN,
        "source or checkpoint mismatch",
    )
    for name in ("supply.jsonl", "gates.jsonl", "route.jsonl"):
        require(
            sha(src / "profile/script-output" / name)
            == proof["matches"][name]["sha256"],
            "unverified control",
        )
    base = lines(src / "plan.jsonl")
    control = measured(src, base)
    if not args.run and OUTPUT.is_file():
        result = verify_all(src, root, base, control)
        if args.refresh:
            OUTPUT.write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result))
        return
    proposals = {
        "coal50-direct132": make(base, 132),
        "coal50-stone156": make(base, 156, True),
    }
    previous = None
    if args.capped:
        previous = json.loads(OUTPUT.read_bytes())
        require(
            previous["control"] == control
            and all(v["savedTicks"] < 0 for v in previous["variants"].values()),
            "invalid first-wave receipts",
        )
        proposals = {"coal50-capped150": capped(base)}
    q.validate(proposals, cp)
    signatures = {hashlib.sha256(q.encode(p)).hexdigest() for p in proposals.values()}
    for history in (root, args.search, args.sprint, args.combine):
        for row in lines(history / "supply-history.jsonl"):
            if row.get("name") in proposals:
                raise ValueError("name previously submitted")
            if row.get("checkpoint") != CHECKPOINT:
                continue
            metadata = history / "experiments" / row["id"] / "metadata.json"
            if metadata.is_file():
                require(
                    json.loads(metadata.read_bytes()).get("route_source")
                    not in signatures,
                    "duplicate plan",
                )
    report = previous or dict(
        control=control, checkpoint=CHECKPOINT, variants={}, promotion=False
    )
    print("Control", control, flush=True)
    if not args.run:
        return
    results = q.group(proposals, minutes=26, cap=1, cp=cp)
    for name, receipt in results.items():
        trial = dict(state=receipt["state"], reason=receipt.get("reason", ""))
        if trial["state"] in ("cut", "passed"):
            folder = root / "experiments" / receipt["id"]
            require(
                sha(folder / "profile/script-output/decision.txt")
                == receipt["decision"],
                "decision mismatch",
            )
            trial.update(measured(folder, proposals[name]))
            assess(control, trial)
        report["variants"][name] = trial
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("sprint", "search", "combine", "controls"):
        parser.add_argument(key, type=lambda x: Path(x).resolve())
    parser.add_argument("--capped", action="store_true")
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Verify and update the three-run report offline",
    )
    parser.add_argument("--run", action="store_true")
    run(parser.parse_args())
