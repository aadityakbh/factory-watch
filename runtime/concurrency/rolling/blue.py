"""Offline changes to the final blue-science round of weave138-rally.

All four processors, 42 final blue packs and subsequent smelter visits
stay in the plan. Compare only finished games at minute 178. A planned
delivery is not evidence that the labs have used those packs.
"""

from hashlib import sha256
from itertools import product
import json
from pathlib import Path

BASE = "weave138-rally"
CHECKPOINT = "checkpoint-e09tvas3"
MINUTES = 178
PLAN = "17a42f5d52b2669866143fb87e01f949256f298012bd9faf6d334f098a226cdc"
SAVE = "9e92c3db478ee0648f7c0c6670de0e1c628692ec53a3eb35ddfe32aa629721d6"
FIRST, END = 10963, 11389
# Deferred processors, early handcrafts, delayed green feeders, blue reload mask.
SPACE = ((3, 2, 1, 0), (2, 1, 0), (0, 2, 4), (3, 2, 1, 0))
ZERO = (0, 0, 0, 0)


def control(search: Path) -> Path:
    return Path(search) / "experiments/checkpoint-7zqinhkf"


def score(folder: Path) -> tuple[int, ...]:
    """Rank a matching endpoint. Bound late comparisons to recorded CPU and blue counts."""
    result = json.loads((folder / "supply-result.json").read_bytes())
    t = 3600 * MINUTES
    if (
        result["state"] != "passed"
        or result["minute"] != MINUTES
        or result["measured"]["tick"] != t
    ):
        raise ValueError("Expected completed minute-178 trial")

    def final(name):
        with (folder / "profile/script-output" / (name + ".jsonl")).open("rb") as f:
            rows = [r for r in map(json.loads, f) if r["tick"] == t]
        if len(rows) != 1:
            raise ValueError("Missing or conflicting endpoint for " + name)
        return rows[0]

    gates = final("gates")
    items = final("progress-items")
    supply = result["measured"]
    values = (
        items["cpu_made"],
        gates["blueUsed"],
        gates["blue"],
        items["electric_units"],
        items["purple"],
        gates["greenUsed"],
        supply["iron"],
        supply["copper"],
        supply["mining"],
    )
    if (
        items["blueUsed"] != gates["blueUsed"]
        or gates["blueUsed"] > gates["blue"]
        or not all(type(v) is int and v >= 0 for v in values)
    ):
        raise ValueError("Inconsistent minute-178 counters")
    return values


def _window(base, settings):
    defer, early, south, reload = settings
    indices = list(range(FIRST, END))

    def move(start, stop, before):
        if start == stop:
            return
        pos = indices.index(start)
        del indices[pos : pos + stop - start]
        dest = indices.index(before)
        indices[dest:dest] = range(start, stop)

    # Start pipe and belt crafts after the processor circuit order. Leave
    # inserters until the processors have received their green circuits.
    move(11152, 11152 + early, 10963)
    # The three pickups occupied 2,371 waiting ticks. Feed cable and
    # circuit machines first, then return before collecting the gears.
    move(11161 - defer, 11161, 11173)
    # At 11236 the engineer waited 1,459 ticks for inserters. Come back
    # on the first blue delivery, keeping each belt and inserter together.
    move(11239 - 2 * south, 11239, 11297)
    # Each next set of engines and circuits is carried on the pickup trip.
    # Refill the machines before walking away with the previous 14 packs.
    for bit, step in ((1, 11297), (2, 11347)):
        if reload & bit:
            move(step, step + 21, step - 14)
    return [dict(base[src], step=i) for i, src in enumerate(indices, FIRST)]


def _name(s):
    return BASE if s == ZERO else "overlap178-" + "".join(map(str, s))


def candidates(search: Path, *, parent=None):
    """Prioritize one-factor neighbours of a passed plan. The caller skips tried plans."""
    folder = control(search)
    cp = folder.parent / CHECKPOINT
    info = json.loads((cp / "checkpoint.json").read_bytes())
    raw = (folder / "plan.jsonl").read_bytes()
    if (
        info["after_step"] != 8906
        or info["checkpoint"] != SAVE
        or sha256(raw).hexdigest() != PLAN
    ):
        raise ValueError("Expected the matched weave138-rally plan and save")
    base = list(map(json.loads, raw.splitlines()))
    choices = list(product(*SPACE))
    key = ZERO
    if parent is not None:
        if parent[:FIRST] != base[:FIRST] or parent[END:] != base[END:]:
            raise ValueError("Different parent route")
        key = next((s for s in choices if _window(base, s) == parent[FIRST:END]), None)
        if key is None:
            raise ValueError("Unrecognized parent order")
    choices.remove(ZERO)
    if key != ZERO:
        choices.remove(key)
    priority = [(3, 2, 0, 3), (0, 0, 0, 3), (3, 0, 0, 0), (0, 2, 0, 0), (3, 0, 4, 3)]

    def rank(s):
        delta = sum(x != y for x, y in zip(key, s))
        return (
            delta if key != ZERO else 0,
            priority.index(s) if s in priority else len(priority),
            delta,
        )

    for s in sorted(choices, key=rank):
        defer, early, south, reload = s
        changes = []
        if defer:
            changes.append(
                f"Collect {defer} processors after starting the circuit machines."
            )
        if early:
            changes.append(
                "Craft "
                + ("pipes and belts" if early == 2 else "pipes")
                + " during the smelter visit."
            )
        if south:
            changes.append(
                f"Supply {south} southern green assemblers on the first blue delivery."
            )
        if reload:
            changes.append(
                "Load "
                + {
                    1: "the second batch",
                    2: "the third batch",
                    3: "both later batches",
                }[reload]
                + " before walking to the labs."
            )
        yield dict(
            name=_name(s),
            plan=base[:FIRST] + _window(base, s) + base[END:],
            cp=cp,
            minutes=MINUTES,
            baseline=_name(key),
            why=" ".join(changes),
            mutation=dict(defer=defer, early=early, south=south, reload=reload),
        )
