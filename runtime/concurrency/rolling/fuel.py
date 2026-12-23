"""Offline solid-fuel proposals following the complete ninth science wave.

Each plan appends orders to the matched cycle225-focus route. The engine
must check the light-oil connection, terrain, power and actual extraction.
Solid fuel is a rocket-fuel ingredient. This never counts it as rocket fuel.
"""

from hashlib import sha256
import json
from pathlib import Path

BASE = "cycle225-focus"
CONTROL = "checkpoint-edk06srg"
CHECKPOINT = "checkpoint-5g8quhb8"
SHA = "0524d0451f231a9ce92604bda84ea1ca4b2efa98dde0eea3b7cd698b1ac28421"
SAVE = "68a3712b4803eeca68da0024bd0c5209c15113db7ecfa38a55cf5c92351b52c5"
MINUTES = 240
PLANT = "chemical-plant"
RECIPE = "solid-fuel-from-light-oil"
# Center tank at (14,-102), facing east. Test its south port at (14,-99).
# The existing lubricant line begins at (18,-99). Leave x=17 clear.
SITES = {
    "center": (14, (14, 15, 16)),
    "west": (12, (14, 13, 12)),
    "direct": (14, (14,)),
}
# The direct plant delivered 10 at tick 850151 and 100 at 855551.
# Project exactly one full-window control from the measured 600 ticks per ten.
DIRECT_LIMIT = 100 + 10 * ((MINUTES * 3600 - 855551) // ((855551 - 850151) // 9))
CASES = [(site, total) for total in (10, 100) for site in SITES] + [
    ("direct", DIRECT_LIMIT)
]


def control(search):
    return Path(search) / "experiments" / CONTROL


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def last(folder, name):
    with (folder / "profile/script-output" / (name + ".jsonl")).open("rb") as f:
        f.seek(max(0, f.seek(0, 2) - 131072))
        return json.loads(f.read().splitlines()[-1])


def score(folder):
    """Measure physically collected solid fuel and preserve the science baseline."""
    folder = Path(folder)
    r = read(folder / "supply-result.json")
    route = last(folder, "route")
    flow = last(folder, "flows")
    items = last(folder, "progress-items")
    gate = last(folder, "gates")
    require(
        r["id"] == folder.name
        and r["state"] == "passed"
        and r["minute"] == MINUTES
        and r["measured"]["tick"] == gate["tick"] == items["tick"] == MINUTES * 3600
        and r["step"] == route["step"] == flow["step"]
        and r["last_tick"] == route["raw_tick"] == flow["raw_tick"]
        and r["last_tick"] <= MINUTES * 3600
        and route["event"] == flow["event"] == "done",
        "Incomplete or unmatched fuel trial",
    )
    held = route["inventory"].get("solid-fuel", 0)
    require(
        type(held) is int
        and 0 <= held <= flow["solid"]
        and items["blueUsed"] == gate["blueUsed"],
        "Invalid fuel or science counters",
    )
    intact = int(
        items["cpu_made"] >= 4
        and items["yellow"] >= 6
        and items["purple_used"] >= 9
        and items["blueUsed"] >= 1389
    )
    return (
        intact,
        held,
        items["rocketFuel"],
        items["purple_used"],
        items["blueUsed"],
        items["cpu_made"],
        items["yellow"],
        -r["last_tick"],
    )


def suffix(p, site, total):
    """Translate the adjacent lubricant plant's orders, reusing a known stance."""
    require((site, total) in CASES, "Unsupported fuel experiment")
    x, pipe = SITES[site]
    stand = p[12324]["observed_position"]

    def xy(x, y):
        return dict(x=x, y=y)

    def place(i, x, y, size):
        a = p[i]
        return dict(
            a,
            request=dict(a["request"], anchor=xy(x, y)),
            observed=dict(a["observed"], actual_center=xy(x + size / 2, y + size / 2)),
            observed_position=stand,
        )

    # Handcraft the plant before the loose pipes. Its own recipe uses five.
    orders = [p[12322], dict(p[12323], request=dict(item="pipe", count=len(pipe)))]
    orders.extend(place(12327, j, -99, 1) for j in pipe)
    orders.extend(
        [
            place(12330, x, -98, 3),
            dict(
                p[12331],
                request=dict(x=x, y=-98, recipe=RECIPE),
                observed=dict(name=PLANT, recipe=RECIPE),
                observed_position=stand,
            ),
        ]
    )
    # Withdraw in tens to avoid waiting for a full stack in the machine.
    for _ in range(total // 10):
        orders.append(
            dict(
                p[12418],
                request=dict(entity=xy(x, -98), item="solid-fuel", count=10),
                observed_position=stand,
            )
        )
    return [dict(r, step=i) for i, r in enumerate(orders, len(p))]


def _name(case):
    return f"light240-{case[0]}-{case[1]}"


def candidates(search, *, parent=None):
    """Supply the search project folder. No imports from the scheduler."""
    folder = control(search)
    cp = folder.parent / CHECKPOINT
    info = read(cp / "checkpoint.json")
    require(
        info["checkpoint"] == SAVE
        and info["after_step"] == 12427
        and info["raw_tick"] == 811757,
        "Wrong 225-minute save",
    )
    raw = (folder / "plan.jsonl").read_bytes()
    require(
        sha256(raw).hexdigest() == SHA and score(folder)[:2] == (1, 0),
        "Unmatched cycle225-focus evidence",
    )
    p = list(map(json.loads, raw.splitlines()))
    r = last(folder, "route")
    flow = last(folder, "flows")
    require(
        len(p) == 12767
        and r["raw_tick"] == 848530
        and r["queue"] == 0
        and all(
            r["inventory"].get(k, 0) >= n
            for k, n in [("iron-plate", 23), ("copper-plate", 8), ("steel-plate", 5)]
        )
        and flow["advanced_oil"]
        and flow["light"] >= 1000
        and flow["solid"] == 0,
        "Changed supply at the end of the ninth wave",
    )
    # Larger withdrawals only make sense after proving the connection.
    cases = [case for case in CASES if case[1] == 10]
    baseline = BASE
    if parent is not None and parent != p:
        require(parent[: len(p)] == p, "Wrong science prefix")
        key = next((s for s in CASES if suffix(p, *s) == parent[len(p) :]), None)
        require(key is not None, "Unknown fuel parent")
        baseline = _name(key)
        if key[1] == 10:
            cases = [(key[0], 100)]
        elif key == ("direct", 100):
            cases = [("direct", DIRECT_LIMIT)]
        else:
            cases = []
    for site, total in cases:
        yield dict(
            name=_name((site, total)),
            plan=p + suffix(p, site, total),
            cp=cp,
            minutes=MINUTES,
            baseline=baseline,
            why=f"Test the {site} light-oil connection. Collect {total} solid fuel by minute 240 and keep all nine purple packs used.",
            mutation=dict(lightOilSite=site, solidFuel=total),
        )
