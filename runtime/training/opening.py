"""Discrete-event practice for the first electric drill order. No game access."""

import json
import sys
import time
from collections import Counter
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "agent"))
from allocation import CIRCUIT, COPPER, GEAR, IRON, ITEMS, WIRE, plan, snapshot

HERE = Path(__file__).resolve().parent

# 60 updates per game second. Red AM1 crafts in 10s. One base lab takes
# 15s for a unit of Logistics. 72 ticks of transfer latency are an assumption.
CRAFT = 600
LAB = 900
ARM = 72
MAX_BATCH = 50


class Trial:
    """One hand queue, three empty powered red assemblers and three empty labs."""

    def __init__(self, bag, arm_ticks=ARM):
        self.stock = snapshot(bag)
        self.red = [0] * 3
        self.arm = arm_ticks
        self.tick = 0
        self.events = []
        self.log = []
        self.ordered = False

    def batch(self, orders):
        # Validate a complete batch against a private copy before committing it.
        if type(orders) is not list or not 1 <= len(orders) <= MAX_BATCH:
            raise ValueError("expected 1 to 50 orders")
        stock = self.stock.copy()
        red = self.red.copy()
        ordered = self.ordered
        pending = []
        for op in orders:
            n = op["count"]
            if type(n) is not int or n < 1:
                raise ValueError("expected positive integer")
            if op["op"] == "prime" and set(op) == {"op", "line", "count"}:
                i = op["line"]
                if type(i) is not int or not 0 <= i < 3 or red[i] or n > 6:
                    raise ValueError("use one fill per empty red assembler")
                stock[GEAR] -= n
                stock[COPPER] -= n
                red[i] = n
                free = self.tick
                for k in range(1, n + 1):
                    made = self.tick + CRAFT * k
                    pending.append((made, "red"))
                    free = max(free, made + self.arm) + LAB
                    pending.append((free, "logistics"))
            elif (
                op["op"] == "drills"
                and set(op) == {"op", "count"}
                and not ordered
                and n <= 15
            ):
                ordered = True
                # Independently charge every subcraft. Each wire craft yields two.
                need = 5 * n
                gears = min(need, stock[GEAR])
                stock[GEAR] -= gears
                stock[IRON] -= 2 * (need - gears) + 10 * n
                circuits = min(3 * n, stock[CIRCUIT])
                stock[CIRCUIT] -= circuits
                stock[IRON] -= 3 * n - circuits
                wire = 3 * (3 * n - circuits)
                make = max(0, wire - stock[WIRE] + 1) // 2
                stock[WIRE] += make * 2 - wire
                stock[COPPER] -= make
                start = self.tick + 30 * (need - gears + make + 3 * n - circuits)
                pending.extend((start + 120 * k, "drills") for k in range(1, n + 1))
            else:
                raise ValueError("unsupported action or occupied hand queue")
            if min(stock.values()) < 0:
                raise ValueError("batch exceeds remaining stock")
        self.events += pending
        self.stock, self.red, self.ordered = stock, red, ordered
        self.log.append(dict(tick=self.tick, actions=orders))

    def advance(self, tick):
        if type(tick) is not int or tick < self.tick:
            raise ValueError("bad clock")
        self.tick = tick
        counts = Counter(what for when, what in self.events if when <= tick)
        return {k: counts[k] for k in ("drills", "red", "logistics")}


def simulate(bag, order, *, deadline, delay, arm, late=False, previous=False):
    """Both schedules are judged at the same absolute deadline.

    Late refill reserves identical components. Previous instead submits the
    original, component-only drill order and leaves refill until after return.
    """
    if not 0 <= delay <= deadline:
        raise ValueError("bad cutoff")
    w = Trial(bag, arm)
    packs = 0 if previous else order["red_per_machine"]
    n = order["previous_wave"] if previous else order["drills"]
    prime = [dict(op="prime", line=i, count=packs) for i in range(3)] if packs else []
    drill = [dict(op="drills", count=n)] if n else []
    if late:
        # Experimental control. Reserve the exact same inputs without using
        # them until return. This is a modeled constraint only.
        held = Counter(order["reserve_for_red"])
        w.stock.subtract(held)
        if drill:
            w.batch(drill)
        w.advance(deadline)
        w.stock.update(held)
        if prime:
            w.batch(prime)
    else:
        first = previous or order["queue_first"]
        if drill and first:
            w.batch(drill)
        if prime:
            w.advance(delay)
            w.batch(prime)
        if drill and not first:
            w.batch(drill)
    return dict(
        at_return=w.advance(deadline),
        after_90s=w.advance(max(5400, deadline)),
        batches=w.log,
        last_tick=w.tick,
    )


def compare(bag, trip=60, arm=72, delay=0, allowance=5):
    order = plan(bag, service_allowance=allowance)
    opts = dict(deadline=60 * trip, arm=arm, delay=60 * delay)
    return dict(
        order=order,
        first=simulate(bag, order, **opts),
        delayed=simulate(bag, order, late=True, **opts),
        previous=simulate(bag, order, previous=True, **opts),
    )


def evaluate(allowance=5):
    started = time.perf_counter()
    fixture = json.loads((HERE / "bags.json").read_text())
    if tuple(fixture["columns"]) != ITEMS:
        raise ValueError("stock column order changed")
    observations = [dict(zip(ITEMS, row)) for row in fixture["observed"]]
    counts = {}
    ticks = 0
    for delay in (0, 1, 5, 15, 30):
        total = Counter()
        for bag, trip, arm in product(observations, (30, 45, 60, 90), (48, 72, 120)):
            comp = compare(bag, trip, arm, delay, allowance)
            a, b, c = [comp[k]["at_return"] for k in ("first", "delayed", "previous")]
            if delay == 0:
                assert a["drills"] == b["drills"]
            total["cases"] += 1
            total["extra_lab_units_vs_delayed"] += int(a["logistics"] > b["logistics"])
            total["fewer_drills_vs_previous"] += int(a["drills"] < c["drills"])
            total["more_drills_vs_previous"] += int(a["drills"] > c["drills"])
            total["advance_labs_without_fewer_drills"] += int(
                a["logistics"] > c["logistics"] and a["drills"] >= c["drills"]
            )
            ticks += 3 * 60 * max(trip, 90)
        counts[str(delay)] = dict(total)
    example = dict(zip(ITEMS, (251, 49, 24, 196, 0)))
    return dict(
        mode="offline_model",
        record_eligible=False,
        service_allowance=allowance,
        delay_seconds=counts,
        simulated_ticks=ticks,
        seconds=round(time.perf_counter() - started, 4),
        example=compare(example, delay=5, allowance=allowance),
    )


if __name__ == "__main__":
    print(json.dumps([evaluate(n) for n in (0, 5, 15, 30)], indent=2))
