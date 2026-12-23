"""Deliver existing blue packs during the 68-minute oil route's plastic wait."""

from hashlib import sha256
import json
from pathlib import Path

BASE = "fill53-oil"
CHECKPOINT = "checkpoint-j64ob23x"
SAVE = "b247b76fe1a9e1183ebfabbddd86f94047695bacfa402f29c2efd492900bfc25"
PLAN = "faf7303fa577c4a54a4114cb54e4b42c3f8a97b32126da751e8a1a6da05e2880"
MINUTES = 68
FIELDS = (
    "production_ok",
    "blue_used_68",
    "blue_made_68",
    "blue_used_65",
    "blue_used_63",
    "green_used_68",
    "circuits_68",
    "steel_made_68",
    "iron_68",
    "copper_68",
)
BASELINE = (1, 129, 136, 87, 51, 1125, 6228, 1720, 55177, 16778)
# Before plastic, midway through furnace service, or before the coal trip.
FIRST = (6052, 6018, 5993)
# A promoted first delivery can also bring the second forward.
SECOND = (6052, 6053, 6065)


def control(sprint):
    return Path(sprint) / "experiments/checkpoint-xex_9krj"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_bytes())


def samples(out, file, minutes):
    rows = {}
    with (out / (file + ".jsonl")).open("rb") as f:
        for line in f:
            row = json.loads(line)
            m, remainder = divmod(row["tick"], 3600)
            if not remainder and m in minutes:
                require(m not in rows, "Duplicate " + file)
                rows[m] = row
    require(rows.keys() == set(minutes), "Missing " + file)
    return rows


def last(out, file):
    with (out / (file + ".jsonl")).open("rb") as f:
        f.seek(max(0, f.seek(0, 2) - 16384))
        return json.loads(f.read().splitlines()[-1])


def score(folder):
    """Only a finished trial making >=136 blue can displace the control."""
    folder = Path(folder)
    r = read(folder / "supply-result.json")
    meta = read(folder / "metadata.json")
    out = folder / "profile/script-output"
    require(
        r["id"] == folder.name
        and r["state"] == "passed"
        and not r.get("infrastructure")
        and r["minute"] == MINUTES
        and r["checkpoint"] == meta["parent"] == CHECKPOINT
        and meta["checkpoint"] == SAVE
        and meta["after_tick"] == 192396
        and r["step"] == meta["last"] == 6335,
        "Wrong or incomplete 68-minute trial",
    )
    for file in ("route", "flows"):
        end = last(out, file)
        require(
            end["event"] == "done"
            and end["step"] == r["step"]
            and 192396 < end["raw_tick"] == r["last_tick"] <= MINUTES * 3600,
            "Unmatched terminal " + file,
        )
    supply = samples(out, "supply", (68,))[68]
    gates = samples(out, "gates", (63, 65, 68))
    items = samples(out, "progress-items", (63, 65, 68))
    require(supply == r["measured"], "Unmatched supply receipt")
    used = [items[m]["blueUsed"] for m in (63, 65, 68)]
    made = [gates[m]["blue"] for m in (63, 65, 68)]
    require(
        all(type(v) is int and v >= 0 for v in used + made)
        and used == sorted(used)
        and made == sorted(made)
        and all(u <= n for u, n in zip(used, made))
        and all(
            gates[m].get("blueUsed", items[m]["blueUsed"]) == items[m]["blueUsed"]
            for m in (63, 65, 68)
        ),
        "Inconsistent blue counters",
    )
    economy = (
        gates[68]["greenUsed"],
        supply["circuits"],
        gates[68]["steelMade"],
        supply["iron"],
        supply["copper"],
    )
    require(all(type(v) is int and v >= 0 for v in economy), "Bad economy counters")
    return (int(made[2] >= BASELINE[2]), used[2], made[2], used[1], used[0], *economy)


def _move(base, first, second=None):
    # Both trips are six pickups followed by ten deposits. Keep all quantities,
    # stances and other orders unchanged. Original indices refer to the control.
    order = list(range(len(base)))
    for start, before in ((6071, first), (6097, second)):
        if before is not None:
            i = order.index(start)
            trip = order[i : i + 16]
            del order[i : i + 16]
            j = order.index(before)
            order[j:j] = trip
    return [dict(base[src], step=i) for i, src in enumerate(order)]


def candidates(sprint, *, parent=None):
    folder = control(sprint)
    cp = folder.parent / CHECKPOINT
    marker = read(cp / "checkpoint.json")
    raw = (folder / "plan.jsonl").read_bytes()
    require(
        marker["checkpoint"] == SAVE
        and marker["after_step"] == 5412
        and marker["raw_tick"] == 192396
        and sha256(raw).hexdigest() == PLAN
        and score(folder) == BASELINE,
        "Expected measured fill53-oil",
    )
    base = list(map(json.loads, raw.splitlines()))
    timing = [(f, None) for f in FIRST]
    baseline = BASE
    if parent is not None:
        chosen = next((f for f in FIRST if _move(base, f) == parent), None)
        if chosen is None:
            require(
                any(_move(base, f, s) == parent for f in FIRST for s in SECOND),
                "Unknown timing parent",
            )
            return
        baseline = f"loop-interval68-{chosen}"
        timing = [(chosen, s) for s in SECOND]
    for first, second in timing:
        extra = f" Move the next 12 before step {second}." if second else ""
        yield dict(
            name=f"interval68-{first}" + (f"-{second}" if second else ""),
            cp=cp,
            minutes=MINUTES,
            baseline=baseline,
            plan=_move(base, first, second),
            why=f"Deliver 12 blue packs before step {first} instead of waiting for plastic.{extra} "
            "Check research at 63, 65 and 68 minutes without losing blue production.",
        )
