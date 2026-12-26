import json
import unittest
from pathlib import Path
from unittest.mock import patch

from runner_tests import requires_runner
import execute as ex

BASE = Path(__file__).resolve().parents[1]


class Fixture:
    def __init__(self):
        self.orders = []
        self.stock = {}
        self.coal = 8
        self.position = {"x": -31, "y": 36}

    def observe_placement(self, entities):
        return dict(
            ok=True,
            data=dict(results=[dict(ok=True, can_place=True) for _ in entities]),
        )

    def observe_research(self):
        return {"data": {"completed": [{"name": "automation"}]}}

    def observe_player(self):
        return {
            "data": {"player": {"crafting_queue": [], **self.position}},
            "bag": self.stock,
        }

    def observe_entities(self, points):
        return dict(
            ok=True,
            data=dict(
                results=[
                    dict(
                        name=ex.DRILL,
                        ok=True,
                        inventories=[dict(items=[dict(name="coal", count=self.coal)])],
                    )
                    for pos in points
                ]
            ),
        )

    def act(self, c, ids, a, p, why, attempt=1):
        self.orders.append((ids, a, p))
        res = dict(ok=True)
        if a in ("extract", "insert"):
            n = 1 if p["count"] == "all" else p["count"]
            res.update(removed=n, inserted=n)
        if a == "craft":
            res["queued"] = p["count"]
        return dict(
            action=a, results=[res], status="completed", job_id=str(len(self.orders))
        )


class Program(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(
            map(
                json.loads,
                (BASE / "agent/jehor_opening.jsonl").read_text().splitlines(),
            )
        )
        cls.at = {r["step"]: r for r in cls.rows}

    def setUp(self):
        self.c = Fixture()
        for mock in (
            patch.object(ex, "inventory_counts", lambda resp: resp["bag"]),
            patch.object(ex.route, "log"),
            patch.object(ex.route, "act", self.c.act),
        ):
            mock.start()
            self.addCleanup(mock.stop)

    def test_corrections(self):
        self.assertEqual(len(self.rows), len(self.at))
        ids = [i for r in self.rows for i in r["inputs"]]
        self.assertFalse({659, 662, 5246, 5251}.intersection(ids))
        self.assertTrue({1429, 2116, 5256}.issubset(ids))
        self.assertLess(ids.index(4059), ids.index(4935))
        self.assertEqual(self.at[90]["payload"]["entity"], dict(x=-23, y=44))
        placements = [
            (e["name"], *e["anchor"].values())
            for r in self.rows
            if r["action"] == "build"
            for e in r["payload"]["entities"]
        ]
        self.assertEqual(len(set(placements)), len(placements))
        for x in [-23, -21]:
            self.assertIn((ex.DRILL, x, 44), placements)
            self.assertNotIn((ex.FURNACE, x, 44), placements)

    def test_steel_and_green_before_fast_inserters(self):
        rows = ex.expansion_order(self.rows)
        self.assertEqual(
            [
                (r["inputs"][0], r["payload"]["technology"])
                for r in rows
                if r["action"] == "research" and 393 <= r["step"] <= 399
            ],
            list(
                zip(
                    [4471, 4472, 4473, 4476, 4475, 4474, 4477],
                    [
                        "automation",
                        "electric-mining-drill",
                        "logistics",
                        "steel-processing",
                        "logistic-science-pack",
                        "fast-inserter",
                        "radar",
                    ],
                )
            ),
        )
        self.assertEqual(
            [r for r in rows if r["action"] != "research"],
            [r for r in self.rows if r["action"] != "research"],
        )
        with self.assertRaises(ValueError):
            ex.expansion_order([self.at[393]])

    def test_coal_inputs_match_restored_drill(self):
        for k in (90, 151, 278, 358, 430, 555, 652, 793):
            self.assertEqual(self.at[k]["payload"]["entity"], dict(x=-23, y=44))
        for k in (89, 150, 277, 357, 431, 556, 661, 792):
            self.assertEqual(self.at[k]["payload"]["entity"], dict(x=-23, y=42))
        totals = {
            y: sum(
                r["payload"]["count"]
                for r in self.rows
                if r["step"] < 520
                and r["action"] == "insert"
                and r["payload"]["item"] == "coal"
                and r["payload"]["entity"] == dict(x=-23, y=y)
            )
            for y in [42, 44]
        }
        self.assertEqual(totals, {42: 16, 44: 15})

    @requires_runner
    def test_copper_approach_from_trapped_position(self):
        self.c.position = {"x": -28.23046875, "y": 38.01171875}
        self.c.stock = {ex.DRILL: 5}

        def move(*args, **kwargs):
            r = self.c.act(*args, **kwargs)
            if r["action"] == "move":
                self.c.position = {"x": -30.7, "y": 36.1}
            return r

        with patch.object(ex.route, "act", move):
            ex.run(self.c, [self.at[210]])
        self.assertEqual([a for _, a, _ in self.c.orders], ["move", "build"])
        self.assertEqual(self.c.orders[0][2], {"targets": [dict(x=-31, y=36)]})

    @requires_runner
    def test_no_copper_build_if_move_misses(self):
        self.c.position = {"x": -28.23046875, "y": 38.01171875}
        self.c.stock = {ex.DRILL: 5}
        no, why = ex.run(self.c, [self.at[210]])
        self.assertEqual(no, 2848)
        self.assertIn("position", why)
        self.assertEqual([a for _, a, _ in self.c.orders], ["move"])

    @requires_runner
    def test_all_funded(self):
        self.c.stock = {ex.IRON: 2000, ex.COPPER: 2000, "stone": 500}
        for row in self.rows:
            p = row["payload"]
            for e in p.get("entities", []):
                self.c.stock[e["name"]] = 100
            if "item" in p:
                self.c.stock[p["item"]] = 2000
        self.assertEqual(ex.run(self.c, self.rows)[0], 8151)
        issued = sum(
            1
            for r in self.rows
            if r["action"] != "craft" or r["payload"]["item"] != ex.FURNACE
        )
        self.assertEqual(len(self.c.orders), issued + 1)
        self.assertEqual(ex.furnace_budget(self.rows), 59)

    def test_no_placement_without_stock(self):
        no, why = ex.run(self.c, [self.at[87]])
        self.assertEqual(no, 1424)
        self.assertEqual(why["missing"], {ex.DRILL: 3})
        self.assertEqual(self.c.orders, [])

    @requires_runner
    def test_never_drain_loop(self):
        self.c.coal = 2
        ex.run(self.c, [self.at[336]])
        self.assertFalse(self.c.orders)
        self.c.coal = 9
        ex.run(self.c, [self.at[336]])
        self.assertEqual(self.c.orders[0][2]["count"], 7)

    @requires_runner
    def test_no_repeat_after_partial(self):
        with patch.object(
            ex.route,
            "act",
            return_value=dict(
                action="craft", status="completed", results=[dict(ok=True, queued=2)]
            ),
        ) as act:
            self.c.stock = {"stone": 20}
            no, _ = ex.run(self.c, [self.at[24], self.at[38], self.at[38]])
            self.assertEqual(no, 296)
            self.assertEqual(act.call_count, 1)

    def test_variable_rock_yield(self):
        self.assertEqual(ex.funded_furnaces({"stone": 32}, 33), 6)
        self.assertEqual(ex.funded_furnaces({"stone": 52}, 33), 10)
        self.assertEqual(ex.funded_furnaces({"stone": 52}, 2), 2)
        self.assertEqual(ex.funded_furnaces({"stone": 4}, 33), 0)
        for initial in range(25, 51):
            for last in range(25, 51):
                need = 59 - initial // 5
                stock = initial % 5
                for received in (20, 41, 41, last, 30, 30, 40, 40, 36, 36):
                    stock += received
                    n = ex.funded_furnaces({"stone": stock}, need)
                    need -= n
                    stock -= n * 5
                    self.assertGreaterEqual(stock, 0)
                self.assertEqual(need, 0)

    @requires_runner
    def test_queue_splits(self):
        self.c.stock = {ex.IRON: 9}
        self.assertIsNone(ex.craft(self.c, self.at[38], []))
        self.assertEqual([p["count"] for _, a, p in self.c.orders], [1, 1])

    @requires_runner
    def test_zaspar(self):
        rows = list(
            map(
                json.loads,
                (BASE / "agent/zaspar_opening.jsonl").read_text().splitlines(),
            )
        )
        self.assertEqual(ex.furnace_budget(rows), 38)
        self.c.stock = {
            ex.IRON: 1000,
            "stone": 500,
            ex.FURNACE: 50,
            ex.DRILL: 50,
            "coal": 200,
        }
        self.assertEqual(
            ex.run(self.c, rows, record="zaspar", opening_count=3)[0], 2299
        )
        self.assertEqual(self.c.orders[0][0][0], 423)
        self.assertEqual(self.c.orders[-1][0][-1], 2298)
        self.assertEqual(
            sum(
                p["count"]
                for _, a, p in self.c.orders
                if a == "craft" and p["item"] == ex.FURNACE
            ),
            35,
        )

    def test_fuel_budget(self):
        limits = ex.coal_policy(self.rows)
        for rock in range(24, 51):
            stock = rock - 12
            for r in self.rows:
                k = r["step"]
                if k in (30, 32, 34, 60, 61, 107, 109, 182, 184):
                    stock += rock
                if k in limits:
                    cap, future = limits[k]
                    count = min(r["payload"]["count"], max(cap, stock - future))
                    self.assertGreaterEqual(stock, count)
                    stock -= count
                    if k in range(235, 243) or k in range(312, 322):
                        self.assertEqual(count, r["payload"]["count"])

    @requires_runner
    def test_first_red_on_receipt(self):
        for first in range(4, 11):
            self.c.orders.clear()
            self.c.stock = {"automation-science-pack": first}

            def act(*args, **kwargs):
                result = self.c.act(*args, **kwargs)
                self.c.stock = {"automation-science-pack": 10 - first}
                return result

            with patch.object(ex.route, "act", act):
                self.assertIsNone(ex.first_red(self.c, self.at[520]))
            self.assertEqual(
                [p["count"] for _, a, p in self.c.orders],
                [first, 10 - first] if first < 10 else [10],
            )

    @requires_runner
    def test_stop_after_partial_feed(self):
        self.c.stock = {"automation-science-pack": 4}
        with patch.object(
            ex.route,
            "act",
            return_value=dict(
                action="insert",
                job_id="one",
                status="completed",
                results=[dict(ok=True, inserted=3, removed=3)],
            ),
        ) as act:
            self.assertEqual(ex.first_red(self.c, self.at[520])["check_job"], "one")
            self.assertEqual(act.call_count, 1)

    @requires_runner
    def test_no_hidden_build(self):
        row = next(
            x
            for x in map(
                json.loads,
                (BASE / "agent/zaspar_opening.jsonl").read_text().splitlines(),
            )
            if x["step"] == 434
        )
        denied = dict(
            ok=True,
            data=dict(
                results=[
                    dict(ok=False, error="not_visible")
                    for _ in row["payload"]["entities"]
                ]
            ),
        )
        with patch.object(self.c, "observe_placement", return_value=denied):
            self.assertEqual(ex.run(self.c, [row], record="zaspar")[0], 2230)
        self.assertEqual([a for _, a, p in self.c.orders], ["move"])
        self.assertEqual(self.c.orders[0][2], {"targets": [{"x": -58, "y": -79}]})
