"""Buffer the direct light-oil plant's output while delivering lab supplies.

All withdrawals happen in the engine. The score credits 100 actual items in
hand and optional red/green pairs delivered, never assumed science consumed.
"""

from hashlib import sha256
import json
from pathlib import Path

BASE = "loop-light240-direct-100"
CONTROL = "checkpoint-osl5ypor"
CHECKPOINT = "checkpoint-5g8quhb8"
SAVE = "68a3712b4803eeca68da0024bd0c5209c15113db7ecfa38a55cf5c92351b52c5"
PREFIX = "4911e841a59600e335df7839f76d12eca1f2e9e7d2d87c0d7cf2adc351bb419c"
START = 12772
MINUTES = 240
FUEL = "solid-fuel"
CHEST = "steel-chest"
CASES = [(x, n) for n in (0, 12, 6) for x in (15, 14)]


def control(controls):
    return Path(controls) / "experiments" / CONTROL


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rows(path):
    return list(map(json.loads, path.read_bytes().splitlines()))


def suffix(p, x, pairs):
    """(0, 0) is the measured direct-100 comparison."""
    require((x, pairs) in CASES or (x, pairs) == (0, 0), "Unknown buffer case")
    stand = p[12771]["observed_position"]
    orders = []
    if x:
        # A north-facing inserter picks up at y=-96 and drops at y=-94.
        for name in (CHEST, "inserter"):
            orders.append(dict(p[12767], request=dict(item=name, count=1)))
        for name, y in ((CHEST, -94), ("inserter", -95)):
            orders.append(
                dict(
                    p[12769],
                    request=dict(name=name, anchor=dict(x=x, y=y), direction=0),
                    observed=dict(
                        name=name,
                        placed_with_item=name,
                        direction=0,
                        actual_center=dict(x=x + 0.5, y=y + 0.5),
                    ),
                )
            )
    if pairs:
        # Reuse proven pickup stances. Split each color evenly across two labs.
        for i in range(12433, 12433 + pairs // 3):
            orders.append(dict(p[i], request=dict(p[i]["request"], count=6)))
        for a in p[12127:12131]:
            orders.append(dict(a, request=dict(a["request"], count=pairs // 2)))
    source = dict(x=x, y=-94) if x else dict(x=14, y=-98)
    for _ in range(10):
        orders.append(
            dict(
                p[12418],
                request=dict(entity=source.copy(), item=FUEL, count=10),
                observed=dict(entity=CHEST if x else "chemical-plant"),
                observed_position=stand,
            )
        )
    return [dict(a, step=i) for i, a in enumerate(orders, START)]


def identify(p):
    require(
        sha256(json.dumps(p[:START], sort_keys=True).encode()).hexdigest() == PREFIX,
        "Wrong direct plant prefix",
    )
    for case in [(0, 0), *CASES]:
        if p[START:] == suffix(p, *case):
            return case
    raise ValueError("Unrecognized buffer orders")


def report(folder):
    folder = Path(folder)
    r = json.loads((folder / "supply-result.json").read_bytes())
    p = rows(folder / "plan.jsonl")
    x, pairs = identify(p)
    output = folder / "profile/script-output"
    route = rows(output / "route.jsonl")
    flows = rows(output / "flows.jsonl")
    items = rows(output / "progress-items.jsonl")[-1]
    gate = rows(output / "gates.jsonl")[-1]
    require(
        r["id"] == folder.name
        and r["checkpoint"] == CHECKPOINT
        and r["state"] == "passed"
        and r["minute"] == MINUTES
        and r["measured"]["tick"] == items["tick"] == gate["tick"] == MINUTES * 3600
        and r["last_tick"]
        == route[-1]["raw_tick"]
        == flows[-1]["raw_tick"]
        <= MINUTES * 3600
        and r["step"] == route[-1]["step"] == flows[-1]["step"] == len(p) - 1
        and route[-1]["event"] == flows[-1]["event"] == "done"
        and items["blueUsed"] == gate["blueUsed"],
        "Incomplete or unmatched buffer run",
    )
    done = {a["step"]: a for a in route if a["event"] == "done"}
    made = {a["step"]: a for a in flows if a["event"] == "done"}
    start = done[START - 1]
    require(
        start["raw_tick"] == 849549
        and start["queue"] == 0
        and all(
            start["inventory"].get(k, 0) >= n
            for k, n in (("steel-plate", 8), ("iron-plate", 4), ("copper-plate", 2))
        )
        and not start["inventory"].get(FUEL)
        and not made[START - 1]["solid"],
        "Unexpected starting inventory",
    )
    held = 0
    tick = start["raw_tick"]
    for a in p[START:]:
        i = a["step"]
        require(
            i in done
            and i in made
            and a["action"] == done[i]["action"]
            and tick <= done[i]["raw_tick"] == made[i]["raw_tick"],
            "Missing or mismatched order receipt",
        )
        tick = done[i]["raw_tick"]
        if a["action"] in ("insert", "extract"):
            require(done[i].get("moved") == a["request"]["count"], "Partial transfer")
            if a["request"]["item"] == FUEL:
                held += done[i]["moved"]
        require(
            done[i]["inventory"].get(FUEL, 0) == held <= made[i]["solid"],
            "Unconfirmed fuel balance",
        )
    intact = int(
        items["cpu_made"] >= 4
        and items["yellow"] >= 6
        and items["purple_used"] >= 9
        and items["blueUsed"] >= 1389
    )
    build = START + 3 if x else START - 1
    trip = len(p) - 11
    return dict(
        intact=intact,
        held=held,
        chest_moved=held if x else 0,
        pairs_delivered=pairs,
        trip_ticks=done[trip]["raw_tick"] - done[build]["raw_tick"],
        made_during_trip=made[trip]["solid"] - made[build]["solid"],
        last_tick=tick,
        spare_ticks=MINUTES * 3600 - tick,
    )


def score(folder):
    r = report(folder)
    return (
        r["intact"],
        r["held"],
        r["pairs_delivered"],
        r["chest_moved"],
        -r["last_tick"],
    )


def name(x, pairs):
    return f"buffer240-x{x}-p{pairs}"


def candidates(controls, *, parent=None, search=None):
    folder = control(controls)
    require(search is not None, "Expected the research save folder")
    cp = Path(search) / "experiments" / CHECKPOINT
    info = json.loads((cp / "checkpoint.json").read_bytes())
    require(
        info["checkpoint"] == SAVE
        and info["after_step"] == 12427
        and info["raw_tick"] == 811757,
        "Wrong science checkpoint",
    )
    require(score(folder) == (1, 100, 0, 0, -855551), "Changed direct-100 control")
    p = rows(folder / "plan.jsonl")
    previous = (0, 0) if parent is None else identify(parent)
    baseline = name(*previous) if previous[0] else BASE
    # Compare both placements first. Only the measured winner gets a trip.
    if previous[1]:
        return
    trials = (
        [(15, 0), (14, 0)] if not previous[0] else [(previous[0], 12), (previous[0], 6)]
    )
    for x, pairs in trials:
        yield dict(
            name=name(x, pairs),
            plan=p[:START] + suffix(p, x, pairs),
            cp=cp,
            minutes=MINUTES,
            baseline=baseline,
            why=f"Collect 100 solid fuel from a steel chest after delivering {pairs} red and green pairs to labs. Preserve nine purple packs used.",
            mutation=dict(chestX=x, labPairs=pairs, solidFuel=100),
        )
