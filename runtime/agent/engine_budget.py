"""Offline engine-unit budget for base Factorio 2.1.28. No client or game access.

Supply actual uncommitted player inventory and a separate reserve. No production
counter is a substitute for held stock. Targets refer to additional engines on
top of secured stock, delivered products and known commitments. A delivery plan
is for idle, powered, empty-input and empty-output machines with the recipe
already confirmed. Reconcile all prior orders and recheck before each pass.
"""

from collections import Counter

STEEL = "steel-plate"
GEAR = "iron-gear-wheel"
PIPE = "pipe"
IRON = "iron-plate"
ENGINE = "engine-unit"
AM1 = "assembling-machine-1"
AM2 = "assembling-machine-2"
# Unboosted ticks per craft at full power.
TICKS = {AM1: 1200, AM2: 800}


def natural(n):
    return type(n) is int and n >= 0


def checked(stock):
    if not isinstance(stock, dict) or not all(
        type(k) is str and natural(v) for k, v in stock.items()
    ):
        raise ValueError("Verify counts")
    return Counter(stock)


def required_engines(*, blue_needed, secured_engines):
    """No fractional crafts. Pass unmet science after usable stock and delivered research."""
    if not natural(blue_needed) or not natural(secured_engines):
        raise ValueError("Verify target")
    return max(0, 2 * ((blue_needed + 1) // 2) - secured_engines)


def inputs(n):
    if not natural(n):
        raise ValueError("Invalid order")
    return Counter({STEEL: n, GEAR: n, PIPE: 2 * n})


def raw_cost(n, free):
    """Use the actual components first. No conversion of iron to steel by hand."""
    direct = inputs(n)
    loose = direct & free
    short = direct - loose
    make = Counter({GEAR: short[GEAR], PIPE: short[PIPE]})
    iron = 2 * make[GEAR] + make[PIPE]
    return loose, make, iron, short[STEEL]


def budget(bag, keep, *, needed, unlocked, settled):
    if not natural(needed) or needed > 100000:
        raise ValueError("Verify remaining units")
    available, reserved = checked(bag), checked(keep)
    if settled is not True:
        return {"stage": "reconcile pending orders"}
    if unlocked is not True:
        return {"stage": "check engine research"}
    free = available - reserved
    now = min(needed, free[STEEL], free[GEAR], free[PIPE] // 2)
    # Raw iron costs are monotone and do not include smelting. Existing
    # steel is required even for an order that needs extra gears and pipe.
    lo = now
    hi = min(needed, free[STEEL])
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if raw_cost(mid, free)[2] <= free[IRON]:
            lo = mid
        else:
            hi = mid - 1
    loose, make, iron, _ = raw_cost(lo, free)
    _, _, total_iron, steel_short = raw_cost(needed, free)
    return dict(
        stage="covered"
        if not needed
        else "components ready"
        if now
        else "prepare components"
        if lo
        else "collect materials",
        ready_units=now,
        possible_after_crafting=lo,
        remaining=needed,
        hold_for_batch=dict(loose),
        make_first=dict(+make),
        spend_loose_iron=iron,
        base_hand_seconds=sum(make.values()) / 2,
        full_target_short_steel=steel_short,
        full_target_short_iron_if_smelting=max(
            0, total_iron + 5 * steel_short - free[IRON]
        ),
        reserve_short=dict(reserved - available),
    )


def distribute(plan, sites, *, max_per_machine=6):
    """Balance only complete, already held sets across externally verified AMs.

    Each site is ((x, y), name), using distinct integer NW anchors. Empty
    machines only. Reconcile partial transfers before requesting a new plan.
    The full-power time excludes movement, startup, buffer stalls and refills.
    """
    if type(max_per_machine) is not int or not 1 <= max_per_machine <= 20:
        raise ValueError("Unsafe buffer size")
    if plan.get("stage") != "components ready":
        return []
    funded = plan["ready_units"]
    if not natural(funded) or inputs(funded) - checked(plan["hold_for_batch"]):
        raise ValueError("Missing stock")
    used = set()
    line = []
    for (x, y), name in sites:
        if type(x) is not int or type(y) is not int or name not in TICKS:
            raise ValueError("Verify assembler")
        box = {(x + i, y + j) for i in range(3) for j in range(3)}
        if box & used:
            raise ValueError("Repeated or overlapping site")
        used.update(box)
        line.append(((x, y), TICKS[name]))
    loads = [0] * len(line)
    for _ in range(min(funded, len(line) * max_per_machine)):
        eligible = [i for i, n in enumerate(loads) if n < max_per_machine]
        i = min(eligible, key=lambda i: ((loads[i] + 1) * line[i][1], i))
        loads[i] += 1
    return [
        dict(
            anchor=line[i][0], units=n, insert=dict(inputs(n)), min_ticks=n * line[i][1]
        )
        for i, n in enumerate(loads)
        if n
    ]
