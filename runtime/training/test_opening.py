"""No Factorio, dashboard, trace service or model is required."""

import json
import unittest
from itertools import product
from opening import Trial, HERE, compare, simulate
from allocation import (
    IRON,
    COPPER,
    GEAR,
    WIRE,
    CIRCUIT,
    ITEMS,
    snapshot,
    plan,
    affordable,
)

EXAMPLE = {IRON: 251, COPPER: 49, GEAR: 24, WIRE: 196}


class CheckTraining(unittest.TestCase):
    def test_ledger(self):
        a = Trial(EXAMPLE)
        a.batch([dict(op="prime", line=i, count=4) for i in range(3)])
        a.batch([dict(op="drills", count=6)])
        self.assertEqual(a.stock, snapshot({IRON: 137, COPPER: 37, WIRE: 142}))
        self.assertEqual(a.advance(1571)["logistics"], 0)
        self.assertEqual(a.advance(1572)["logistics"], 3)
        self.assertEqual(a.advance(1799)["drills"], 5)
        self.assertEqual(a.advance(1800)["drills"], 6)
        self.assertEqual(a.advance(3600), dict(drills=6, logistics=9, red=12))
        with self.assertRaises(ValueError):
            a.advance(59)

    def test_no_spending_after_failure(self):
        a = Trial({GEAR: 4, COPPER: 4})
        with self.assertRaises(ValueError):
            a.batch([dict(op="prime", line=i, count=3) for i in range(2)])
        self.assertEqual(a.stock[GEAR], 4)
        self.assertFalse(a.events or a.log)
        for bad in (
            [{"op": "teleport", "count": 1}],
            [],
            [{"op": "drills", "count": 1}] * 51,
        ):
            with self.assertRaises(ValueError):
                a.batch(bad)

    def test_raw_materials(self):
        self.assertFalse(affordable({IRON: 22, COPPER: 5}, 1))
        self.assertTrue(affordable({IRON: 23, COPPER: 5}, 1))
        w = Trial({IRON: 23, COPPER: 5})
        w.batch([dict(op="drills", count=1)])
        self.assertEqual(w.stock[WIRE], 1)
        self.assertEqual(w.advance(509)["drills"], 0)
        self.assertEqual(w.advance(510)["drills"], 1)

    def test_real_stocks(self):
        cases = json.loads((HERE / "bags.json").read_text())
        self.assertEqual(tuple(cases["columns"]), ITEMS)
        self.assertEqual(len(cases["observed"]), 20)
        for bag in cases["observed"]:
            for delay in (0, 1, 5):
                result = compare(dict(zip(ITEMS, bag)), trip=30, delay=delay)
                self.assertGreaterEqual(
                    result["first"]["at_return"]["drills"],
                    result["previous"]["at_return"]["drills"],
                )

    def test_deadline_tradeoff(self):
        r = compare(EXAMPLE, trip=30, delay=5)
        self.assertEqual(r["order"]["previous_wave"], 4)
        self.assertEqual(r["first"]["at_return"]["drills"], 5)
        self.assertEqual(r["first"]["at_return"]["logistics"], 0)
        # First three units finish at 31.2 s. The third group misses 60 s.
        self.assertEqual(
            compare(EXAMPLE, delay=5)["first"]["at_return"]["logistics"], 6
        )
        self.assertEqual(
            compare(EXAMPLE, trip=62, delay=5)["first"]["at_return"]["logistics"], 9
        )

    def test_reserves(self):
        for i, g, c in product((0, 22, 46, 115, 280), (0, 3, 10, 40), (0, 3, 50)):
            bag = {IRON: i, COPPER: c, GEAR: g, WIRE: 9, CIRCUIT: 3}
            keep = {IRON: 18, GEAR: 4}
            p = plan(bag, keep=keep, cap=7)
            free = snapshot(bag) - snapshot(keep)
            self.assertFalse(
                snapshot(p["drill_inputs"]) + snapshot(p["reserve_for_red"]) - free
            )
            self.assertLessEqual(p["drills"], 7)
            simulate(free, p, deadline=1800, delay=300, arm=72)

    def test_no_count_injection(self):
        for n in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                plan({IRON: n})
        with self.assertRaises(ValueError):
            plan(EXAMPLE, service_allowance=-1)
