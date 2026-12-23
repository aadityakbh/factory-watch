"""Read-only route tests. Never import the game runner."""

import json
import os
import unittest
from copy import deepcopy
from pathlib import Path

import refill as r


def read(path):
    return list(map(json.loads, path.read_bytes().splitlines()))


HERE = Path(__file__).resolve().parent
PLAN = (
    Path(os.getenv("RESEARCH_RUNS", HERE))
    / "experiments/checkpoint-s3vd_egi/plan.jsonl"
)
CONTROLS = Path(os.getenv("CONTROL_RUNS", HERE))


@unittest.skipUnless(PLAN.is_file(), "local repeat118-three archive required")
class Refill(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = read(PLAN)
        cls.cases = dict(r.attempts(cls.base))

    def test_exact_controls(self):
        prefix = self.base + self.base[8468:8635]
        expected = {
            "omit": [],
            "chest95": [("extract", "iron-chest", r.CHEST, "iron-plate", 95)],
            "chest22": [("extract", "iron-chest", r.CHEST, "iron-plate", 22)],
            "furnace22": [("extract", "stone-furnace", r.FURNACE, "iron-plate", 22)],
            "furnace22-coal": [
                ("extract", "stone-furnace", r.FURNACE, "iron-plate", 22),
                ("insert", "stone-furnace", r.FURNACE, "coal", 7),
            ],
        }
        self.assertEqual(self.cases.keys(), expected.keys())
        tail = self.base[8637:]
        for label, plan in self.cases.items():
            self.assertEqual(
                plan[: len(prefix)], [dict(a, step=i) for i, a in enumerate(prefix)]
            )
            self.assertEqual(
                plan[-len(tail) :],
                [dict(a, step=i) for i, a in enumerate(tail, len(plan) - len(tail))],
            )
            affected = plan[len(prefix) : -len(tail)]
            self.assertEqual(
                [
                    (
                        a["action"],
                        a["observed"]["entity"],
                        a["request"]["entity"],
                        a["request"]["item"],
                        a["request"]["count"],
                    )
                    for a in affected
                ],
                expected[label],
            )
            self.assertTrue(all(a["observed_position"] == r.STAND for a in affected))
            self.assertTrue(
                all(
                    a["step"] == i and a["accepted"] is True for i, a in enumerate(plan)
                )
            )

    def test_repeating_does_not_mine_an_empty_furnace(self):
        plans = dict(r.attempts(self.base, 2))

        def counts(label, pos):
            return [
                a["request"]["count"]
                for a in plans[label][8907:]
                if a["action"] == "extract" and a["request"].get("entity") == pos
            ]

        self.assertEqual(counts("furnace22", r.FURNACE), [22])
        self.assertEqual(counts("chest95", r.CHEST), [95, 95])
        plans["omit"][8907]["request"]["count"] = 1
        self.assertEqual(self.base[8468]["request"]["count"], 84)
        self.assertEqual(plans["chest95"][8907]["request"]["count"], 84)

    def test_wrong_input(self):
        bad = deepcopy(self.base)
        bad[8635]["request"]["count"] = 94
        for plan, cycles in [(bad, 1), (self.base, 0), (self.base[:-1], 1)]:
            with self.assertRaises(ValueError):
                list(r.attempts(plan, cycles))

    @unittest.skipUnless(
        (CONTROLS / "chains/extend21000/runs.json").is_file(), "local trials required"
    )
    def test_actual_failure_and_inventory(self):
        runs = json.loads((CONTROLS / "chains/extend21000/runs.json").read_bytes())
        self.assertEqual(len(runs), 6)
        for item in runs.values():
            folder = CONTROLS / "experiments" / item["id"]
            out = folder / "profile/script-output"
            route = json.loads((out / "route.jsonl").read_bytes().splitlines()[-1])
            self.assertEqual(route["event"], "blocked")
            self.assertTrue(route["why"].startswith("short:iron-plate:22/"))
            self.assertGreaterEqual(route["inventory"]["iron-plate"], 1195)
            flow = json.loads((out / "flows.jsonl").read_bytes().splitlines()[-1])
            stock = {
                (m["name"], m["pos"]["x"], m["pos"]["y"]): m for m in flow["supply"]
            }
            self.assertEqual(stock["iron-chest", 59.5, -62.5]["plates"], 3200)
            self.assertEqual(stock["stone-furnace", 58, -62]["plates"], 22)
            self.assertEqual(
                stock["stone-furnace", 58, -62]["status"], "no_ingredients"
            )
        tail = self.base[8637:]
        self.assertFalse(any(a["action"] == "craft" for a in tail))
        self.assertEqual(
            sum(
                a["request"]["count"]
                for a in tail
                if a["action"] == "insert" and a["request"]["item"] == "iron-plate"
            ),
            126,
        )
        # The refuel control differs from the failed repeat in just one quantity.
        d = CONTROLS / "experiments" / runs["extend21000-repeat"]["id"]
        prior = read(d / "plan.jsonl")[: 8907 + 439]
        prior[9074]["request"]["count"] = 22
        self.assertEqual(prior, self.cases["furnace22-coal"])


if __name__ == "__main__":
    unittest.main()
