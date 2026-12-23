"""Replenish two labs on the best completed 178-minute production plan."""

from hashlib import sha256
from itertools import product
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
