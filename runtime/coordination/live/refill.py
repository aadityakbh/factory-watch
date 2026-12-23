"""One-site follow-up for the 8,907-order repeat118-three checkpoint.

All six extend21000 attempts stopped at the same furnace. Its last visible
output was 22 plates, with no ore. The adjacent iron chest held 3,200.
At least 1,195 plates were already in hand; after this stop the current
loop has no further crafts and only two 63-plate deposits.
"""

from copy import deepcopy

LOOP = 8468
PICKUP = 8635
START = 8907
CHEST = {"x": 59, "y": -63}
FURNACE = {"x": 57, "y": -63}
STAND = {"x": 59.5, "y": -64.5}


def _validate(start):
    if len(start) != START or start[LOOP]["request"] != {"item": "pipe", "count": 84}:
        raise ValueError("expected the 8,907-order repeat118-three plan")
    for i, action, item, n in [
        (PICKUP, "extract", "iron-plate", 95),
        (PICKUP + 1, "insert", "coal", 7),
    ]:
        row = start[i]
        if (
            row["step"] != i
            or row["action"] != action
            or row["accepted"] is not True
            or row["observed"].get("entity") != "stone-furnace"
            or row["observed_position"] != STAND
            or row["request"] != {"item": item, "count": n, "entity": FURNACE}
        ):
            raise ValueError("unexpected furnace service pair")
    stored = start[6891]
    if (
        stored["action"] != "insert"
        or stored["request"]["entity"] != CHEST
        or stored["observed"]["entity"] != "iron-chest"
        or stored["observed_position"] != STAND
    ):
        raise ValueError("missing adjacent chest evidence")


def attempts(start, cycles=1):
    """Yield (label, numbered plan) pairs. Supply only the original 8,907 rows.

    Carry all other actions over unchanged. A depleted furnace can be emptied
    only once. If multiple cycles are requested, bypass that site thereafter.
    Chest branches repeat the chosen withdrawal each cycle.
    """
    _validate(start)
    if type(cycles) is not int or cycles < 1:
        raise ValueError("cycles must be a positive integer")
    for name, source, n, refuel in (
        ("omit", None, 0, False),
        ("chest95", "iron-chest", 95, False),
        ("chest22", "iron-chest", 22, False),
        ("furnace22", "stone-furnace", 22, False),
        ("furnace22-coal", "stone-furnace", 22, True),
    ):
        rows = deepcopy(start)
        for cycle in range(cycles):
            rows.extend(deepcopy(start[LOOP:PICKUP]))
            if source and (cycle == 0 or source == "iron-chest"):
                pick = deepcopy(start[PICKUP])
                pick["request"]["count"] = n
                if source == "iron-chest":
                    pick["request"]["entity"] = dict(CHEST)
                    pick["observed"]["entity"] = source
                rows.append(pick)
                if refuel:
                    rows.append(deepcopy(start[PICKUP + 1]))
            rows.extend(deepcopy(start[PICKUP + 2 :]))
        for step in range(START, len(rows)):
            rows[step]["step"] = step
        yield name, rows
