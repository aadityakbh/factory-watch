"""Offline structural checks. Set JEHOR_DEMO to the Run 105 folder to recheck receipts."""

import os
import unittest
from collections import Counter
from math import dist
from pathlib import Path

if __package__:
    from . import scale_plan as s
else:
    import scale_plan as s


FILE = Path(__file__).with_name("scale_jehor.jsonl")


def entities(block):
    return [e for j in block["jobs"] for e in j["payload"].get("entities", [])]


class ScalePlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blocks = {b["phase"]: b for b in s.read(FILE)}

    def test_recompile(self):
        self.assertEqual(list(self.blocks), list(s.BLOCKS))
        if "JEHOR_DEMO" in os.environ:
            self.assertEqual(
                s.compile_plan(Path(os.environ["JEHOR_DEMO"])),
                list(self.blocks.values()),
            )

    def test_costs_and_dependencies(self):
        ready, seen, locations = set(), set(), set()
        for block in self.blocks.values():
            self.assertTrue(set(block["requires"]) <= ready)
            self.assertEqual(Counter(e["name"] for e in entities(block)), block["cost"])
            for j in block["jobs"]:
                self.assertGreater(j["step"], 841)
                self.assertIn(j["action"], ("build", "set-recipe"))
                key = "entities" if j["action"] == "build" else "targets"
                self.assertEqual(set(j["payload"]), {key})
                if j["inputs"]:
                    self.assertEqual(len(j["inputs"]), len(j["payload"][key]))
                self.assertTrue(seen.isdisjoint(j["inputs"]))
                seen.update(j["inputs"])
                if key == "entities":
                    for e in j["payload"][key]:
                        tile = s.pos(e["anchor"])
                        self.assertNotIn(tile, locations)
                        locations.add(tile)
            ready.add(block["phase"])

    def test_no_superseded_or_failed(self):
        engines = [
            (j["step"], s.pos(e["anchor"]))
            for j in self.blocks["steam_bank"]["jobs"]
            for e in j["payload"]["entities"]
            if e["name"] == "steam-engine"
        ]
        self.assertEqual([k for k, p in engines if p == (-39, -33)], [1257])
        self.assertEqual(
            self.blocks["iron_feed"]["clear"], [{"x": -12, "y": 21, "name": s.POLE}]
        )
        jobs = self.blocks["iron_feed"]["jobs"]
        self.assertEqual(
            [
                j["step"]
                for j in jobs
                for e in j["payload"]["entities"]
                if s.pos(e["anchor"]) == (-12, 21)
            ],
            [999],
        )
        recipes = [
            t
            for b in self.blocks.values()
            for j in b["jobs"]
            for t in j["payload"].get("targets", [])
        ]
        self.assertEqual(len({s.pos(t) for t in recipes}), len(recipes))
        self.assertEqual(
            [t["recipe"] for t in recipes if -5 <= t["x"] <= -3 and 29 <= t["y"] <= 31],
            ["iron-gear-wheel"],
        )

    def test_iron_geometry(self):
        b = self.blocks["iron_feed"]
        self.assertEqual(
            b["cost"],
            {
                "electric-mining-drill": 15,
                "stone-furnace": 24,
                "inserter": 24,
                "small-electric-pole": 11,
                "transport-belt": 68,
            },
        )
        groups = {
            kind: {
                s.pos(e["anchor"]): e["direction"]
                for e in entities(b)
                if e["name"] == kind
            }
            for kind in b["cost"]
        }
        belts = groups["transport-belt"]
        furnaces = groups["stone-furnace"]
        offsets = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
        reached = set()
        for (x, y), d in groups["electric-mining-drill"].items():
            dx, dy = offsets[d]
            p = x + 1 + dx * 2, y + 1 + dy * 2
            visited = set()
            while p in belts:
                self.assertNotIn(p, visited)
                visited.add(p)
                dx, dy = offsets[belts[p]]
                p = p[0] + dx, p[1] + dy
            self.assertEqual(p, (-6, -25))
            reached.update(visited)
        self.assertEqual(
            set(belts) - reached, {(-13, 6)}
        )  # inlet to the later west extension

        def receiver(point):
            x, y = point
            (candidate,) = [
                (u, v) for u, v in furnaces if u <= x < u + 2 and v <= y < v + 2
            ]
            return candidate

        fed = set()
        for (x, y), d in groups["inserter"].items():
            self.assertEqual(d, 12)
            self.assertIn((x - 1, y), reached)
            fed.add(receiver((x + 1, y)))
        self.assertEqual(fed, set(furnaces))
        self.assertEqual({receiver(s.pos(p["entity"])) for p in b["prime"]}, fed)
        self.assertEqual(sum(p["count"] for p in b["prime"]), 81)

    def test_starter_pole_geometry(self):
        # Potential connections assuming normal small-pole reach. A connected
        # arrangement does not establish actual wires, capacity or steam supply.
        opening = s.read(FILE.with_name("jehor_opening.jsonl"))
        poles = {
            s.pos(e["anchor"])
            for j in opening
            for e in j["payload"].get("entities", [])
            if e["name"] == s.POLE
        }
        loads = []
        sizes = {
            "steam-engine": (3, 5),
            "inserter": (1, 1),
            "electric-mining-drill": (3, 3),
        }
        for phase in ("steam_start", "iron_feed", "steam_bank"):
            block = self.blocks[phase]
            for clear in block["clear"]:
                poles.remove(s.pos(clear))
            for e in entities(block):
                if e["name"] == s.POLE:
                    poles.add(s.pos(e["anchor"]))
                elif e["name"] in sizes:
                    loads.append(e)
            seen = {(-49, -24)}
            more = list(seen)
            while more:
                origin = more.pop()
                for point in poles - seen:
                    if dist(origin, point) <= 7.5:
                        seen.add(point)
                        more.append(point)
            self.assertEqual(seen, poles)
            for e in loads:
                x, y = s.pos(e["anchor"])
                w, h = sizes[e["name"]]
                self.assertTrue(
                    any(
                        x - 2 <= u <= x + w + 1 and y - 2 <= v <= y + h + 1
                        for u, v in seen
                    ),
                    e,
                )

    def test_marker_rejected(self):
        e = dict(name="inserter", anchor=dict(x=0, y=1), direction=12)
        r = dict(
            name="inserter",
            requested_anchor=e["anchor"],
            placed_with_item="inserter",
            direction=12,
        )
        with self.assertRaisesRegex(ValueError, "Marker"):
            s.check_build(e, r, dict(action="build", build_mode="ghost"))


if __name__ == "__main__":
    unittest.main()
