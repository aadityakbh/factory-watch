"""Read-only report for the three practice waves. No engine or network dependencies."""

import argparse
import hashlib
import json
import re
from itertools import islice
from pathlib import Path

if __package__:
    from . import endings, ideas
else:
    import endings
    import ideas

FIRST, RELAY, LATE = "chain6330889000", "relay4094000", "extend21000"
EARLY_SAVE = "8bea6af6f3f2645faf32acb9cff43b3311fbaeefce788d78aa891a8a791cd783"
LATE_SAVE = "73b8e0861d491e44d32dd165af342c2b35e81387a6d725194a421371d7628a1a"
LATE_NAMES = ("repeat", "skip-steel", "skip-copper", "save-both", "short-load", "reserve")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    with path.open("rb") as stream:
        return [json.loads(line) for line in stream]


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(524288), b""):
            sha.update(chunk)
    return sha.hexdigest()


class Run:
    """Bind a ledger receipt to its checkpoint, plan, and complete decision stream."""

    def __init__(self, root, wave, role, receipt):
        self.label = f"{wave}-{role}"
        self.record = receipt
        self.ident = receipt["id"]
        require(re.fullmatch(r"checkpoint-[a-zA-Z0-9_-]{1,60}", self.ident), "invalid run id")
        folder = root / "experiments" / self.ident
        self.out = folder / "profile/script-output"
        self.plan = folder / "plan.jsonl"
        self.meta = read(folder / "metadata.json")
        save, tick, step = (LATE_SAVE, 426140, 7948) if wave == LATE else (EARLY_SAVE, 86516, 1861)
        require(
            read(folder / "supply-result.json") == receipt
            and self.meta["name"] == self.label
            and receipt["state"] == ("cut" if wave == LATE else "passed")
            and self.meta["parent"] == receipt["checkpoint"]
            and self.meta["checkpoint"] == save
            and self.meta["after_tick"] == tick
            and self.meta["after_step"] == step,
            "run identity or start changed",
        )
        require(
            digest(self.plan) == self.meta["route_source"]
            and digest(self.out / "decision.txt") == receipt["decision"],
            "changed plan or decisions",
        )
        # Shareable logs can omit the native saves.
        if (folder / "start.zip").exists():
            require(digest(folder / "start.zip") == save, "changed checkpoint")

    def rows(self, name):
        return lines(self.out / (name + ".jsonl"))

    def prefix(self, tick):
        n = tick - self.meta["after_tick"]
        with (self.out / "decision.txt").open("rb") as stream:
            data = b"".join(islice(stream, n))
        require(data.count(b"\n") == n, "truncated prefix")
        return hashlib.sha256(data).digest()

    def sample(self, name, minute):
        (row,) = (r for r in self.rows(name) if r["tick"] == minute * 3600)
        return row

    def counts(self, minute):
        supply = self.sample("supply", minute)
        gates = self.sample("gates", minute)
        values = dict(iron=supply["iron"], copper=supply["copper"], greenUsed=gates["greenUsed"])
        require(all(type(n) is int and n >= 0 for n in values.values()), "invalid counters")
        return values


def _pair(folder, scout, receiver):
    """Use wall time for concurrency and absolute map ticks for move order."""
    left, right = scout.record, receiver.record
    begin = max(left["start"], right["start"])
    end = min(r["start"] + r["seconds"] for r in (left, right))
    exchange = lines(folder / "exchange.jsonl")
    offers = [e for e in exchange if e["phase"] == "done"]
    events = [e for e in exchange if e["phase"] not in ("ready", "done")]
    actual = receiver.rows("handoffs")
    require(len(actual) == len(events) == 43 and len(offers) == 21, "incomplete exchange")
    for logged, event in zip(events, actual):
        require(
            logged["role"] == receiver.label
            and event["source"] == scout.label
            and all(logged.get(k) == event.get(k) for k in ("phase", "step", "tick", "received")),
            "relay and engine disagree",
        )
    plan = lines(receiver.plan)
    route = receiver.rows("route")
    require(
        lines(scout.plan) == plan[:1900]
        and scout.rows("route") == [r for r in route if r["step"] <= 1899],
        "different shared moves",
    )
    done = {e["step"]: e for e in route if e["event"] == "done"}
    last = done[1899]["raw_tick"]
    require(scout.prefix(last) == receiver.prefix(last), "decision mismatch")
    leads = []
    for i, offer in enumerate(offers):
        n = 1879 + i
        accept, executed = events[2 * i : 2 * i + 2]
        require(
            offer["role"] == scout.label
            and offer["step"] == accept["step"] == executed["step"] == n
            and offer["action"] == done[n]["action"] == plan[n]["action"]
            and accept["phase"] == "accepted"
            and executed["phase"] == "executed"
            and offer["at"] <= accept["at"] <= executed["at"]
            and accept["received"] <= accept["tick"] == done[n - 1]["raw_tick"]
            and done[n - 1]["queue"] == 0
            and executed["tick"] == offer["tick"] == done[n]["raw_tick"],
            "unmatched grant or execution",
        )
        leads.append(accept["tick"] - accept["received"])
    tail = events[-1]
    require(
        (tail["phase"], tail["step"], tail["tick"]) == ("chained", 1900, last)
        and all(
            done[i]["action"] == "insert"
            and done[i]["moved"] == 8
            and plan[i]["request"]["item"] == "coal"
            for i in range(1900, 1938)
        ),
        "missing follow-up",
    )
    concurrent = all(begin <= e["at"] <= end for e in offers + events)
    return dict(
        overlapSeconds=round(max(0, end - begin), 3),
        allExchangesDuringOverlap=concurrent,
        sharedActions=len(offers),
        matchedDecisions=last - scout.meta["after_tick"],
        minimumLeadTicks=min(leads),
        firstAccepted=events[0]["tick"],
        lastExecuted=last,
        nextDeposits=38,
        completedTick=done[1937]["raw_tick"],
    )


def _furnaces(run, fuel):
    plan = lines(run.plan)
    targets = [r["request"] for r in plan[1879:1900] if r["action"] == "insert"]
    require(
        len(targets) == 6 and all(r["item"] == "coal" and r["count"] == fuel for r in targets),
        "unexpected copper fuel plan",
    )
    moves = [
        e["moved"]
        for e in run.rows("route")
        if e["event"] == "done" and 1879 <= e["step"] < 1900 and e["action"] == "insert"
    ]
    require(moves == [fuel] * 6, "unconfirmed copper fuel delivery")
    # The two-tile furnace center is its anchor plus (1,1).
    sites = {(r["entity"]["x"] + 1, r["entity"]["y"] + 1) for r in targets}
    machines = [
        r
        for r in run.sample("machines", 31)["machines"]
        if r["name"] == "stone-furnace" and (r["x"], r["y"]) in sites
    ]
    require(len(machines) == len(sites) == 6, "missing copper furnace")
    (status,) = {m["status"] for m in machines}
    outputs = [
        item["count"] for m in machines for item in m["output"] if item["name"] == "copper-plate"
    ]
    require(len(outputs) == 6, "missing furnace output")
    (count,) = set(outputs)
    require(
        status in {"no_fuel", "full_output"} and type(count) is int, "unexpected copper evidence"
    )
    return dict(furnaces=6, status=status, platesEach=count)


def _late(folder, runs):
    start = read(folder / "hypothesis.json")
    require(start["startTick"] == 497735 and start["minute"] == 178, "late hypothesis changed")
    attempts = {}
    prefixes = set()
    for key, run in runs.items():
        prefixes.add(run.prefix(start["startTick"]))
        route = run.rows("route")
        wait, stop = route[-2:]
        step = stop["step"]
        cmd = lines(run.plan)[step]
        req = cmd["request"]
        amount = req["count"]
        require(
            any(
                e["step"] == 8906 and e["raw_tick"] == 497735 and e["event"] == "done"
                for e in route
            )
            and cmd["action"] == stop["action"] == "extract"
            and req["item"] == "iron-plate"
            and req["entity"] == {"x": 57, "y": -63}
            and amount in (75, 82, 95)
            and wait["event"] == "wait"
            and stop["event"] == "blocked"
            and wait["step"] == step == run.record["step"]
            and stop["raw_tick"] == run.record["last_tick"]
            and wait["why"]
            == stop["why"]
            == run.record["reason"]
            == f"short:iron-plate:22/{amount}",
            "unexpected late block",
        )
        (furnace,) = (
            m
            for m in run.sample("machines", 141)["machines"]
            if m["name"] == "stone-furnace" and (m["x"], m["y"]) == (58, -62)
        )
        require(
            wait["raw_tick"] <= 507600 <= stop["raw_tick"]
            and furnace["status"] == "no_ingredients"
            and furnace["coal"] == 8
            and any(q["name"] == "iron-plate" and q["count"] == 22 for q in furnace["output"]),
            "missing furnace evidence",
        )
        attempts[key] = dict(
            id=run.ident,
            step=step,
            requested=amount,
            carried=stop["inventory"]["iron-plate"],
            blockedTick=stop["raw_tick"],
            waitTicks=stop["raw_tick"] - wait["raw_tick"],
        )
    require(len(prefixes) == 1, "different extension prefixes")
    return dict(
        wave=LATE,
        checkpointTick=426140,
        sharedThroughTick=497735,
        plannedMinute=178,
        machineTick=507600,
        requestTile=[57, -63],
        center=[58, -62],
        available=22,
        coal=8,
        status="no_ingredients",
        attempts=attempts,
    )


def report(controls, repo):
    root = Path(controls)

    def load(wave, names):
        records = read(root / "chains" / wave / "runs.json")
        require(set(records) == {wave + "-" + k for k in names}, "incomplete wave")
        return {k: Run(root, wave, k, records[wave + "-" + k]) for k in names}

    first = load(FIRST, ("power", "copper", "iron", "both"))
    relay = load(RELAY, ("power", "scout", "iron", "chain", "full", "less"))
    initial = {k: r.counts(30) for k, r in first.items()}
    idea = ideas.propose(initial)
    folder = root / "chains"
    next_trial = read(folder / FIRST / "next.json")
    source = read(folder / RELAY / "source.json")
    require(
        idea["plan"] == next_trial["idea"]["plan"]
        and idea["evidence"] == next_trial["idea"]["evidence"]
        and source["idea"] == idea["plan"]
        and source["parent"] == FIRST
        and next_trial["source"] == {k: r.ident for k, r in first.items()},
        "idea provenance mismatch",
    )
    require(re.fullmatch(r"checkpoint-[a-zA-Z0-9_-]{1,60}", source["run"]), "invalid validation id")
    receipt = read(root / "experiments" / source["run"] / "supply-result.json")
    lean = Run(root, FIRST, "lean", receipt)
    require(
        lean.ident == source["run"]
        and lean.meta["route_source"]
        == next_trial["planHash"]
        == relay["chain"].meta["route_source"]
        and lean.counts(30) == initial["both"],
        "idea not carried forward",
    )
    results = {str(t): {k: r.counts(t) for k, r in relay.items()} for t in (30, 42)}
    branches = {k: _furnaces(relay[k], n) for k, n in (("chain", 7), ("full", 8))}
    full_plan = lines(relay["full"].plan)
    for cmd in full_plan[1879:1900]:
        if cmd["action"] == "insert":
            cmd["request"]["count"] = idea["plan"]["copperFuel"]
    require(full_plan == lines(relay["chain"].plan), "changes outside the tested fuel trim")
    deltas = {
        t: {k: row["chain"][k] - row["full"][k] for k in row["full"]} for t, row in results.items()
    }
    require(
        not any(deltas["30"].values())
        and deltas["42"]["copper"]
        == relay["chain"].counts(31)["copper"] - relay["full"].counts(31)["copper"]
        == 6 * (branches["chain"]["platesEach"] - branches["full"]["platesEach"]),
        "unexplained copper difference",
    )
    late = _late(folder / LATE, load(LATE, LATE_NAMES))
    carried = [r["carried"] for r in late["attempts"].values()]
    return dict(
        initial=dict(
            wave=FIRST,
            ids={k: r.ident for k, r in first.items()},
            minute30=initial,
            transfer=_pair(folder / FIRST, first["copper"], first["both"]),
            validatedAt30=lean.ident,
            plan=idea["plan"],
        ),
        relay=dict(
            wave=RELAY,
            ids={k: r.ident for k, r in relay.items()},
            transfer=_pair(folder / RELAY, relay["scout"], relay["chain"]),
            byMinute=results,
            minute31=branches,
            chainMinusFull=deltas,
        ),
        late=late,
        lessons=[
            f"Using six fewer pieces of coal preserved all three counts at minute 30. "
            f"At minutes 31 and 42 the copper difference was {deltas['42']['copper']:+d}.",
            f"The same furnace lacked ingredients during all six waits. The engineer still held {min(carried):,} to {max(carried):,} iron plates.",
        ],
        hypotheses=[
            dict(
                source=RELAY,
                base="full",
                test="Collect the six full copper outputs before refueling.",
                compareAtMinutes=[30, 42],
                metrics=["copper", "iron", "greenUsed"],
            ),
            dict(
                source=LATE,
                base="repeat",
                test="Cap only the blocked pickup and keep the following coal deposit.",
                step=late["attempts"]["repeat"]["step"],
                item="iron-plate",
                count=late["available"],
                check=["next deposit done", "blue packs used by minute 142", "first later block"],
            ),
        ],
        endings=endings.propose(repo),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("controls", type=Path)
    parser.add_argument("repo", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(report(args.controls, args.repo), allow_nan=False, separators=(",", ":")))
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        parser.exit(1, "Missing or inconsistent practice receipts.\n")
