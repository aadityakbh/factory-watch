"""Mechanics tests. No live API or engine."""

import json
import os
import unittest
from collections import Counter
from itertools import product
from pathlib import Path
from unittest.mock import patch

from runner_tests import requires_runner
from test_sustain import Fake
import science_row as sr
import sustain as s

POLE = (-4.5, 2.5)


class Grid(Fake):
    def __init__(self):
        super().__init__(labs=[], pole=POLE)
        self.done += ["automation"]
        self.stock.update(
            {
                s.AM: 20,
                s.ARM: 200,
                s.LAB: 16,
                s.POLE: 20,
                s.BELT: 200,
                sr.GEAR: 200,
                sr.CU: 200,
                sr.BLUE: 100,
                sr.PURPLE: 100,
                sr.YELLOW: 100,
            }
        )

    def act(self, client, ids, action, payload, why, *, attempt):
        if action == "set-recipe":
            self.calls.append((attempt, action, payload))
            results = []
            for t in payload["targets"]:
                if self.wrong != "recipe":
                    self.world[s._xy(t)]["recipe"] = t["recipe"]
                results.append(dict(ok=True, name=s.AM, **t))
            return dict(action=action, results=results, status="completed")
        if action == "insert" and payload["item"] in sr.MANUAL:
            self.calls.append((attempt, action, payload))
            e = self.world[s._xy(payload["entity"])]
            self.stock[payload["item"]] -= payload["count"]
            e["inventories"][0]["items"].append(
                dict(name=payload["item"], count=payload["count"])
            )
            return dict(
                action=action,
                status="completed",
                results=[
                    dict(
                        ok=True,
                        entity=s.LAB,
                        removed=payload["count"],
                        inserted=payload["count"],
                    )
                ],
            )
        return super().act(client, ids, action, payload, why, attempt=attempt)


class ScienceRow(unittest.TestCase):
    def setUp(self):
        self.c = Grid()
        stub = patch.object(sr.route, "act", self.c.act)
        stub.start()
        self.addCleanup(stub.stop)

    def start(self, twin=False, execute=True, keep=None):
        return sr.install(
            self.c, (0, 0), 2, POLE, keep or {}, visit=1, twin=twin, execute=execute
        )

    @requires_runner
    def test_dry_run(self):
        r = self.start(execute=False)
        self.assertFalse(r["error"])
        self.assertEqual(r["required"], {s.LAB: 2, s.POLE: 4, s.AM: 4, s.ARM: 4})
        self.assertEqual(len(r["orders"]), 2)
        self.assertFalse(self.c.calls)

    def test_footprints_power_and_direction(self):
        for twin in (False, True):
            taken = set()
            poles = []
            for col in sr.layout((-12, -25), 8, twin=twin):
                for e in col:
                    x, y = s._xy(e["anchor"])
                    size = s.SIZE[e["name"]]
                    tiles = {(x + i, y + j) for i, j in product(range(size), repeat=2)}
                    self.assertFalse(tiles & taken)
                    taken |= tiles
                    if e["name"] == s.POLE:
                        if poles:
                            self.assertTrue(
                                any(s.dist(p, (x, y)) <= 7.5 for p in poles)
                            )
                        poles.append((x, y))
                    else:
                        self.assertTrue(
                            any(
                                max(abs(i - a), abs(j - b)) <= 2
                                for i, j in tiles
                                for a, b in poles
                            )
                        )
                for arm, src, dest in [(3, 2, 4), (5, 6, 4)] + (
                    [(9, 4, 8)] if twin else []
                ):
                    ax, ay = s._xy(col[arm]["anchor"])
                    dx, dy = {0: (0, -1), 8: (0, 1), 12: (-1, 0)}[col[arm]["direction"]]
                    for j, sign in ((src, 1), (dest, -1)):
                        x, y = s._xy(col[j]["anchor"])
                        self.assertTrue(
                            x <= ax + sign * dx < x + 3 and y <= ay + sign * dy < y + 3
                        )

    @requires_runner
    def test_stock_refusal(self):
        out = self.start(keep={s.AM: 22})
        self.assertEqual(out["missing"], {s.AM: 4})
        self.assertFalse(self.c.calls)

    @requires_runner
    def test_partial(self):
        self.c.wrong = "build"
        self.assertTrue(self.start()["error"])
        self.assertEqual(len(self.c.calls), 1)

    @requires_runner
    def test_locked_or_blocked(self):
        self.c.done = ["automation"]
        self.assertTrue(self.start()["error"])
        self.c.done.append(s.GREEN)
        self.c.blocked.add((1, 3))
        self.assertTrue(self.start()["error"])
        self.assertFalse(self.c.calls)

    @requires_runner
    def test_fill_one_short_column(self):
        self.assertIsNone(self.start()["error"])
        self.c.world[(0, 0)]["inventories"][0]["items"] = [
            dict(name=k, count=9) for k in (s.BELT, s.ARM)
        ]
        report = sr.supply(self.c, (0, 0), 2, {}, visit=2, cycles=6, execute=True)
        self.assertIsNone(report["error"])
        self.assertEqual(len(report["receipts"]), 6)
        self.assertEqual(self.c.stock[s.BELT], 210)
        self.assertFalse(sr.supply(self.c, (0, 0), 2, {}, visit=3, cycles=6)["orders"])

    @requires_runner
    def test_partial_delivery(self):
        self.start()
        self.c.wrong = "partial"
        out = sr.supply(self.c, (0, 0), 2, {}, visit=2, execute=True)
        self.assertTrue(out["error"])
        self.assertEqual(len(out["receipts"]), 1)

    @requires_runner
    def test_twin_all_colors(self):
        self.assertIsNone(self.start(twin=True)["error"])
        self.assertEqual(self.c.stock[s.LAB], 12)
        out = sr.supply(
            self.c,
            (0, 0),
            2,
            {sr.YELLOW: 94},
            visit=2,
            twin=True,
            extra={k: 4 for k in sr.MANUAL},
            execute=True,
        )
        self.assertIsNone(out["error"])
        for k in sr.MANUAL:
            self.assertEqual(self.c.stock[k], 94)
        for col in sr.layout((0, 0), 2, twin=True):
            for j in (4, 8):
                items = self.c.world[s._xy(col[j]["anchor"])]["inventories"][0]["items"]
                self.assertEqual({i["name"] for i in items}, set(sr.MANUAL))
                self.assertTrue(all(i["count"] >= 1 for i in items))

    @requires_runner
    def test_unpowered_or_misrouted(self):
        self.start()
        arm = self.c.world[(1, 7)]
        for k, v in [
            ("energy", 0),
            ("direction", 0),
            ("drop_target", dict(name=s.LAB, center={})),
        ]:
            with patch.dict(arm, {k: v}):
                out = sr.supply(self.c, (0, 0), 2, {}, visit=2, execute=True)
                self.assertTrue(out["error"])
                self.assertFalse(out["receipts"])

    def test_balance(self):
        for a, b, available, stocked in product(range(5), repeat=4):
            free = Counter(gears=available, copper=stocked)
            levels = [Counter(gears=a), Counter(copper=b)]
            orders = sr.distribute(free, levels, ("gears", "copper"), 4)
            for k, held in [("gears", available), ("copper", stocked)]:
                self.assertEqual(sum(o[k] for o in orders) + free[k], held)
                self.assertGreaterEqual(free[k], 0)
            for start, add in zip(levels, orders):
                final = start + add
                for k in add:
                    self.assertLessEqual(final[k], min(final["gears"], final["copper"]))

    def test_supply_bounds(self):
        q = sr.demand(8, rates={"engine-unit": 9.2, "copper-plate": 150})
        self.assertEqual(q["units_per_minute"], 16)
        self.assertEqual(q["required_per_minute"]["iron-plate"], 312)
        self.assertEqual(q["required_per_minute"]["copper-plate"], 160)
        self.assertEqual(q["deficits"]["copper-plate"], 10)
        self.assertAlmostEqual(q["upper_bound"], 9.2)
        self.assertIn("sulfur", q["unmeasured"])
        self.assertEqual(
            sr.demand(8, twin=True)["required_per_minute"]["advanced-circuit"], 48
        )
        self.assertEqual(sr.demand(8, twin=True, unit_seconds=15)["upper_bound"], 40)
        self.assertEqual(
            sr.demand(1, twin=True, blue=False)["required_per_minute"]["iron-plate"], 30
        )
        faster = sr.demand(1, twin=True, speed=1.5)
        self.assertEqual(faster["upper_bound"], 5)
        self.assertEqual(faster["deficits"][sr.GREEN], 1)
        with self.assertRaises(ValueError):
            sr.demand(3, rates={"engine-unit": -1})

    def test_real_builds(self):
        if not os.environ.get("SCIENCE_DEMO"):
            self.skipTest(
                "Point SCIENCE_DEMO to the archived 4dd7cda8 folder to verify actual placements"
            )
        jobs = Path(os.environ["SCIENCE_DEMO"]) / "jobs.jsonl"
        placed = set()
        for line in jobs.read_text().splitlines():
            j = json.loads(line)
            if j["phase"] != "finished" or j["action"] != "build":
                continue
            for r in j["results"]:
                if r.get("ok"):
                    placed.add(
                        (r["name"], s._xy(r["requested_anchor"]), r["direction"])
                    )
        cols = sr.layout((-12, -25), 8)
        for i, col in enumerate(cols):
            for e in col[2:] if i < 3 else col:
                self.assertIn((e["name"], s._xy(e["anchor"]), e["direction"]), placed)


if __name__ == "__main__":
    unittest.main()
