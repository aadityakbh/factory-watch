import unittest
from collections import Counter

from engine_budget import (
    AM1,
    AM2,
    GEAR,
    IRON,
    PIPE,
    STEEL,
    budget,
    distribute,
    inputs,
    required_engines,
)


class EngineTest(unittest.TestCase):
    def plan(self, b, keep={}, n=76):
        return budget(b, keep, needed=n, unlocked=True, settled=True)

    def test_targets(self):
        self.assertEqual(required_engines(blue_needed=75, secured_engines=0), 76)
        self.assertEqual(required_engines(blue_needed=1, secured_engines=1), 1)
        self.assertEqual(required_engines(blue_needed=74, secured_engines=76), 0)
        self.assertEqual(self.plan({}, n=0)["stage"], "covered")

    def test_protect(self):
        b = {STEEL: 30, GEAR: 12, PIPE: 8, IRON: 50}
        a = self.plan(b, {STEEL: 10, GEAR: 4, PIPE: 2, IRON: 8})
        self.assertEqual((a["ready_units"], a["possible_after_crafting"]), (3, 16))
        self.assertEqual(a["make_first"], {GEAR: 8, PIPE: 26})
        self.assertEqual(a["spend_loose_iron"], 42)
        self.assertEqual(a["full_target_short_steel"], 56)
        self.assertEqual(a["base_hand_seconds"], 17)
        self.assertEqual(a["full_target_short_iron_if_smelting"], 520)
        self.assertEqual(b, {STEEL: 30, GEAR: 12, PIPE: 8, IRON: 50})

    def test_no_guesses(self):
        rich = inputs(90)
        for u, s in ((0, True), (True, None), (False, True), (True, 1)):
            self.assertEqual(
                distribute(
                    budget(rich, {}, needed=76, unlocked=u, settled=s), [((3, 4), AM1)]
                ),
                [],
            )
        for bad in ({GEAR: -1}, {STEEL: 1.5}, {IRON: True}):
            with self.assertRaises(ValueError):
                self.plan(bad)
        self.assertEqual(
            self.plan({IRON: 500, STEEL: 1}, {STEEL: 2})["possible_after_crafting"], 0
        )
        self.assertEqual(self.plan({IRON: 400, STEEL: 100})["ready_units"], 0)
        self.assertEqual(
            self.plan({IRON: 400, STEEL: 100})["possible_after_crafting"], 76
        )

    def test_machines(self):
        a = self.plan(inputs(10))
        m = distribute(a, [((-9, 4), AM1), ((-9, 7), AM2)])
        self.assertEqual([x["units"] for x in m], [4, 6])
        self.assertEqual([x["min_ticks"] for x in m], [4800, 4800])
        self.assertEqual(sum((Counter(z["insert"]) for z in m), Counter()), inputs(10))
        self.assertEqual(distribute(a, []), [])
        self.assertEqual(distribute(a, [((4, 5), AM1)])[0]["units"], 6)
        with self.assertRaises(ValueError):
            distribute(a, [((1, 1), AM1), ((3, 3), AM2)])

    def test_all_small(self):
        for st in (0, 2, 3, 9):
            for g in range(5):
                for p in range(8):
                    for i in range(12):
                        a = self.plan({STEEL: st, GEAR: g, PIPE: p, IRON: i}, n=6)
                        expect = max(
                            n
                            for n in range(min(st, 6) + 1)
                            if 2 * max(0, n - g) + max(0, 2 * n - p) <= i
                        )
                        self.assertEqual(a["possible_after_crafting"], expect)
                        self.assertEqual(a["ready_units"], min(6, st, g, p // 2))
