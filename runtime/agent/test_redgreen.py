"""Check against the two portable historical plans, without reading any live data."""

import json
import unittest
from pathlib import Path
from redgreen import AM, ARM, LONG, POLE, RED, GREEN, entity, footprint, plan, deficits

HERE = Path(__file__).resolve().parent
PORTABLE = HERE


def lines(file):
    return list(map(json.loads, file.read_text().splitlines()))


def orders():
    opening = lines(PORTABLE / "jehor_opening.jsonl")
    expansion = lines(PORTABLE / "scale_jehor.jsonl")
    return opening, expansion


class TestPlan(unittest.TestCase):
    def test_collision(self):
        opening, expansion = orders()
        proposal = plan(2)
        proposed = set()
        for e in proposal["placements"]:
            self.assertFalse(proposed & footprint(e))
            proposed |= footprint(e)
        orders_after = opening + [j for b in expansion for j in b["jobs"]]
        placed = [e for j in orders_after for e in j["payload"].get("entities", [])]
        for e in placed:
            self.assertFalse(proposed & footprint(e), e)
        for e in proposal["preconditions"]:
            self.assertIn(e, placed)
        self.assertIn(entity("transport-belt", -13, 21, 4), placed)
        self.assertTrue(all(x not in (-17, -13) for x, y in proposed))

    def test_direction_and_power_footprints(self):
        proposal = plan(2)
        hardware = proposal["preconditions"] + proposal["placements"]
        labs = [e for e in hardware if e["name"] == "lab"]
        poles = [tuple(e["anchor"].values()) for e in hardware if e["name"] == POLE]
        self.assertIn((-16, 25), poles)
        self.assertLessEqual(((-16 + 12) ** 2 + (25 - 24) ** 2), 7.5**2)
        for e in hardware:
            if e["name"] == POLE:
                continue
            self.assertTrue(
                any(
                    max(abs(px - x), abs(py - y)) <= 2
                    for x, y in footprint(e)
                    for px, py in poles
                ),
                e,
            )
        for lab in labs:
            sources = []
            for arm in hardware:
                if arm["name"] not in (ARM, LONG):
                    continue
                x, y = arm["anchor"].values()
                dx, dy = {0: (0, -1), 4: (1, 0), 12: (-1, 0)}[arm["direction"]]
                reach = 2 if arm["name"] == LONG else 1
                if (x - reach * dx, y - reach * dy) in footprint(lab):
                    (source,) = [
                        m
                        for m in hardware
                        if m["name"] == AM
                        and (x + reach * dx, y + reach * dy) in footprint(m)
                    ]
                    sources.append(RED if source["anchor"]["x"] == -11 else GREEN)
            self.assertCountEqual(sources, [RED, GREEN])

    def test_cost(self):
        self.assertEqual(
            plan()["kit_cost"]["from_plates"], {"iron-plate": 26, "copper-plate": 6}
        )
        self.assertEqual(
            plan()["full_cost"]["from_plates"], {"iron-plate": 86, "copper-plate": 26}
        )
        self.assertEqual(
            plan(2)["kit_cost"]["from_plates"],
            {"iron-plate": 55, "copper-plate": 13, "wood": 1},
        )
        self.assertEqual(deficits(plan(), {}).get("inserter"), 9)
        self.assertEqual(plan(2)["engine_pairs_per_minute"], 8)
        self.assertEqual(plan(manual=True)["placements"], [])
        self.assertEqual(
            plan(manual=True)["full_cost"]["from_plates"],
            {"iron-plate": 60, "copper-plate": 20},
        )
        with self.assertRaises(ValueError):
            plan(3)


if __name__ == "__main__":
    unittest.main()
