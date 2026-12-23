"""Build and service independent research columns using normal player actions.

Each site is referenced by the NW tile of its green assembler, with a pole
one tile to its left. Use clear, accessible space beside a supplied power
line. Only the player decides where to build. No outstanding jobs or other
suppliers at these columns. Confirm power capacity and travel paths first.

    import science_row as sr
    sr.install(c, origin, 2, pole_center, keep, visit=1)  # dry run
    sr.install(c, origin, 2, pole_center, keep, visit=1, execute=True)
    sr.supply(c, origin, 2, keep, visit=2, cycles=8, execute=True)
    sr.supply(c, origin, 2, keep, visit=3, cycles=8, extra={sr.BLUE:4}, execute=True)

Check returned receipts and errors. Never resend a pending or failed visit.
Reobserve before making a repair. Use a new positive visit number each time.
"""

from collections import Counter
from math import dist

from factorio import inventory_counts
import route
from sustain import (
    AM,
    ARM,
    LAB,
    POLE,
    BELT,
    GREEN,
    _center,
    _check,
    _entity,
    _powered,
    _read,
    _results,
)

RED = "automation-science-pack"
BLUE = "chemical-science-pack"
PURPLE = "production-science-pack"
YELLOW = "utility-science-pack"
GEAR = "iron-gear-wheel"
CU = "copper-plate"
MANUAL = (BLUE, PURPLE, YELLOW)


def layout(origin, count, *, twin=False):
    """Width four per single or eight per linked pair, including the pole aisle. Height eleven."""
    _check(type(count) is int and 1 <= count <= 8, "choose one to eight columns")
    x, y = origin
    _check(type(x) is type(y) is int, "use integer NW tiles")
    _check(type(twin) is bool, "twin must be boolean")
    stride = 8 if twin else 4
    return [
        (
            _entity(POLE, (u - 1, y + 2)),
            _entity(POLE, (u - 1, y + 7)),
            _entity(AM, (u, y)),
            _entity(ARM, (u + 1, y + 3), 0),
            _entity(LAB, (u, y + 4)),
            _entity(ARM, (u + 1, y + 7), 8),
            _entity(AM, (u, y + 8)),
        )
        + (
            (
                _entity(POLE, (u + 3, y + 7)),
                _entity(LAB, (u + 4, y + 4)),
                _entity(ARM, (u + 3, y + 5), 12),
            )
            if twin
            else ()
        )
        for u in range(x, x + stride * count, stride)
    ]


def _bag(c, keep):
    _check(
        isinstance(keep, dict)
        and all(
            isinstance(k, str) and type(n) is int and n >= 0 for k, n in keep.items()
        ),
        "invalid reserves",
    )
    return Counter(inventory_counts(c.observe_player())) - Counter(keep)


class Visit:
    def __init__(self, c, visit, execute):
        _check(
            type(visit) is int and visit > 0 and type(execute) is bool,
            "choose a fresh visit number",
        )
        self.c = c
        self.visit = visit
        self.execute = execute
        self.out = dict(executed=execute, receipts=[], orders=[], error=None)

    def send(self, action, payload, reason):
        orders = self.out["orders"]
        _check(len(orders) < 100, "visit is too long")
        orders.append((action, payload))
        if not self.execute:
            return
        token = f"science-row-{self.visit}-{len(orders)}"
        job = route.act(self.c, [], action, payload, reason, attempt=token)
        self.out["receipts"].append(job)
        _check(
            job["action"] == action and route.confirmed(job, payload),
            "inspect " + action + " receipt",
        )
        return job["results"]


def install(c, origin, count, pole_center, keep, *, visit, twin=False, execute=False):
    """One group of up to three fresh columns. Supply it in a subsequent visit."""
    v = Visit(c, visit, execute)
    try:
        cols = layout(origin, count, twin=twin)
        _check(
            count <= (2 if twin else 3),
            "build up to three columns or two pairs at a time",
        )
        live = _entity(POLE, pole_center, center=True)
        (pole,) = _read(c, [live])
        _check(
            pole
            and min(dist(pole_center, tuple(_center(p).values())) for p in cols[0][:2])
            <= 7.5,
            "need an observed, connected small pole near the first column",
        )
        research = c.observe_research()
        _check(
            research.get("ok")
            and {GREEN, "automation"}
            <= {t["name"] for t in research["data"]["completed"]},
            "check Automation and green science unlock",
        )
        sites = [e for col in cols for e in col]
        cost = Counter(e["name"] for e in sites)
        v.out.update(required=dict(cost), missing=dict(cost - _bag(c, keep)))
        if v.out["missing"]:
            return v.out
        checks = _results(c.observe_placement(sites), len(sites))
        for e, r in zip(sites, checks):
            _check(
                r.get("ok")
                and r.get("can_place")
                and r.get("requested_anchor") == e["anchor"]
                and r.get("intended_center") == _center(e)
                and r.get("direction") == e["direction"],
                "blocked or unseen site at " + str(e["anchor"]),
            )
        # Install the new poles from the existing grid outward, then sweep
        # each short column. The aisle between machines stays open.
        poles = [p for col in cols for p in col if p["name"] == POLE]
        poles[:2] = sorted(
            poles[:2], key=lambda p: dist(pole_center, tuple(_center(p).values()))
        )
        build = poles + [
            e
            for i, col in enumerate(cols)
            for e in (col if i % 2 == 0 else col[::-1])
            if e["name"] != POLE
        ]
        recipes = [
            dict(**col[idx]["anchor"], recipe=recipe)
            for col in cols
            for idx, recipe in [(2, GREEN), (6, RED)]
        ]
        results = v.send(
            "build",
            dict(entities=build),
            "Connect independent labs to green and red assemblers",
        )
        if execute:
            _check(
                len(results) == len(build)
                and all(
                    r["name"] == r["placed_with_item"] == e["name"]
                    and r["direction"] == e["direction"]
                    and r["actual_center"] == _center(e)
                    and r["requested_anchor"] == e["anchor"]
                    for e, r in zip(build, results)
                ),
                "review placement before configuring recipes",
            )
            _check(all(_read(c, sites)), "verify the installed row")
        results = v.send(
            "set-recipe", dict(targets=recipes), "Start both science feeds at every lab"
        )
        if execute:
            _check(
                len(results) == len(recipes)
                and all(
                    r["name"] == AM and all(r[k] == val for k, val in req.items())
                    for req, r in zip(recipes, results)
                ),
                "review recipe settings",
            )
            _check(
                all(
                    r and r.get("recipe") == q["recipe"]
                    for r, q in zip(
                        _read(c, [col[k] for col in cols for k in (2, 6)]), recipes
                    )
                ),
                "verify current assembler recipes before supplying",
            )
    except (ValueError, KeyError, TypeError, IndexError) as e:
        v.out["error"] = str(e)
    return v.out


def _stock(row, items):
    # These recipes have distinct inputs and outputs, so this also works
    # where the game doesn't expose a name for the input inventory.
    total = Counter()
    for inv in row["inventories"]:
        for stack in inv["items"]:
            if stack["name"] in items:
                _check(
                    type(stack["count"]) is int and stack["count"] >= 0,
                    "invalid observed item count",
                )
                total[stack["name"]] += stack["count"]
    return total


def _read_lines(c, cols):
    width = len(cols[0])
    chunk = 24 // width
    for offset in range(0, len(cols), chunk):
        group = cols[offset : offset + chunk]
        observed = _read(c, [e for col in group for e in col])
        for j, col in enumerate(group):
            rows = observed[width * j : width * (j + 1)]
            _check(all(rows), "check missing structure before servicing this row")
            _, _, green, upper, lab, lower, red = rows[:7]
            _check(
                all(_powered(row) for row in rows[2:7]),
                "check lab, assembler and inserter power",
            )
            _check(
                green.get("recipe") == GREEN and red.get("recipe") == RED,
                "check science recipes",
            )
            for arm in (upper, lower):
                drop = arm.get("drop_target")
                _check(
                    not drop or drop["name"] == LAB and drop["center"] == lab["center"],
                    "check inserter destination",
                )
            labs = [lab]
            if width == 10:
                _, second, link = rows[7:]
                _check(_powered(second) and _powered(link), "check linked lab power")
                drop = link.get("drop_target")
                _check(
                    not drop
                    or drop["name"] == LAB
                    and drop["center"] == second["center"],
                    "check lab-to-lab inserter",
                )
                labs.append(second)
            yield (
                _stock(green, (BELT, ARM)),
                _stock(red, (GEAR, CU)),
                [_stock(e, MANUAL + (RED, GREEN)) for e in labs],
            )


def distribute(stock, levels, ingredients, cycles):
    """Top up short lines first. Never ship half a new ingredient set."""
    orders = [Counter() for _ in levels]
    for target in range(1, cycles + 1):
        for i, level in enumerate(levels):
            missing = Counter({k: target for k in ingredients}) - level - orders[i]
            if missing and not (missing - stock):
                orders[i].update(missing)
                stock.subtract(missing)
    return orders


def supply(
    c, origin, count, keep, *, visit, cycles=10, extra=None, twin=False, execute=False
):
    """Top up inputs and deliver held blue, purple or yellow packs to the labs.

    Supply only the pack types needed for active or near-term research.
    Amounts are desired stock per building, not numbers of items to insert.
    """
    v = Visit(c, visit, execute)
    try:
        cols = layout(origin, count, twin=twin)
        if extra is None:
            extra = {}
        _check(
            type(cycles) is int
            and 0 <= cycles <= 40
            and isinstance(extra, dict)
            and all(
                k in MANUAL and type(n) is int and 1 <= n <= 40
                for k, n in extra.items()
            ),
            "choose 0 to 40 cycles and up to 40 of each additional pack",
        )
        levels = list(_read_lines(c, cols))
        v.out["before"] = levels
        stock = _bag(c, keep)
        schedule = []
        for idx, kind, keys, n in [
            (2, 0, (BELT, ARM), cycles),
            (6, 1, (GEAR, CU), cycles),
        ]:
            loads = distribute(stock, [a[kind] for a in levels], keys, n)
            schedule.append((idx, loads))
        manual = [[Counter() for lab in labs] for _, _, labs in levels]
        # Give the next complete set priority over a second pack for any lab.
        for goal in range(1, max(extra.values(), default=0) + 1):
            for i, (_, _, labs) in enumerate(levels):
                for j, present in enumerate(labs):
                    needed = (
                        Counter({k: min(goal, n) for k, n in extra.items()})
                        - present
                        - manual[i][j]
                    )
                    if needed and not (needed - stock):
                        stock.subtract(needed)
                        manual[i][j].update(needed)
        for j, index in enumerate((4, 8) if twin else (4,)):
            schedule.insert(1 + j, (index, [pair[j] for pair in manual]))
        for i, col in enumerate(cols):
            for index, loads in schedule if i % 2 == 0 else reversed(schedule):
                for item, n in loads[i].items():
                    e = col[index]
                    r = v.send(
                        "insert",
                        dict(entity=e["anchor"], item=item, count=n),
                        "Deliver packs to a supplied lab"
                        if index in (4, 8)
                        else "Refill a dedicated science assembler",
                    )
                    if execute:
                        _check(
                            len(r) == 1 and r[0]["entity"] == e["name"],
                            "check recipient",
                        )
        v.out["remaining_unreserved"] = dict(+stock)
    except (ValueError, KeyError, TypeError, IndexError) as e:
        v.out["error"] = str(e)
    return v.out


def demand(columns, *, twin=False, unit_seconds=30, blue=True, rates=None, speed=1):
    """Steady-state rates per game minute at nominal lab capacity.

    Use the actual lab speed multiplier. No lab productivity credit.
    One lab unit uses one of each listed pack. Rates must be sustainably
    allocated to this line after other work. Inputs are overlapping views.
    No credit for stocks, no power or transfer guarantee. Omit rates you
    cannot measure from your own production. Unknown supply stays unknown.
    """
    from math import isfinite

    layout((0, 0), columns, twin=twin)
    _check(
        type(blue) is bool
        and type(unit_seconds) in (int, float)
        and isfinite(unit_seconds)
        and 0 < unit_seconds <= 3600,
        "check research duration",
    )
    labs = columns * (1 + int(twin))
    _check(
        type(speed) in (int, float) and isfinite(speed) and 0 < speed <= 100,
        "check lab speed",
    )
    target = labs * 60 * speed / unit_seconds
    inputs = {RED: 1, GREEN: 1, ARM: 1, BELT: 1, "iron-plate": 7.5, CU: 2.5}
    if blue:
        inputs.update(
            {
                BLUE: 1,
                "engine-unit": 1,
                "advanced-circuit": 1.5,
                "sulfur": 0.5,
                "iron-plate": 19.5,
                CU: 10,
                "steel-plate": 1,
                "petroleum-gas": 37.5,
            }
        )
    need = {k: target * v for k, v in inputs.items()}
    estimates = {RED: 6 * columns, GREEN: 5 * columns}
    if rates is None:
        rates = {}
    _check(
        isinstance(rates, dict)
        and all(
            k in inputs and type(v) in (int, float) and isfinite(v) and v >= 0
            for k, v in rates.items()
        ),
        "use measured rates for this line",
    )
    for k, v in rates.items():
        estimates[k] = min(estimates.get(k, v), v)
    caps = {k: v / inputs[k] for k, v in estimates.items()}
    return dict(
        labs=labs,
        units_per_minute=target,
        required_per_minute=need,
        upper_bound=min(target, *caps.values()),
        deficits={k: need[k] - v for k, v in estimates.items() if need[k] > v},
        unmeasured=[k for k in inputs if k not in rates],
    )
