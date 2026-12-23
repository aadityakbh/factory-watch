"""Grow the last blue-science round on the measured 3203 timing variant.

Every changed order uses a site, item, action and stance already executed on
that route. This targets more production. Only the common minute-178 score
can tell whether the extra pack deliveries helped research.
"""

from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy

_blue = runpy.run_path(str(Path(__file__).with_name("blue.py")))
score = _blue["score"]
BASE = "loop-overlap178-3203"
CHECKPOINT, MINUTES = _blue["CHECKPOINT"], _blue["MINUTES"]
SEED = "8a123ca1eada965425ed559c90a4a37a1b030749d74c3bddee76824dd548b0f8"
FIRST = 10963
# Extra crafts, separate pickups, southern labs first, stop after east restock.
SPACE = ((2, 1, 3, 4, 5), (True, False), (False, True), (False, True))


def control(controls: Path) -> Path:
    return Path(controls) / "experiments/checkpoint-d4h8xx3m"


def _seed(folder):
    data = (folder / "plan.jsonl").read_bytes()
    receipt = json.loads((folder / "supply-result.json").read_bytes())
    if (
        sha256(data).hexdigest() != SEED
        or receipt["id"] != folder.name
        or receipt["checkpoint"] != CHECKPOINT
        or score(folder)[:3] != (4, 872, 874)
    ):
        raise ValueError("Expected the measured loop-overlap178-3203 control")
    return list(map(json.loads, data.splitlines()))


def _spread(total, start):
    """Add one at a time to the least loaded of the four machines."""
    added = [0] * 4
    for _ in range(total):
        i = min(range(4), key=lambda j: start[j] + added[j])
        added[i] += 1
    return added


def _tail(p, settings):
    n, split, south, east = settings
    extra = {}

    def qty(i, count):
        return dict(p[i], request=dict(p[i]["request"], count=count))

    def add(i, delta):
        if delta:
            extra[i] = qty(i, p[i]["request"]["count"] + delta)

    # Two engines per craft. The two gear machines can take 10 more
    # plates each. Five extra crafts bring both loads from 90 to 100.
    add(10963, 4 * n)
    for i in (11004, 11005):
        add(i, 2 * n)
    for i in (11175, 11176):
        add(i, n)
    engines = _spread(2 * n, [10, 10, 11, 11])
    for j, k in enumerate(engines):
        for i, m in enumerate((1, 1, 2)):
            add(11177 + 3 * j + i, k * m)

    # Three red circuits require six green and 12 wire. The greens need
    # another 18 wire. Insert that wire only after 30 greens leave each line.
    add(11168, 8 * n)
    add(11169, 7 * n)
    topup = [qty(11193, 10 * n), qty(11194, 8 * n)]
    for i in (11164, 11166):
        topup.extend((qty(i, 9 * n), qty(i + 1, 3 * n)))
    for i in range(11191, 11197):
        add(i, 3 * n)
    add(11197, 3 * n)  # coal for 6n plastic
    red = _spread(3 * n, [16, 16, 16, 15])
    for j, k in enumerate(red):
        add(11198 + 2 * j, 2 * k)
        add(11199 + 2 * j, 4 * k)
    add(11206, n)  # sulfur

    # Pickup order differs from machine input order. The red outputs go
    # to adjacent chests. Engines are taken directly from the assemblers.
    pickup = []
    for i, k in enumerate(
        [red[1], red[2], red[3], red[0], engines[1], engines[0], *engines[2:]], 11318
    ):
        if not k:
            continue
        if split:
            pickup.append(qty(i, k))
        else:
            add(i, k)

    def part(start, end):
        return [extra.get(i, p[i]) for i in range(start, end)]

    # While the third batch runs, collect additional components or finish
    # the normal lab trip. Refill after pickup and before walking away.
    rows = part(FIRST, 11191) + topup + part(11191, 11368) + pickup
    rows += p[11368:11375] + p[11333 : 11333 + 3 * n] + p[11375:11389]
    rows += p[11368 : 11368 + n]
    # These 12 labs were working at tick 633600. Favor labs that
    # finished their previous packs before the last observation.
    north = [11377, 11378, 11380, 11379, 11375, 11376]
    lower = [11384, 11385, 11387, 11386, 11382, 11383]
    sites = (lower + north if south else north + lower)[: 2 * n]
    rows += [p[i] for i in sorted(sites)]
    # The control ends with 45 paired furnace visits. Leave the last
    # 15 out only in the explicit time-budget comparison.
    rows += p[11389 : 11449 if east else len(p)]
    return [dict(r, step=i) for i, r in enumerate(rows, FIRST)]


def _name(s):
    n, split, south, east = s
    return (
        f"extra178-{2 * n}-"
        + ("split" if split else "joint")
        + ("-s" if south else "-n")
        + ("-east" if east else "-all")
    )


def candidates(controls: Path, *, parent=None, search=None):
    """Pass the control-checks folder plus an optional th/work/search path."""
    folder = control(controls)
    if search is None:
        search = Path(controls).resolve().parents[2] / "th/work/search"
    cp = Path(search) / "experiments" / CHECKPOINT
    info = json.loads((cp / "checkpoint.json").read_bytes())
    if info["checkpoint"] != _blue["SAVE"] or info["after_step"] != 8906:
        raise ValueError("Expected the matched 138-minute checkpoint")
    p = _seed(folder)
    choices = list(product(*SPACE))
    baseline = BASE
    if parent is not None and parent != p:
        if parent[:FIRST] != p[:FIRST]:
            raise ValueError("Different parent prefix")
        key = next((s for s in choices if _tail(p, s) == parent[FIRST:]), None)
        if key is None:
            raise ValueError("Different late science parent")
        choices.remove(key)
        choices.sort(key=lambda s: sum(x != y for x, y in zip(s, key)))
        baseline = _name(key)
    else:
        priority = [
            (2, True, False, False),
            (1, False, False, False),
            (3, True, True, False),
            (4, True, False, True),
            (5, False, True, True),
            (2, False, True, False),
        ]
        choices.sort(
            key=lambda s: priority.index(s) if s in priority else len(priority)
        )
    for s in choices:
        n, split, south, east = s
        why = (
            f"Supply {2 * n} extra engines, {3 * n} red circuits and {n} sulfur for {2 * n} more blue packs. "
            + (
                "Collect them on a separate trip. "
                if split
                else "Collect inputs with the third batch. "
            )
            + f"Favor the {'southern' if south else 'northern'} labs. "
            + ("Service 30 of 45 furnaces." if east else "Keep all 45 furnace visits.")
        )
        yield dict(
            name=_name(s),
            plan=p[:FIRST] + _tail(p, s),
            cp=cp,
            minutes=MINUTES,
            baseline=baseline,
            why=why,
            mutation=dict(
                seed=BASE,
                extraBlue=2 * n,
                separatePickup=split,
                south=south,
                shortService=east,
            ),
        )
