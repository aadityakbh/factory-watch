"""The compact event audit works in a clean checkout without Factorio."""

from copy import deepcopy
from pathlib import Path
import unittest
from receipts import read, verify


class Evidence(unittest.TestCase):
    def setUp(self):
        self.examples = read(Path(__file__).with_name("receipts.json"))

    def test_copper_and_steam(self):
        first, *rest = map(verify, self.examples)
        self.assertEqual(
            (first["shared"], first["deposits"], first["overlap"], first["live"]),
            (21, 38, 15.876, True),
        )
        self.assertTrue(rest and rest[0]["live"])
        for trial in rest:
            self.assertEqual((trial["shared"], trial["deposits"]), (2, 5))
            self.assertEqual(trial["outcome"], "cut")

    def test_incomplete_or_disagreeing_pair(self):
        for edit in (
            lambda b: b["peers"][0].update(save="wrong"),
            lambda b: b["peers"][0].update(decisionHash="wrong"),
            lambda b: b["events"].pop(),
            lambda b: b["native"][0].update(tick=0),
            lambda b: b["actions"][-1].update(moved=0),
            lambda b: b["actions"][-1].update(tick=1),
        ):
            copy = deepcopy(self.examples[0])
            edit(copy)
            with self.assertRaises(ValueError):
                verify(copy)
