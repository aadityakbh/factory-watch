"""Replenish two labs on the best completed 178-minute production plan."""

from hashlib import sha256
from itertools import combinations, permutations, product
import json
from pathlib import Path
import runpy

blue = runpy.run_path(str(Path(__file__).with_name("blue.py")))
score = blue["score"]
SOURCE = "extra178-8-split-n-east"
PLAN = "15bcff7904e7546ffb98f58a8cf8b087bfc33db0a231a2dd0332e2eb6ee3ffe0"
# Each pickup follows an existing visit to that machine. Drop off both
# colors after the second pickup. Quantities are pairs of red and green.
VISITS = (
    ((11218, (7117,)), (11226, (7115, 7146, 7147))),
    ((11234, (7111,)), (11242, (7113, 7130, 7131))),
)
FIRST = 11219


def control(controls):
    return controls / "experiments/checkpoint-bvsqnkxn"


def _tail(base, amounts):
    inserts = {}
    for count, visits in zip(amounts, VISITS):
        if count:
            for after, ids in visits:
                inserts[after] = [
                    dict(base[i], request=dict(base[i]["request"], count=count))
                    for i in ids
                ]
    moves = []
    for i in range(FIRST - 1, len(base)):
        if i >= FIRST:
            moves.append(base[i])
        moves.extend(inserts.get(i, ()))
    return [dict(order, step=i) for i, order in enumerate(moves, FIRST)]


# Measured two-pair north-lab winner. Try one change at a time around
# the latest measured improvement rather than scheduling the full product.
FEEDS = ((11164, 11165), (11166, 11167), (11168,), (11169,))
FINAL = (11405, 11406, 11407, 11408, 11409, 11410, 11414, 11415)


def _numbered(plan, places, start):
    return [dict(plan[i], step=j) for j, i in enumerate(places, start)]


def _neighbors(parent, base, cp):
    if parent is None or len(parent) != len(base) + 4:
        return
    seed = base[:FIRST] + _tail(base, (2, 0))
    if (
        parent[:11164] != seed[:11164]
        or parent[11170:11423] != seed[11170:11423]
        or parent[11431:] != seed[11431:]
    ):
        return

    # Cable and iron stay paired. Both copper feeds use the same stance.
    def feed(order):
        return _numbered(seed, (i for j in order for i in FEEDS[j]), 11164)

    orders = list(permutations(range(4)))
    order = next((o for o in orders if feed(o) == parent[11164:11170]), None)
    # Three labs were still running at 178. Two others had recently
    # stopped. Reallocate one or two packs without changing trip count.
    destinations = [FINAL]
    for n in (1, 2):
        for remove in combinations((11405, 11406, 11409), n):
            for add in combinations((11416, 11417), n):
                destinations.append(
                    tuple(sorted((set(FINAL) - set(remove)) | set(add)))
                )
    idx = next(
        (
            i
            for i, d in enumerate(destinations)
            if _numbered(seed, d, 11423) == parent[11423:11431]
        ),
        None,
    )
    if order is None or idx is None:
        return
    by_lab = [(order, i) for i in range(len(destinations)) if i != idx]
    by_feed = [(o, idx) for o in orders if o != order]
    by_feed.sort(
        key=lambda x: (
            x[0].index(2) + x[0].index(3),
            sum(a != b for a, b in zip(x[0], order)),
        )
    )
    while by_lab or by_feed:
        for group in (by_lab, by_feed, by_lab):
            if not group:
                continue
            o, i = group.pop(0)
            plan = parent.copy()
            plan[11164:11170] = feed(o)
            plan[11423:11431] = _numbered(seed, destinations[i], 11423)
            positions = [o.index(n) + 1 for n in (2, 3)]
            targets = ", ".join(
                str(seed[j]["request"]["entity"]["x"])
                for j in destinations[i]
                if j not in FINAL
            )
            if o != order:
                why = f"Feed the two wire machines in positions {positions[0]} and {positions[1]} of four. Keep copper and circuit quantities fixed."
            elif targets:
                why = f"Redirect the final blue packs to southern lab positions {targets} on row −16."
            else:
                why = "Restore the original eight lab destinations."
            yield dict(
                name=f"labtime178-{''.join(map(str, o))}-d{i}",
                minutes=178,
                cp=cp,
                plan=plan,
                why=why,
            )


def candidates(controls, *, search, parent=None, resume=None):
    folder = control(controls)
    data = (folder / "plan.jsonl").read_bytes()
    if sha256(data).hexdigest() != PLAN or score(folder)[:3] != (4, 878, 882):
        raise ValueError("Unexpected lab supply control")
    base = list(map(json.loads, data.splitlines()))
    # Resolve the actual unmodified production parent before branching.
    # All changes are later than both saves. The runner verifies the complete prefix.
    source = dict(
        name=SOURCE,
        minutes=178,
        plan=base,
        cp=search / "experiments" / blue["CHECKPOINT"],
    )
    cp = (resume(source) if resume else source)["cp"]
    cut = json.loads((cp / "checkpoint.json").read_bytes())
    if cut["after_step"] not in (8906, 10959) or cut["after_step"] >= FIRST - 1:
        raise ValueError("Unexpected starting step")
    if cut["after_step"] == 8906 and cut["checkpoint"] != blue["SAVE"]:
        raise ValueError("Unexpected original save")
    if (
        cut["after_step"] == 10959
        and cut["checkpoint"]
        != json.loads((folder / "metadata.json").read_bytes())["checkpoint"]
    ):
        raise ValueError("Unexpected resumed save")
    # Finish testing quantities before branching on the measured two-pair
    # winner. Later timing parents can only vary at the two tested windows.
    seed = base[:FIRST] + _tail(base, (2, 0))
    if parent is not None and len(parent) == len(seed) and parent != seed:
        options = _neighbors(parent, base, cp)
        first = next(options, None)
        if first is not None:
            yield first
            yield from options
            return
    choices = list(product(range(4), repeat=2))
    key = (0, 0)
    if parent is not None:
        if parent[:FIRST] != base[:FIRST]:
            raise ValueError("Unexpected parent prefix")
        key = next((s for s in choices if _tail(base, s) == parent[FIRST:]), None)
        if key is None:
            raise ValueError("Unknown lab order")
    choices.remove((0, 0))
    if key != (0, 0):
        choices.remove(key)
    choices.sort(key=lambda s: (sum(a != b for a, b in zip(s, key)), sum(s), -s[0]))
    for north, south in choices:
        yield dict(
            name=f"labs178-n{north}-s{south}",
            minutes=178,
            cp=cp,
            plan=base[:FIRST] + _tail(base, (north, south)),
            why=f"Deliver red and green science in pairs. North lab gets {north}, south gets {south}. Compare blue science used at minute 178.",
        )
    if parent == seed:
        yield from _neighbors(parent, base, cp)
