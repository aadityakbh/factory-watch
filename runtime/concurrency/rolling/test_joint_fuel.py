"""Check the measured comparisons without access to game or host files."""

from pathlib import Path
import json
import unittest
from unittest.mock import patch

if __package__:
    from . import joint_fuel as study
else:
    import joint_fuel as study


class LaunchStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads(Path(__file__).with_name("launch-trials.json").read_bytes())
        cls.runs = {r["name"]: r for r in data["fuel"]}
        cls.early = data["deliveries"]

    def test_early_lead_can_reverse(self):
        base, *trials = self.early
        for item in trials:
            self.assertEqual(item["checkpoint"], base["checkpoint"])
            self.assertGreater(item["blue_used_63"], base["blue_used_63"])
            self.assertLess(item["blue_used_68"], base["blue_used_68"])
            self.assertFalse(item["promoted"])

    def test_fuel_is_never_a_launch(self):
        self.assertEqual(len({r["checkpoint"] for r in self.runs.values()}), 1)
        for item in self.runs.values():
            self.assertEqual(
                (item["minutes"], item["purpleUsed"], item["blueUsed"]), (240, 9, 1389)
            )
            self.assertEqual(
                (item["rocketFuel"], item["rocketParts"], item["launches"]), (0, 0, 0)
            )
        self.assertEqual(self.runs["loop-light240-direct-240"]["solidHeld"], 240)
        before = self.runs["cycle225-coal"]
        after = self.runs["joint240-refuel"]
        self.assertEqual(before["solidHeld"], after["solidHeld"])
        self.assertEqual(after["mining"] - before["mining"], 12)
        self.assertEqual(before["lastTick"] - after["lastTick"], 2547)
        self.assertEqual(after["labs"], 0)

    def test_reject_different_or_incomplete_furnace_route(self):
        chest = [{"action": "build"}] + 10 * [{"action": "extract"}]
        direct = [{"step": 0}]
        work = 50 * [
            {"action": "insert", "request": {"item": "coal", "count": 7}}
        ] + 60 * [{"action": "extract"}]
        with patch.object(
            study.buffer,
            "identify",
            side_effect=lambda x: (15, 0) if x is chest else (0, 0),
        ):
            plan = study.combine(direct, chest, direct + work)
            self.assertEqual([a["step"] for a in plan], list(range(121)))
            for wrong in [work, direct + work[:-1]]:
                with self.assertRaises(ValueError):
                    study.combine(direct, chest, wrong)
