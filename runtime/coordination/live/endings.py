"""Offline feedback from one continuous win and separate final-part branches."""

import csv
from collections import Counter
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

REFERENCE = 426_719
GRACE = 60 * 60 * 60  # 60 map ticks per game second
DEADLINE = REFERENCE + GRACE
BASE = Path("runs/replays/zaspar")
PACKET = "archives/Final part trials.zip"


def contingency(tick, parts, *, order_tick=None, victory_tick=None, launches=0):
    """Choose a monitoring action. Score native victory time, not the later counter."""
    ticks = [v for v in (order_tick, victory_tick, tick) if v is not None]
    if (
        type(tick) is not int
        or any(type(t) is not int or t < 0 for t in ticks)
        or ticks != sorted(ticks)
        or type(parts) is not int
        or not 0 <= parts <= 100
        or type(launches) is not int
        or launches < 0
    ):
        raise ValueError("invalid map clock, parts or launch counter")
    if victory_tick is not None:
        if victory_tick > DEADLINE:
            return "late_victory"
        return "confirmed" if launches else "await_counter"
    if tick >= DEADLINE:
        return "deadline_reached"
    if order_tick is not None or launches:
        return "await_victory"
    return "launch_when_ready" if parts == 100 else "finish_parts"


def _require(ok, label):
    if not ok:
        raise ValueError(f"Ending evidence mismatch in {label}")


def _continuous(base):
    def read(name):
        return json.loads((base / "continuous" / name).read_bytes())

    run = read("from-start.json")
    end = read("last-action.json")
    ascent = read("ascent.jsonl")
    audit = read("decision-audit.json")
    launch = end["launch"]
    order, victory = ascent["order_tick"], ascent["launch_tick"]
    counter = end["raw_tick"]
    _require(
        run["state"] == "completed"
        and run["mode"] == "continuous practice"
        and run["parts"] == 100
        and run["launches"] == launch["rockets"] == 1
        and run["action"] == run["last"] == end["step"] == ascent["step"]
        and end["action"] == "launch-rocket"
        and end["event"] == "done"
        and ascent["finished"] is True
        and launch["finished"] is True
        and launch["order_tick"] == order < victory == launch["launch_tick"]
        and victory < counter == run["raw_tick"] == audit["matched_through"]
        and audit["id"] == run["id"]
        and audit["state"] == "identical",
        "continuous receipts",
    )
    return dict(
        step=end["step"],
        orderTick=order,
        victoryTick=victory,
        counterTick=counter,
        withinGrace=victory <= DEADLINE,
    )


def _moves(z, case, expected):
    def read(name):
        return [json.loads(line) for line in z.read(f"{case}/{name}.jsonl").splitlines()]

    actions = read("actions")
    done = [r for r in read("route") if r["event"] == "done"]
    (ascent,) = read("ascent")
    victory = int(expected["Map tick of victory"])
    _require(
        [a["step"] for a in actions] == [r["step"] for r in done]
        and actions[-1]["step"] == ascent["step"]
        and actions[-1]["action"] == done[-1]["action"] == "launch-rocket"
        and ascent["finished"] is True
        and ascent["launch_tick"] == victory == done[-1]["launch"]["launch_tick"]
        and done[-1]["launch"]["rockets"] == 1
        and done[-1]["raw_tick"] > victory,
        case,
    )
    sites = [
        a["request"]["entity"]
        for a in actions
        if a["action"] == "extract" and a["request"].get("item") == "advanced-circuit"
    ]
    feed, pickups, silo, blocks = [], [], Counter(), []
    last_delivery = None
    for a, event in zip(actions, done):
        req = a["request"]
        item = req.get("item")
        if a["action"] in ("insert", "extract") and req["entity"] in sites:
            step = a["step"]
            if not blocks or step != blocks[-1][1] + 1:
                blocks.append([step, step, Counter()])
            blocks[-1][1] = step
            blocks[-1][2][a["action"], item] += event["moved"]
            if a["action"] == "insert" and item == "plastic-bar":
                feed.append(event["moved"])
            if a["action"] == "extract" and item == "advanced-circuit":
                pickups.append(event["moved"])
        elif a["action"] == "insert" and req["entity"] == actions[-1]["request"]["entity"]:
            silo[item] += event["moved"]
            last_delivery = event["raw_tick"]
        else:
            continue
        _require(event["action"] == a["action"] and event["moved"] == req["count"], case)
    _require(
        silo == {"processing-unit": 10, "low-density-structure": 10, "rocket-fuel": 10}
        and last_delivery < ascent["order_tick"] < victory,
        case,
    )
    return dict(
        plasticDeposits=feed,
        advancedCircuitPickups=pickups,
        finalSiloInputs=silo,
        lastDeliveryTick=last_delivery,
        orderTick=ascent["order_tick"],
        victoryTick=victory,
        launchStep=ascent["step"],
    ), blocks


def _replacement_ranges(control, donor):
    """Match contiguous assembler visits by actual transferred inputs and outputs."""
    ranges = []
    _require(len(control) == len(donor) > 0, "circuit assembler visits")
    for old, new in zip(control, donor):
        _require(old[2] == new[2], "unchanged block quantities")
        ranges.append(dict(replaceSteps=old[:2], withSteps=new[:2]))
    return ranges


def propose(repo):
    """Read the repo's compact counts and, when available, joined action receipts."""
    base = Path(repo) / BASE

    def table(name):
        with (base / "endings" / name).open(encoding="utf-8", newline="") as stream:
            return list(csv.DictReader(stream))

    full = _continuous(base)
    lag = full["victoryTick"] - full["orderTick"]
    clock = dict(
        referenceTick=REFERENCE,
        graceTicks=GRACE,
        deadlineTick=DEADLINE,
        observedOrderToVictory=lag,
        observedCounterLag=full["counterTick"] - full["victoryTick"],
        suggestedOrderBy=DEADLINE - lag,
    )
    watch = table("watch.csv")
    later = table("follow-up.csv")
    cases = {r["Case"]: r for r in later}
    wins = [r for r in watch if r["Outcome"] == "Launch"]
    _require(
        all(int(r["Parts"]) == 100 and int(r["Launch counter"]) == 1 for r in wins),
        "watch outcomes",
    )
    late = dict(
        watchTrials=len(watch),
        watchLaunches=len(wins),
        followUpTrials=len(later),
        followUpLaunches=sum(r["Outcome"] == "Launch" for r in later),
    )
    sources = [
        str(BASE / f)
        for f in (
            "continuous/from-start.json",
            "continuous/last-action.json",
            "continuous/ascent.jsonl",
            "continuous/decision-audit.json",
            "endings/watch.csv",
            "endings/follow-up.csv",
            "README.md",
        )
    ]
    report = dict(
        status="summary",
        clock=clock,
        continuous=full,
        lateSave=late,
        sources=sources,
        lessons=[
            f"The continuous launch counter followed victory by {clock['observedCounterLag']} ticks."
        ],
        nextExperiment=None,
    )
    if not (base / PACKET).is_file():
        return report

    digest = json.loads((base / "archives.json").read_bytes())[Path(PACKET).name]
    _require(hashlib.sha256((base / PACKET).read_bytes()).hexdigest() == digest, "packet digest")
    sources.extend([str(BASE / "archives.json"), str(BASE / PACKET)])
    with ZipFile(base / PACKET) as z:
        _require(
            z.read("Final part trials.csv") == (base / "endings/follow-up.csv").read_bytes(),
            "follow-up index",
        )
        start = json.loads(z.read("starting checkpoint.json"))
        (control, old), (candidate, new), (repeat, again) = [
            _moves(z, k, cases[k]) for k in ("original", "plastic6", "plastic6repeat")
        ]
        replacements = _replacement_ranges(old, new)
        _require(
            candidate == repeat
            and new == again
            and z.read("plastic6/decision.txt") == z.read("plastic6repeat/decision.txt"),
            "repeated trial",
        )
    gain = control["victoryTick"] - candidate["victoryTick"]
    _require(
        gain > 0
        and sum(control["plasticDeposits"]) == sum(candidate["plasticDeposits"])
        and sum(control["advancedCircuitPickups"]) == sum(candidate["advancedCircuitPickups"]),
        "comparable output",
    )
    late.update(
        startTick=start["raw_tick"],
        afterStep=start["after_step"],
        original=control,
        plastic6=candidate,
        repeat="plastic6repeat",
        savedTicks=gain,
    )
    report["lessons"].append(
        f"The repeated plastic6 ending saved {gain:,} ticks from the 99-part save. "
        "Several moves changed, so isolate the circuit split before attributing the gain."
    )
    reserve = candidate["victoryTick"] - candidate["lastDeliveryTick"]
    if reserve == control["victoryTick"] - control["lastDeliveryTick"]:
        clock.update(
            observedFinalDeliveryToVictory=reserve, suggestedFinalDeliveryBy=DEADLINE - reserve
        )
    report["status"] = "ready"
    report["nextExperiment"] = dict(
        scope="same_checkpoint_only",
        checkpointSha256=start["checkpoint"],
        afterStep=start["after_step"],
        baseCase="original",
        donorCase="plastic6",
        inclusiveStepRanges=replacements,
        change="split_advanced_circuit_supply_and_pickups",
        plasticDeposits=candidate["plasticDeposits"],
        advancedCircuitPickups=candidate["advancedCircuitPickups"],
        holdFinalSiloInputs=control["finalSiloInputs"],
        keepOtherMoves=True,
        beatVictoryTick=control["victoryTick"],
        maxEntitiesLost=int(cases["original"]["Entities lost"]),
        requireLaunchCounter=True,
        requireFullRunBeforeAdoption=True,
    )
    return report


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path, nargs="?", default=Path.cwd())
    print(json.dumps(propose(parser.parse_args().repo), indent=2))
