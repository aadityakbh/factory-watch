"""Offline only. To verify reproducibility, set ZASPAR_DEMO to Run 106's folder."""

import hashlib
import os
import tempfile
import unittest
from collections import Counter
from pathlib import Path

if __package__:
    from . import learn_zaspar as encoder
else:
    import learn_zaspar as encoder

DRILL, FURNACE = encoder.DRILL, encoder.FURNACE
PROGRAM = Path(__file__).with_name("zaspar_opening.jsonl")


class ReceiptGuards(unittest.TestCase):
    def check(self, a, source, payload, result):
        job = dict(
            job_id="sample",
            action=a,
            status="completed",
            results=[dict(result, ok=True)],
            payload=payload,
        )
        link = dict(job, ok=True, inputs=[1])
        encoder.check(job, link, dict(source, input_no=1, remote="0"))

    def test_partial_or_injected_craft(self):
        src = dict(action="craft", subject=FURNACE, count="max")
        receipt = dict(recipe=FURNACE, queued=3)
        self.check("craft", src, dict(item=FURNACE, count=3), receipt)
        for payload in [
            dict(item=FURNACE, count=4),
            dict(item=FURNACE, count=3, id="extra"),
        ]:
            with self.assertRaises(ValueError):
                self.check("craft", src, payload, receipt)

    def test_reject_markers_and_misplaced_drills(self):
        src = dict(
            action="build",
            subject=DRILL,
            x=2,
            y=3,
            position_basis="direct_xy",
            direction="4",
            build_mode="normal",
        )
        e = dict(name=DRILL, anchor=dict(x=1, y=2), direction=4)
        result = dict(
            name=DRILL,
            placed_with_item=DRILL,
            direction=4,
            requested_anchor=e["anchor"],
        )
        self.check("build", src, dict(entities=[e]), result)
        for change in [
            {"build_mode": "ghost"},
            {"build_mode": "shift"},
            {"x": 3},
            {"direction": "8"},
        ]:
            with self.assertRaises(ValueError):
                self.check("build", {**src, **change}, dict(entities=[e]), result)

    def test_rock_receipt_required(self):
        src = dict(action="begin_mining", x=-1.1, y=3.9)
        payload = dict(targets=[dict(x=-2, y=3)])
        receipt = dict(status="done", name="huge-rock", items=dict(stone=24), x=-2, y=3)
        self.check("mine", src, payload, receipt)
        for change in [
            {"x": -1},
            {"name": "iron-ore"},
            {"items": {}},
            {"status": "cancelled"},
        ]:
            with self.assertRaises(ValueError):
                self.check("mine", src, payload, {**receipt, **change})

    def test_empty_pickup(self):
        with self.assertRaises(ValueError):
            self.check(
                "extract",
                dict(action="fast_entity_transfer", x=1, y=2),
                dict(entity=dict(x=1, y=2), item="iron-plate", count="all"),
                dict(entity=FURNACE, removed=0, inserted=0),
            )

    def test_wrong_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "workspace").mkdir()
            (directory / "workspace" / "route.jsonl").write_text("{}\n")
            with self.assertRaisesRegex(ValueError, "Wrong practice plan"):
                encoder.compile_prefix(directory)


class Portable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(encoder.read(PROGRAM))

    def test_reproducible(self):
        self.assertEqual(
            hashlib.sha256(PROGRAM.read_bytes()).hexdigest(),
            "a2659f81b6c0af144d2ecbab6c07f5116e78bdc3858c17e63f89d13d26bc35a2",
        )
        if "ZASPAR_DEMO" in os.environ:
            self.assertEqual(
                encoder.compile_prefix(Path(os.environ["ZASPAR_DEMO"])), self.rows
            )

    def test_trace(self):
        self.assertEqual(len(self.rows), 162)
        ids = [i for r in self.rows for i in r["inputs"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual((ids[0], ids[-1]), (423, 2298))
        self.assertTrue({673, 1576, 1901} <= set(ids))
        self.assertTrue({418, 578, 1610, 1979, 2045, 2110}.isdisjoint(ids))
        self.assertEqual(
            [r["inputs"][0] for r in self.rows if r["action"] == "mine"],
            [561, 569, 785, 851, 890, 973, 1082],
        )
        last = 0
        for row in self.rows:
            self.assertEqual(set(row), {"step", "action", "inputs", "payload", "why"})
            self.assertGreater(row["step"], last)
            self.assertEqual(set(row["payload"]), encoder.SHAPES[row["action"]])
            last = row["step"]

    def test_iron_pairs_and_one_connected_coal_loop(self):
        # These are structural claims only. Geometry cannot demonstrate current production.
        built = {
            (26, -75): FURNACE,
            (26, -73): FURNACE,
            (28, -75): DRILL,
            (28, -73): DRILL,
        }
        directions = {(28, -75): 12, (28, -73): 12}
        fuel = Counter({(26, -75): 4, (28, -75): 5})
        drills = 0
        for r in self.rows:
            p = r["payload"]
            if r["action"] == "craft" and p["item"] == DRILL:
                drills += p["count"]
            elif r["action"] == "build":
                self.assertEqual(len(r["inputs"]), len(p["entities"]))
                self.assertLessEqual(len(r["inputs"]), 8)
                for e in p["entities"]:
                    x, y = encoder.xy(e["anchor"])
                    self.assertTrue(
                        all(abs(x - u) >= 2 or abs(y - v) >= 2 for u, v in built)
                    )
                    built[x, y] = e["name"]
                    if e["name"] == DRILL:
                        directions[x, y] = e["direction"]
                        drills -= 1
                        self.assertGreaterEqual(drills, 0)
            elif r["action"] in ("insert", "extract"):
                x, y = encoder.xy(p["entity"])
                (target,) = [
                    (u, v) for u, v in built if u <= x < u + 2 and v <= y < v + 2
                ]
                if r["action"] == "insert":
                    self.assertEqual(p["item"], "coal")
                    self.assertEqual(p["count"], len(r["inputs"]))
                    fuel[target] += p["count"]
                else:
                    self.assertEqual(
                        (p["item"], built[target]), ("iron-plate", FURNACE)
                    )
        self.assertEqual(drills, 0)
        self.assertEqual(Counter(built.values()), {DRILL: 26, FURNACE: 16})
        self.assertEqual(sum(fuel.values()), 144)
        for y in range(-75, -60, 2):
            self.assertEqual((directions[28, y], directions[30, y]), (12, 4))
            self.assertEqual((built[26, y], built[32, y]), (FURNACE, FURNACE))
            self.assertTrue(all(fuel[x, y] > 0 for x in (26, 28, 30, 32)))
        pos = (-62, -77)
        seen = set()
        for _ in range(10):
            self.assertNotIn(pos, seen)
            self.assertLess(pos[0], 0)
            seen.add(pos)
            dx, dy = {0: (0, -2), 4: (2, 0), 8: (0, 2), 12: (-2, 0)}[directions[pos]]
            pos = pos[0] + dx, pos[1] + dy
        self.assertEqual(pos, (-62, -77))
        self.assertEqual(sum(fuel[v] for v in seen), 8)


if __name__ == "__main__":
    unittest.main()
