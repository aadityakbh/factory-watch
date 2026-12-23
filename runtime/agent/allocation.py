"""Offline joint planning for three red assemblers and the first electric drill order.

All planners read one snapshot. Only the player can submit a job. The 30-second
horizon is a handcraft budget, never a timer or a change to game speed.
"""

from collections import Counter
from math import ceil

IRON, COPPER = "iron-plate", "copper-plate"
GEAR, WIRE, CIRCUIT = "iron-gear-wheel", "copper-cable", "electronic-circuit"
ITEMS = (IRON, COPPER, GEAR, WIRE, CIRCUIT)


def snapshot(bag):
    data = Counter({k: bag.get(k, 0) for k in ITEMS})
    if any(type(n) is not int or n < 0 for n in data.values()):
        raise ValueError("Require confirmed integer item counts")
    return data


def drill_cost(stock, n):
    """Cost from held components first. Unbuilt subcomponents use the hand queue."""
    gears = min(stock[GEAR], 5 * n)
    circuits = min(stock[CIRCUIT], 3 * n)
    missing = 3 * n - circuits
    cable = min(stock[WIRE], 3 * missing)
    wire_crafts = ceil((3 * missing - cable) / 2)
    gear_crafts = 5 * n - gears
    cost = Counter(
        {
            IRON: 10 * n + 2 * gear_crafts + missing,
            COPPER: wire_crafts,
            GEAR: gears,
            CIRCUIT: circuits,
            WIRE: cable,
        }
    )
    seconds = 2 * n + 0.5 * (gear_crafts + missing + wire_crafts)
    return cost, seconds


def plan(bag, *, keep=None, cap=12, horizon=30, service_allowance=5):
    """Choose one funded order. Keep the previous component-funded wave feasible.

    First protect the prior wave and up to three packs per lab on the next
    trip. Then maximize funded drill count, then increase coverage to a minute.
    Assumes the 25 initial packs have been used, full power and three dedicated
    red machines. Recheck stock and subtract any existing ingredients on site.
    """
    if (
        type(cap) is not int
        or not 0 <= cap <= 15
        or type(horizon) is not int
        or not 1 <= horizon <= 90
    ):
        raise ValueError("Bad planning bounds")
    if type(service_allowance) is not int or not 0 <= service_allowance <= 90:
        raise ValueError("Invalid transfer allowance")
    free = snapshot(bag) - snapshot(keep or {})
    ready = min(cap, free[GEAR] // 5, (free[CIRCUIT] + free[WIRE] // 3) // 3)
    while ready and drill_cost(free, ready)[0] - free:
        ready -= 1
    budget = max(horizon, drill_cost(free, ready)[1])
    best = None
    feasible = 0
    for packs in range(7):
        refill = Counter({GEAR: 3 * packs, COPPER: 3 * packs})
        if refill - free:
            break
        spare = free - refill
        for count in range(ready, cap + 1):
            cost, seconds = drill_cost(spare, count)
            if seconds > budget or cost - spare:
                break
            # If handcraft would consume the refill, transfers go first.
            # Charge them to the same horizon as the subsequent hand queue.
            before, _ = drill_cost(free, count)
            if (
                count
                and before + refill - free
                and seconds + service_allowance > budget
            ):
                continue
            feasible += 1
            rank = (min(3, packs), count, packs, -seconds)
            if best is None or rank > best[0]:
                best = (
                    rank,
                    dict(
                        drills=count,
                        previous_wave=ready,
                        red_per_machine=packs,
                        reserve_for_red=dict(+refill),
                        drill_inputs=dict(+cost),
                        hand_seconds=seconds,
                        nominal_red_seconds=10 * packs,
                    ),
                )
    choice = best[1]
    # Hand crafting uses held gears first. Only issue it before transfers
    # when that will leave the complete planned refill in hand.
    first_cost, first_seconds = drill_cost(free, choice["drills"])
    if not ((first_cost + Counter(choice["reserve_for_red"])) - free):
        choice.update(
            queue_first=True, drill_inputs=dict(+first_cost), hand_seconds=first_seconds
        )
    else:
        choice.update(queue_first=False)
    return dict(choice, feasible_orders=feasible, service_allowance=service_allowance)


def affordable(bag, n, *, keep=None):
    if type(n) is not int or not 0 <= n <= 15:
        raise ValueError("Invalid drill count")
    held = snapshot(bag) - snapshot(keep or {})
    return not (drill_cost(held, n)[0] - held)
