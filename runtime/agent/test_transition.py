"""Offline receipt tests for the practice handoff. No engine or observer access."""

import json
import os
import sys
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "game/runner"))
import transition as t

BASE = Path(__file__).resolve().parents[1]


class Sim:
    """Zero-duration funded fixture, with real slot and order accounting."""

    def __init__(self, rows):
        self.items = Counter(
            {
                t.FE: 204,
                t.CU: 121,
                t.POLE: 6,
                t.RED: 10,
                "wood": 9,
                "coal": 80,
                t.FURNACE: 25,
            }
        )
        self.turns = []
        self.machines = {}
        self.packs = 0
        self.wires = set()
        self.bad = None
        self.inventory = {}
        for x, name in [(-25, t.FURNACE), (-23, t.BURNER)]:
            self.placed(dict(name=name, anchor=dict(x=x, y=28)))
        for row in rows:
            if row["step"] > 519:
                continue
            if row["action"] == "build":
                for e in row["payload"]["entities"]:
                    self.placed(e)

    def placed(self, e):
        xy = e["anchor"]["x"], e["anchor"]["y"]
        if e["name"] == "lab":
            xy = (xy[0] + 1, xy[1] + 1)
        if xy in self.machines:
            raise AssertionError(("duplicate site", e))
        self.machines[xy] = e["name"]
        self.inventory[xy] = Counter()

    def observe_player(self):
        return dict(data={"player": {"crafting_queue": []}}, bag=self.items)

    def observe_research(self):
        return {
            "data": {
                "current": {"name": "logistics", "progress": 0.0},
                "completed": [
                    {"name": name}
                    for n, name in [(10, "automation"), (35, t.DRILL)]
                    if self.packs >= n
                ],
            }
        }

    def observe_entities(self, points):
        out = []
        for p in points:
            xy = p["x"], p["y"]
            name = self.machines.get(xy)
            if name == t.FURNACE:
                self.inventory[xy][t.CU if xy[0] == -27 else t.FE] = 40
            if name == t.BURNER:
                self.inventory[xy]["coal"] = 12
            out.append(
                dict(
                    ok=bool(name),
                    name=name,
                    inventories=[
                        dict(
                            items=[
                                dict(name=k, count=v)
                                for k, v in self.inventory.get(xy, {}).items()
                                if v
                            ]
                        )
                    ],
                )
            )
        return dict(ok=True, data=dict(results=out))

    def act(self, c, ids, a, p, why, attempt):
        self.turns.append((a, p, ids, attempt))
        if self.bad == a:
            return dict(
                action=a, status="failed", job_id="bad", results=[dict(ok=False)]
            )
        r = dict(ok=True)
        if a == "craft":
            n = p["count"]
            assert n > 0
            # Enforce the critical first research and drill dependencies.
            if p["item"] == t.AM:
                assert self.packs >= 10
            if p["item"] == t.DRILL:
                assert self.packs >= 35
            self.items[p["item"]] += n * (
                2 if p["item"] in (t.POLE, "transport-belt") else 1
            )
            r.update(queued=n)
        elif a in ("insert", "extract"):
            xy = p["entity"]["x"], p["entity"]["y"]
            bag = self.inventory[xy]
            src, dest = (self.items, bag) if a == "insert" else (bag, self.items)
            n, item = p["count"], p["item"]
            assert 0 < n <= src[item], (xy, n, item, src[item])
            src[item] -= n
            dest[item] += n
            if self.machines[xy] == "lab" and item == t.RED:
                self.packs += n
            if xy in t.SCIENCE:
                made = min(bag[t.GEAR], bag[t.CU])
                bag[t.GEAR] -= made
                bag[t.CU] -= made
                bag[t.RED] += made
            if xy in t.GEARS and item == t.FE:
                bag[t.GEAR] += bag[t.FE] // 2
                bag[t.FE] %= 2
            if xy in t.CABLE and item == t.CU:
                bag[t.WIRE] += bag[t.CU] * 2
                bag[t.CU] = 0
            r.update(inserted=n, removed=n)
        elif a == "build":
            for e in p["entities"]:
                assert self.items[e["name"]] > 0, e
                self.placed(e)
                self.items[e["name"]] -= 1
        elif a == "mine":
            for pt in p["targets"]:
                xy = pt["x"], pt["y"]
                assert self.machines.pop(xy) == t.POLE
                self.items[t.POLE] += 1
            r.update(items={t.POLE: 1})
        elif a != "set-recipe":
            raise AssertionError(a)
        return dict(
            action=a, results=[r], job_id=str(len(self.turns)), status="completed"
        )


class TransitionTests(unittest.TestCase):
    def setUp(self):
        rows = list(
            map(
                json.loads,
                (BASE / "agent/jehor_opening.jsonl").read_text().splitlines(),
            )
        )
        self.c = Sim(rows)
        self.p = t.Transition(self.c, rows)
        old = os.getcwd()
        os.chdir(BASE / "agent")
        self.addCleanup(os.chdir, old)
        for obj, member, fn in [
            (t, "inventory_counts", lambda obs: obs["bag"]),
            (t.route, "act", self.c.act),
            (t.route, "log", lambda e: None),
            (
                t,
                "await_stock",
                lambda c, needed, limit: dict(Counter(needed) - c.items),
            ),
        ]:
            mock = patch.object(obj, member, fn)
            mock.start()
            self.addCleanup(mock.stop)

    def test_funded_path(self):
        i, out = self.p.run()
        self.assertEqual(i, 10829, out)
        self.assertEqual(out["drills_ordered"], 15)
        self.assertEqual(out["red_delivered"], self.c.packs)
        self.assertTrue(out["red_arms_placed"])
        self.assertNotIn(762, out["executed"])
        self.assertEqual(out["partial_build_slots"], {762: [8, 2, 3, 7]})
        placed = next(
            i
            for i, (a, p, ids, _) in enumerate(self.c.turns)
            if ids == [7415, 7419, 7435]
        )
        self.assertEqual(
            {
                xy
                for xy, v in self.c.machines.items()
                if v == "inserter" and xy in {(-12, 25), (-12, 26), (-8, 31)}
            },
            {(-12, 25), (-12, 26), (-8, 31)},
        )
        self.assertFalse(
            any(
                a == "extract" and p.get("item") == t.RED
                for a, p, _, _ in self.c.turns[placed:]
            )
        )
        self.assertEqual(Counter(self.c.machines.values())[t.DRILL], 15)
        self.assertEqual(Counter(self.c.machines.values())[t.FURNACE], 44)
        self.assertEqual(len(set(z[3] for z in self.c.turns)), len(self.c.turns))
        self.assertEqual(
            [
                p["count"]
                for a, p, _, _ in self.c.turns
                if a == "insert" and p["item"] == t.RED
            ][:3],
            [4, 4, 2],
        )

    def test_partial_stops(self):
        self.c.bad = "insert"
        i, out = self.p.run()
        self.assertEqual(len(self.c.turns), 1)
        self.assertEqual(out["red_delivered"], 0)
        self.assertIn("bad", out["review"])

    def test_first_serviced_trip(self):
        state = self.c.observe_research()
        with patch.object(self.c, "observe_research", return_value=state):
            self.p.check_research(start=True)
            self.p.check_research()
            self.assertFalse(self.p.research_advanced)
            state["data"]["current"]["progress"] = 0.05
            self.p.check_research()
            self.assertTrue(self.p.research_advanced)
            self.assertIsNone(self.p.feed_check)

    def test_completed_while_away(self):
        self.p.check_research(start=True)
        new = {
            "completed": [{"name": "logistics"}],
            "current": {"name": "steel-processing", "progress": 0},
        }
        with patch.object(self.c, "observe_research", return_value={"data": new}):
            self.p.check_research()
            self.assertTrue(self.p.research_advanced)

    def test_no_feed_or_queue(self):
        with patch.object(t.time, "monotonic", side_effect=[1, 30, 31]):
            self.p.check_research(start=True)
            self.p.check_research()
            with self.assertRaisesRegex(t.Review, "No confirmed research gain"):
                self.p.check_research()
        with patch.object(self.c, "observe_research", return_value={"data": {}}):
            with self.assertRaisesRegex(t.Review, "research queue"):
                self.p.check_research(start=True)
        self.assertFalse(self.p.research_advanced)

    def test_clearance(self):
        self.c.items = Counter(
            {
                t.FURNACE: 24,
                "inserter": 24,
                "transport-belt": 68,
                t.POLE: 11,
                t.DRILL: 15,
                "coal": 150,
            }
        )
        block = json.loads(
            (BASE / "agent/scale_jehor.jsonl").read_text().splitlines()[1]
        )
        with self.assertRaises(t.Review):
            self.p.install_block(block)
        self.assertFalse(self.c.turns)

    def test_drill_inputs(self):
        b = {t.FE: 207, t.GEAR: 115, t.WIRE: 208}
        self.assertEqual(t.funded_drills(b, 23), 15)
        self.assertEqual(t.funded_drills(b, 23, keep_iron=30), 13)
        self.assertEqual(t.funded_drills({t.FE: 100, t.GEAR: 5, t.CIRCUIT: 2}, 1), 0)

    def test_balance(self):
        self.assertEqual(t.unit_loads(4, [4, 0]), [0, 4])
        self.assertEqual(t.unit_loads(7, [0, 0, 0]), [3, 2, 2])
