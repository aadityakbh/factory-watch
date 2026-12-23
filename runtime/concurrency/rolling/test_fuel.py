"""Offline contract tests. All trial data here are synthetic in-memory fixtures."""

from hashlib import sha256
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

if __package__:
    from . import fuel
else:
    import fuel


def fixture():
    # Unused slots stand for the unchanged route. No game files are needed.
    p = [dict(step=i) for i in range(12767)]

    def add(i, act, req, **obs):
        p[i].update(action=act, request=req, observed=obs, accepted=True)

    add(12322, "craft", dict(item="chemical-plant", count=1))
    add(12323, "craft", dict(item="pipe", count=3))
    p[12324]["observed_position"] = dict(x=11.1875, y=-93.07421875)
    for i, name in ((12327, "pipe"), (12330, "chemical-plant")):
        add(i, "build", dict(name=name, direction=0), name=name)
    add(12331, "set-recipe", dict(recipe="lubricant"))
    add(12418, "extract", dict(item="battery", count=4), entity="chemical-plant")
    return p


class Fuel(unittest.TestCase):
    def setUp(self):
        self.search = Path("search")
        self.folder = fuel.control(self.search)
        self.cp = dict(checkpoint=fuel.SAVE, after_step=12427, raw_tick=811757)
        self.result = dict(
            id=self.folder.name,
            state="passed",
            minute=240,
            measured={"tick": 864000},
            step=12766,
            last_tick=848530,
        )
        self.flow = dict(
            raw_tick=848530,
            step=12766,
            event="done",
            advanced_oil=True,
            light=5760,
            solid=0,
        )
        self.route = dict(
            raw_tick=848530,
            step=12766,
            event="done",
            queue=0,
            inventory={"iron-plate": 38, "copper-plate": 890, "steel-plate": 178},
        )
        self.items = dict(
            tick=864000,
            cpu_made=4,
            yellow=6,
            purple_used=9,
            blueUsed=1389,
            rocketFuel=0,
        )
        self.gate = dict(tick=864000, blueUsed=1389)
        self.files = {
            "checkpoint.json": self.cp,
            "supply-result.json": self.result,
            "route.jsonl": self.route,
            "flows.jsonl": self.flow,
            "progress-items.jsonl": self.items,
            "gates.jsonl": self.gate,
        }

        def opening(path, mode, **kwargs):
            self.assertEqual(mode, "rb")
            if path.name == "plan.jsonl":
                return io.BytesIO(self.raw)
            return io.BytesIO(json.dumps(self.files[path.name]).encode() + b"\n")

        self.enter_patch(patch.object(Path, "open", opening))

    def enter_patch(self, mock):
        mock.start()
        self.addCleanup(mock.stop)

    def plan(self):
        p = fixture()
        self.raw = b"".join(json.dumps(r).encode() + b"\n" for r in p)
        self.enter_patch(patch.object(fuel, "SHA", sha256(self.raw).hexdigest()))
        return p

    def test_incomplete_or_mismatched(self):
        for row, key, value in [
            (self.result, "state", "cut"),
            (self.result, "minute", 239),
            (self.result, "id", "another"),
            (self.result["measured"], "tick", 863999),
            (self.flow, "step", 12765),
            (self.route, "event", "wait"),
            (self.route, "raw_tick", 848531),
            (self.items, "tick", 864001),
            (self.gate, "tick", 864001),
            (self.gate, "blueUsed", 1388),
        ]:
            with (
                self.subTest(key=key),
                patch.dict(row, {key: value}),
                self.assertRaises(ValueError),
            ):
                fuel.score(self.folder)

    def test_held_is_distinct_from_production_and_rocket_fuel(self):
        self.flow["solid"] = 52
        self.assertEqual(fuel.score(self.folder)[:3], (1, 0, 0))
        self.route["inventory"]["solid-fuel"] = 10
        self.assertEqual(fuel.score(self.folder)[:3], (1, 10, 0))
        for bad in (True, -1, 53, 1.5):
            self.route["inventory"]["solid-fuel"] = bad
            with self.assertRaises(ValueError):
                fuel.score(self.folder)

    def test_science_regressions_cannot_beat_control(self):
        control = fuel.score(self.folder)
        self.flow["solid"] = 100
        self.route["inventory"]["solid-fuel"] = 100
        self.assertGreater(fuel.score(self.folder), control)
        for key in ("blueUsed", "yellow", "cpu_made", "purple_used"):
            with (
                patch.dict(self.items, {key: self.items[key] - 1}),
                patch.dict(self.gate, {"blueUsed": self.items["blueUsed"]}),
            ):
                self.assertLess(fuel.score(self.folder), control)

    def test_materials_and_checkpoint_guards(self):
        self.plan()
        for row, key, val in [
            (self.cp, "after_step", 0),
            (self.cp, "checkpoint", "different"),
            (self.flow, "light", 999),
            (self.flow, "advanced_oil", False),
            (self.route, "queue", 1),
            *(
                (self.route["inventory"], k, n)
                for k, n in [
                    ("iron-plate", 22),
                    ("steel-plate", 4),
                    ("copper-plate", 7),
                ]
            ),
        ]:
            with (
                self.subTest(key=key),
                patch.dict(row, {key: val}),
                self.assertRaises(ValueError),
            ):
                next(fuel.candidates(self.search))
        self.raw += b"\n"
        with self.assertRaises(ValueError):
            next(fuel.candidates(self.search))

    def test_all_plans_balance_and_preserve_prefix(self):
        p = self.plan()
        names = set()
        for case in fuel.candidates(self.search):
            self.assertEqual(case["cp"].name, fuel.CHECKPOINT)
            self.assertEqual(case["minutes"], 240)
            names.add(case["name"])
            rows = case["plan"]
            self.assertEqual(rows[: len(p)], p)
            suffix = rows[len(p) :]
            self.assertEqual(
                [r["step"] for r in suffix], list(range(len(p), len(rows)))
            )
            craft = {
                r["request"]["item"]: r["request"]["count"]
                for r in suffix
                if r["action"] == "craft"
            }
            self.assertEqual(craft["chemical-plant"], 1)
            builds = [r["request"] for r in suffix if r["action"] == "build"]
            pipes = [r["anchor"] for r in builds if r["name"] == "pipe"]
            self.assertEqual(len(pipes), craft["pipe"])
            self.assertIn(dict(x=14, y=-99), pipes)
            self.assertTrue(all(a["x"] < 17 for a in pipes))
            self.assertLessEqual(
                20 + craft["pipe"], self.route["inventory"]["iron-plate"]
            )
            (plant,) = [r["anchor"] for r in builds if r["name"] == "chemical-plant"]
            (recipe,) = [r["request"] for r in suffix if r["action"] == "set-recipe"]
            self.assertEqual(recipe, dict(plant, recipe="solid-fuel-from-light-oil"))
            pulls = [r["request"] for r in suffix if r["action"] == "extract"]
            self.assertTrue(
                all(r == dict(item="solid-fuel", count=10, entity=plant) for r in pulls)
            )
            self.assertEqual(10 * len(pulls), case["mutation"]["solidFuel"])
            self.assertLessEqual(100 * len(pulls), self.flow["light"])
        self.assertEqual(len(names), 3)

    def test_direct_limit_uses_successful_plan(self):
        self.plan()
        sample = next(
            c for c in fuel.candidates(self.search) if c["name"] == "light240-direct-10"
        )
        (hundred,) = fuel.candidates(self.search, parent=sample["plan"])
        (capacity,) = fuel.candidates(self.search, parent=hundred["plan"])
        self.assertEqual(capacity["mutation"]["solidFuel"], 240)
        self.assertEqual(capacity["plan"][:-14], hundred["plan"])
        self.assertEqual(
            list(fuel.candidates(self.search, parent=capacity["plan"])), []
        )

    def test_continuation(self):
        self.plan()
        d = next(fuel.candidates(self.search))
        children = list(fuel.candidates(self.search, parent=d["plan"]))
        self.assertEqual(len(children), 1)
        self.assertEqual(children[0]["mutation"]["solidFuel"], 100)
        self.assertEqual(children[0]["plan"][: len(d["plan"])], d["plan"])
        follow = list(fuel.candidates(self.search, parent=children[0]["plan"]))
        if d["mutation"]["lightOilSite"] != "direct":
            self.assertEqual(follow, [])
        self.assertTrue(
            all(
                item["baseline"] == d["name"] and item["name"] != d["name"]
                for item in children
            )
        )
        self.assertEqual(
            children[0]["mutation"]["lightOilSite"], d["mutation"]["lightOilSite"]
        )
        for i in (0, -1):
            bad = d["plan"].copy()
            bad[i] = {}
            with self.assertRaises(ValueError):
                next(fuel.candidates(self.search, parent=bad))


if __name__ == "__main__":
    unittest.main()
